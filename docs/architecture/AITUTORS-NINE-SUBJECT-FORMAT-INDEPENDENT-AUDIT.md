# format_independent_processing_audit — PDF / DOC / DOCX 独立输入能力

- 日期：2026-12-08
- 结论：**DOCX 已具备无配对 PDF 的独立正式入口**；PDF 的 OCR 双产物能力受外部 OCR egress 阻塞；DOC 转换在本机不可用。均已在最终去向中闭合，不伪造能力。

---

## 1. 代码审计（改动前）

| 位置 | 限制 | 后果 |
|---|---|---|
| `tools/build_official_packages_v2.py` | DOCX 必须存在配对 PDF（`pdf = SRC/<stem>.pdf; if not pdf: continue`） | DOCX 无 PDF → 不建包 → NEEDS_EXTRACTION |
| `strict_adapter/generic_executor.py::PaperInput` | `source_pdf_path` 为必填字段，且文件必须存在 | 无 PDF 的合法 DOCX 无法进入正式执行器 |
| `build_context` | 总是计算 `source_pdf_sha`；manifest 若声明 `original_sha256` 必与 PDF 绑定 | DOCX-only 无法表达 |
| OCR 截断门 | 无 PDF 时仍调用 `check_ocr_truncation` | DOCX-only 会被误判 |

## 2. 最小兼容扩展（本轮）

1. `PaperInput.source_pdf_path: Path | None`；`_REQUIRED_FIELDS` 移除 `source_pdf_path`。
2. `from_dict` 允许无 PDF；`build_context`：
   - 无 PDF 时 `source_pdf_sha = source_md_sha`，`source_pdf_name="(docx-only)"`，`source_pdf_bytes=0`；
   - manifest 若声明 `original_sha256` 而 descriptor 无 PDF → InputContractError；
   - binding 记录 `original_sha256_match="docx_only_md_identity"`。
3. OCR 截断门仅在有 PDF 时执行。
4. 新增 DOCX-only 构建器：`tools/build_docx_only_all.py`（model `deterministic-docx-extractor/3`），输出官方 Manifest + source.md，不伪造 PDF。

正式链未改变：仍是 Official Manifest → Strict Adapter/`generic_executor` → Mapper → Content Audit → Admission → QCore → Publish。

## 3. DOCX 独立处理结果（无配对 PDF）

- 输入范围：reconciliation 中 `NEEDS_EXTRACTION + docx` 的 3,582 units。
- 构建：**202 卷 / 3,579 units**；构建失败 168（全部 `choice_option_unparsed`）。
- 执行：units_in 3,579、mapped 3,028、map_failed 551、admitted 3,026。
- 持久化：**committed 3,005**、skipped_duplicate 21。
- 发布：**3,005 published**。
- 测试：`tests/strict_adapter/test_docx_only_input.py` 2 passed（descriptor 无 PDF、context 使用 md identity）。
- 结论：DOCX 不再因缺少配对 PDF 被拒绝；剩余 167 构建失败 + 386 map_failed 均为选项表达问题，非 PDF 配对问题。

## 4. PDF 独立处理与 PaddleOCR-VL-1.6 双产物

### 4.1 现有产物复用

- 全项目 `*.ocr_raw.jsonl`：189 个；同时存在同名 `.md` 的可靠双产物对：**25 对**。
- 与高一 PDF 原始文件可稳定匹配的双产物：**7 个 PDF 文件 / 141 units**（见 `ocr_dual_product_inventory.csv`，含 md/json 路径与 SHA256）。
- 其余 1,215 个 PDF 文件（25,804 units）没有可用 Markdown+JSON 双产物；其中大部分已在上一轮以上下文文本提取方式生产（QCore 已有 Question），本轮不重复 OCR。

### 4.2 新 OCR 执行（PaddleOCR-VL-1.6）

- 已确认 token 存在（User 环境变量注入，未记录值）。
- 直连 `https://paddleocr.aistudio-app.com/api/v2/ocr/jobs`：`SSLError UNEXPECTED_EOF_WHILE_READING`；
- 经本机代理 `127.0.0.1:56162`：同样 SSL EOF；
- GET 探测：ReadTimeout。
- **判定：OCR_EGRESS_UNAVAILABLE**（网络/代理不可达）。按任务口径记录为 `EXTRACTION_FAILED` 子类，不停止其他格式、已有双产物与闭合总账。
- 未使用 Windows OCR / 本地 fallback 冒充 PaddleOCR-VL-1.6。

### 4.3 PDF 最终状态

| 类别 | 数量 | 处理 |
|---|---:|---|
| 已复用可靠 MD+JSON 的 PDF 文件 | 7 | 记录路径/SHA，作为来源证据；不重复 OCR |
| 无 MD+JSON 的 PDF 文件 | 1,215 (25,804 units) | 已生产部分保持；未生产部分记 OCR_EGRESS_UNAVAILABLE |
| 本轮新增需 OCR 的独立 PDF | 164 units（NEEDS_EXTRACTION） | 无可用旧双产物且 egress 失败 → 不可生产 |
| OCR 截断门（OCR_SOURCE_DEFECT） | 1,597 units + 611 历史 | 保持 SOURCE_DEFECT，不伪造修复 |

## 5. DOC 独立处理

- 剩余 DOC units：**876**。
- 本机无 LibreOffice（`soffice` 不存在）、无 `docx2pdf`、Word COM 在此前会话已因沙箱内存限制失败。
- 判定：**DOC_CONVERSION_UNAVAILABLE**（EXTRACTION_FAILED 子类）。
- 未将 DOC 静默降级为纯文本，也未伪造配对文件。

## 6. IMG

- 本轮未新增 IMG 输入；原有 Asset/Manifest 图片选项能力保持复用。
- 图片选项题目仍通过 Asset 表达；无结构化 OptionItem 不等于无选项。

## 7. 剩余格式能力缺口（最终状态）

| 类别 | 数量 | 原因 |
|---|---:|---|
| DOCX-only BUILD_FAILED | 167 | 选项标签/图片选项不可解析 |
| DOCX-only MAP_FAILED | 386 | 选项/答案/内容校验 |
| DOC | 876 | 转换工具不可用 |
| PDF OCR egress | 164 | PaddleOCR 不可达，无旧双产物 |
| PDF OCR_SOURCE_DEFECT | 2,208 | OCR↔PDF 文本层不一致门禁 |

## 8. 结论

- DOCX 独立输入能力已补齐并通过真实生产（3,005 题）。
- PDF 独立输入路径的“双产物优先、可复用、不重复 OCR”规则已实现；**新 OCR 因外部网络不可达无法执行**，这是环境阻塞而非架构缺失。
- DOC 独立处理受本机转换工具限制，未伪造能力。
- 所有缺口均有唯一最终去向与证据，见 `final_unit_closure.csv`。
