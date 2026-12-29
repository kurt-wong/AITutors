# AITUTORS-GRADE10-FULL-YEAR-TEACHER-EXAM-DUAL-FORMAT-IMPORT-01 — 最终报告

- 执行方：DSH
- 日期：2026-12-06
- 状态：**DELIVERED — READY FOR MIMO INDEPENDENT READ-ONLY REVIEW**
- 目标库：`qcore_six_subject_accept_01`（生产 QCore）
- 原始目录：`Preprocessing/original/高一`
- 运行证据：`Question Core/runs/grade10_exam_import_01/`
- 代码：`Preprocessing/exam_import/`（新增，未提交、未推送）
- 本任务未 push 任何提交；未修改原始 PDF/DOC/DOCX，未改动既有 QCore 题目。

---

## 1. 结论摘要

| 项目 | 结果 |
|---|---|
| 全量文件 SHA256 盘点 | 22,946 / 22,946 |
| 精确重复文件 | 0（全部 SHA256 唯一） |
| 双格式身份组（文件名级） | 13,299 |
| 已解析考试源 | **11,754**（DOCX 9,667 + PDF 2,020 + DOC 67） |
| 解析出的题目总数 | **231,336** |
| 通过确定性发布门禁的 Candidate | **78,544** |
| Admission/发布（含 299 次重复回放） | **78,257**（本次新增 admitted 77,958；99.63% of READY） |
| Admission 失败（保留证据） | 287 |
| QCore 新增正式题目 | **78,250**（7 个为已有身份追加 Revision） |
| QCore 当前总量 | 78,425 Questions / 78,450 Revisions / 78,425 Instances / 78,419 Published |
| 既有 QCore 题目 | 175 / 193 / 175 / 169 published，未改动 |
| LML / V0.1 / KFC | LML 141/9,723/5,048/14,006 不变；V0.1 manifest SHA 不变；KFC 未触碰 |
| Student API | 已验证新增题目可读，subject 非空，答案/解析正常 |
| DeepTutor QCore 上下文 | `build_qcore_context` 已用新增题目返回正式事实 |
| 三仓库 HEAD | Root `42c4ca323` / DeepTutor `ef08a6476` / Preprocessing `5c3f4d388`，均未变化 |

本批判定：**ACCEPTED-WITH-DOCUMENTED-LIMITATIONS 的候选交付**，最终裁决交由 Owner / MIMO。核心限制是扫描型 PDF 未 OCR、混合型 PDF 文本层不足、以及首发只发布文本完整的选择题；限制见 §10。

---

## 2. 基线核对（执行前）

| 项目 | 基线值 | 执行后 | 说明 |
|---|---|---|---|
| QCore Questions | 175 | 78,425 | +78,250 |
| QCore Revisions | 193 | 78,450 | +78,257（7 个身份追加 Revision） |
| QCore Instances | 175 | 78,425 | +78,250 |
| QCore Candidates | 193 | 78,450 | +78,257 |
| Published | 169 | 78,419 | +78,250 |
| Unpublished | 6 | 6 | 原 6 道未发布题保持原状 |
| LML material/unit/eligible/chunk | 141 / 9,723 / 5,048 / 14,006 | 同左 | 未受影响 |
| V0.1-usable manifest SHA256 | `56076aee…4598ea` | 同左 | 未受影响 |
| Preprocessing 8 项 dirty | 8 项保留 | 同左 | 未 reset/stash/提交 |

执行前已生成数据库备份：`Question Core/runs/grade10_exam_import_01/qcore_pre_g10.dump`（1,023,884 B，`pg_dump -Fc`）。

---

## 3. 文件盘点结果

### 3.1 实际规模与 Owner 估计差异

| 类型 | Owner 估计 | 实际扫描 | 差异 |
|---|---|---|---|
| DOC | 67（并入 DOC/DOCX） | 67 | — |
| DOCX | — | 9,721 | — |
| DOC/DOCX 合计 | 约 9,800 | 9,788 | −12 |
| PDF | 13,162 | 13,158 | −4 |
| 合计 | 约 22,962 | 22,946 | −16 |

差异原因：实际目录扫描边界（`教材/教辅` 等非试卷目录、以及 4 个统计口径差异）与本轮 `original/高一` 的实际文件数；本报告一切数字以实际扫描为准。

### 3.2 精确重复

- 22,946 个文件 SHA256 **全部唯一**，`exact_duplicate_groups = 0`。
- 未发现字节级重复副本；因此本轮没有"删除/合并重复文件"的动作，全部原始路径保留。
- 同名/近名但内容不同的文件（(1)/(2)、教师版/含答案、DOCX/PDF 不同格式）不属精确重复，进入配对与版本判断。

### 3.3 异常与格式

| 项目 | 数量 |
|---|---|
| 扩展名与实际格式不一致 | 3 |
| 无法读取的 PDF（header 损坏） | 3 |
| DOCX 无法打开（XML 超长 / media CRC 损坏） | 3 |
| PDF 文本型 | 10,044 |
| PDF 扫描型 | 2,097 |
| PDF 混合型 | 1,014 |
| DOCX 含表格 | 5,993 |
| DOCX 含图片 | 9,291 |
| DOCX 含 OMML 公式 | 619 |
| DOCX 判定为"PDF 转版/版式降级"（degraded） | 1,995 |

### 3.4 目录与学科分布（九科）

| 学科 | 文件数（DOC/DOCX/PDF） |
|---|---|
| 数学 | 4,967 |
| 化学 | 4,245 |
| 物理 | 2,669 |
| 历史 | 2,199 |
| 英语 | 1,942 |
| 语文 | 1,787 |
| 生物 | 1,746 |
| 政治 | 1,637 |
| 地理 | 1,569 |

另有 `教材/教辅`（约 177 个文件）、`必修/选择性必修` 目录等非本轮试卷范围，已单独保留并排除在解析之外。

### 3.5 教师版判定

- 文件名含"教师版"：8,167。
- 文件名含"含答案"：250。
- 按**内容**判定（存在可解析答案区）：9,096 个考试源为 `TEACHER_VERSION`；2,658 个无答案，标记 `NO_ANSWER`，不进入发布门禁。
- 未仅凭文件名判定；无答案文件全部保留在盘点与 Manifest 状态中。

---

## 4. 双格式配对

配对口径：`(年份, 考试类型, 学科, 归一化文件名主干)` 分组；同一组内 DOC/DOCX/PDF 视为同一试卷身份。文件名只作为线索，组内保留每个文件的独立 `source_file_id`、路径、SHA256、格式。

| 类别 | 组数 |
|---|---|
| `MATCHED_EXACT`（DOCX+PDF，2 文件） | 9,370 |
| `MATCHED_EQUIVALENT`（DOC+PDF 等） | 62 |
| `MATCHED_VERSION_VARIANT`（同组同格式多文件/版本差异） | 68 |
| `PDF_ONLY` | 3,615 |
| `DOCX_ONLY` | 179 |
| `DOC_ONLY` | 5 |
| 合计 | 13,299 |

学期（按目录名，配对组口径）：上 2,670 / 下 2,687 / 不明 7,942（`汇编`、`月考`、`分班考试` 等目录未带学期信息，按任务要求保留为 `GRADE_SEMESTER_UNCERTAIN`；按解析考试源口径为 上 2,178 / 下 2,105 / 不明 7,471）。

学科组数：数学 3,020、化学 2,497、物理 1,581、历史 1,184、英语 1,093、语文 1,011、生物 985、政治 909、地理 873（另有 145 个教材/非学科目录组）。

证据：`reports/pairing.jsonl`（13,299 行，含每文件 SHA/格式/SHA 唯一性）与 `reports/pairing_summary.json`。

**限制**：本轮配对是文件名主干级；未对 9,438 对 DOCX/PDF 全量做"题目数量/文本相似度"内容级二次确认。文本型 PDF 的题目数量与解析结果在 Manifest 中保留了独立统计，可供 MIMO 抽查；扫描型 PDF 无法做文本级比对。

---

## 5. 解析与 Candidate

### 5.1 解析覆盖

| 来源 | 文件/考试源 | 成功解析 | 失败/未处理 |
|---|---|---|---|
| DOCX | 9,721 | 9,667 | 3 损坏；51 个教辅/教材排除 |
| PDF（仅文本型、无 DOCX 对应） | 1,225 | 1,225 | — |
| PDF（仅混合型、无 DOCX 对应） | 795 | 795 | 解析成功但 **0 个 unit 通过门禁**（文本层不完整） |
| PDF（仅扫描型、无 DOCX 对应） | 1,594 | 0 | 未执行 OCR，保留盘点与原因 |
| DOC（Word COM 逐文件转换后） | 67 | 67 | 0（见 §10 环境说明） |
| PDF（有 DOCX 配对） | 9,438 对中的 PDF | 作为版式证据记录，不重复建题 | — |

- 解析考试源总数：**11,754**。
- 解析题目总数：**231,336**。
- 生成 Manifest：11,754 份（每考试源一份，含 units、状态、原因、来源 SHA）。
- Candidate 状态：
  - `READY_FOR_ADMISSION`：**78,544**
  - `NEEDS_REVIEW`：**152,792**（保留 Manifest + 原因，不进入正式库）
- 说明：非 READY 的 unit 以 Manifest 级 Candidate 保留（`status=NEEDS_REVIEW` + `reasons`），**没有**向 QCore 候选表插入 15 万条未审候选；这是为避免污染正式候选队列的显式设计选择。

### 5.2 发布门禁（本批次确定性规则）

仅当以下全部成立才进入 Admission：

1. 选择题（single_choice / multi_choice）；
2. 恰好 4 个选项 A–D，选项文本非空；
3. 答案必须是单个字母（单选）或 2–4 个字母集合（多选），且属于选项标签；
4. 题干、选项、材料源行全部为纯文本行（不含图片/表格/媒体行）；
5. 无复合小问（`composite`）、无空题干、无缺答案；
6. 题干非空且长度 ≥ 5；
7. 答案区可定位（行号可追溯）。

**说明**：图像题、公式图题、表格题、复合题、填空/简答/作文题、无答案题均未发布，保留为 `NEEDS_REVIEW`。这不是"解析失败"的同义词，而是本轮发布范围的质量边界。

### 5.3 拒绝原因分布（可重叠）

| 原因 | 次数 |
|---|---|
| `option_count`（选项数≠4/未解析出完整 A–D） | 91,208 |
| `non_choice`（非选择题） | 87,192 |
| `answer_not_letter`（答案非字母/答案区为解析文本） | 85,187 |
| `missing_answer` | 75,350 |
| `non_text_source_line`（题干/选项落在表格或媒体行） | 65,774 |
| `contains_image` | 57,800 |
| `answer_not_single_letter` | 22,341 |
| `single_answer_not_one` | 21,842 |
| `stem_too_short` | 4,178 |
| `empty_option` | 3,620 |
| `options_less_than_4` | 3,571 |
| `no_stem` | 3,333 |
| `answer_not_letter_set` | 1,008 |
| `non_text_material` | 890 |
| `answer_option_mismatch` | 575 |
| `answer_not_single` | 63 |

---

## 6. Admission 与 QCore 增量

- 通过现有 `strict_adapter.admission.admit()`（含 `enforce_content_audit`）与 `strict_adapter.ingest.persist_mapping()` 完成；未直接写 QCore 表，未绕过审计。
- 发布通过现有状态机 `approve_revision` + `publish_revision` + `append_state_snapshot` 完成，均有 `qcore_state_history` 记录。
- Admission/发布：**78,257** 次发布状态写入（其中 77,958 次为本次新增 admitted，299 次为 DOC 复跑/已存在题目的重复回放）；失败：**287**（0.37%）。

### 6.1 QCore DELTA

| 指标 | 执行前 | 执行后 | DELTA |
|---|---|---|---|
| Questions | 175 | 78,425 | +78,250 |
| Revisions | 193 | 78,450 | +78,257 |
| Instances | 175 | 78,425 | +78,250 |
| Candidates | 193 | 78,450 | +78,257 |
| Published | 169 | 78,419 | +78,250 |
| Unpublished | 6 | 6 | 0 |

DELTA 说明：78,257 次 Admission 中有 7 次命中已存在 Question 的同一 source anchor 并追加 Revision（内容哈希不同），因此 Question 净增 78,250、Revision 净增 78,257。7 个受影响题目均已发布最新 Revision，未删除旧 Revision。

### 6.2 分学科（生产库中 `source_document_id LIKE 'g10-%'` 的 Instances）

| 学科 | Instances | Admission 成功 | 失败 |
|---|---|---|---|
| 化学 | 13,622 | 13,604 | 37 |
| 历史 | 13,127 | 13,023 | 51 |
| 政治 | 10,285 | 10,259 | 26 |
| 生物 | 10,004 | 10,004 | 72 |
| 地理 | 9,353 | 9,213 | 24 |
| 语文 | 7,027 | 7,021 | 13 |
| 物理 | 5,530 | 5,530 | 21 |
| 数学 | 5,013 | 5,015 | 17 |
| 英语 | 4,289 | 4,289 | 26 |
| 合计 | 78,250 | 77,958 | 287 |

（"Admission 成功"为本次运行的 admitted 计数；因重跑/重复回放，Published 计数包含已存在题目，合计 78,257。Instances 是最终库内事实数。）

### 6.3 分学科 Candidate 概览

| 学科 | 解析考试源 | 解析题目 | READY | NEEDS_REVIEW | 库内发布 |
|---|---|---|---|---|---|
| 语文 | 910 | 18,668 | 7,042 | 11,626 | 7,027 |
| 数学 | 2,707 | 45,325 | 5,032 | 40,293 | 5,013 |
| 英语 | 971 | 21,668 | 4,315 | 17,353 | 4,289 |
| 物理 | 1,386 | 25,123 | 5,551 | 19,572 | 5,530 |
| 化学 | 2,095 | 39,415 | 13,662 | 25,753 | 13,622 |
| 生物 | 900 | 20,968 | 10,076 | 10,892 | 10,004 |
| 历史 | 1,125 | 22,115 | 13,178 | 8,937 | 13,127 |
| 地理 | 807 | 20,415 | 9,377 | 11,038 | 9,353 |
| 政治 | 835 | 17,406 | 10,311 | 7,095 | 10,285 |

---

## 7. 验证

### 7.1 Student API（生产 `:8801`）

- `/student/questions?limit=N`：新增题目可列出；`subject` 由 `source_document_id` 正确解析，九科均非空。
- `/student/questions/{id}`：题干、选项、正式答案、教师解析可见；`answer_visible/explanation_visible` 正常。
- 抽查九科各 1 题：均为 4 选项、答案字母、subject 正确；代表性题干/选项/解析内容与源文一致。
- 未降低既有门控逻辑；`published` 由状态机写入 `qcore_state_history`，Student API 只读。

### 7.2 DeepTutor QCore 正式事实

使用 `deeptutor.services.qcore_context.build_qcore_context()`，以新增题目 + 当前 revision 调用，返回 `QCORE_FORMAL_FACT` 段（题干、选项、正式答案、正式解析）。说明 DeepTutor 的 QCore 读取链路可直接消费本轮新增数据。

**未重跑** DeepTutor 浏览器端到端（web/chat 全链路）；本轮只验证其正式事实组装函数与 Student API 合约。该限制已记录。

### 7.3 回归与数据完整性

- 45 个跨九科教师版 DOCX 试运行：454/454 Admission 成功。
- 100 个考试源扩大试运行：853/853 成功，0 失败。
- 全量：78,544 READY 中 78,257 成功发布（99.63%），287 失败均有记录。
- 未使用 LLM 参与抽取/答案生成/写入；流水线为确定性规则。
- 原始文件未被修改；SHA256 盘点为只读扫描。
- 既有 QCore 175 题未改动：执行前后 175 道题的状态快照未变（仅增量发布）。
- LML 141/9,723/5,048/14,006 不变；V0.1 manifest SHA 不变；KFC 未触碰。
- Preprocessing 8 项 dirty 文件保持原样（见 §9）。

### 7.4 失败分类（287）

| 类型 | 数量 | 原因 |
|---|---|---|
| `ContentAuditError` | 282 | 选项/题干含数学不等号 `<`、`>`，现有审计 `_strip_tags` 把 `<...>` 当 HTML 标签剥除，导致 `traceable=false`（已用化学 Q3 复现：`Q1+Q2<2Q3`） |
| `ValueError: empty stem` | 5 | 门禁后题干块为空（源行与选项同线等边缘情形），fail-closed 未入库 |

282 个失败 unit 的 Manifest/Source 保留；若后续修复审计的标签剥离规则，可从同一 Manifest 重跑，不需要重新解析源文件。

### 7.5 已知解析缺陷（DOCX 损坏）

3 个 DOCX 失败：
- `2021/月考/地理/...docx`：`XMLSyntaxError: AttValue length too long`。
- `2023/(下)期中/数学/2023北京九中...docx`：`BadZipFile: Bad CRC-32 word/media/image1.jpeg`。
- `2023/月考/化学/2023北京北师大实验中学...docx`：`BadZipFile: Bad CRC-32 word/media/image9.png`。

原件保留，未做修复/替换。

---

## 8. 本轮代码与运行工件

### 8.1 代码（新增，未提交、未推送）

`Preprocessing/exam_import/`：

| 文件 | 职责 |
|---|---|
| `inventory.py` | 全量 SHA256/格式/PDF 类型/DOCX 结构盘点（SQLite + JSONL） |
| `extract.py` | DOCX/PDF → 行级 canonical text（保留行号/页号/图片标记） |
| `segment.py` | 题号/选项/答案区/解析区/材料切分（确定性规则） |
| `candidate.py` | Manifest unit + Contract Candidate + 复用 Admission/持久化/发布 |
| `batch.py` | parse / parse-pdf / parse-doc / admit 批处理，支持断点与幂等 |
| `pairing.py` | 双格式身份组、PDF-only 选择、配对报告 |

未修改 `Question Core`、`DeepTutor`、`Preprocessing` 既有代码；`candidate.py` 仅在运行时将 `strict_adapter.ingest.ADAPTER_VERSION` 对齐为本适配器版本，以保证幂等查重命中。

### 8.2 工件（`Question Core/runs/grade10_exam_import_01/`，已被根 `.gitignore` 的 `runs/` 忽略）

```
inventory/inventory.sqlite3 / inventory.jsonl     # 22,946 行 SHA256 + 结构/PDF 类型
reports/pairing.jsonl / pairing_summary.json       # 13,299 组配对
artifacts/exams/<exam_id>/index.json               # 解析索引 + gated units
artifacts/exams/<exam_id>/manifest.json            # 每考试源 Manifest
artifacts/exams/<exam_id>/source.md                # 行级 canonical text
artifacts/exams/<exam_id>/admission.json           # 本考试 Admission 结果与失败
artifacts/doc_converted/                           # 67 个 DOC→DOCX 派生工件
metrics.json / subject_summary.json / pilot_result.json
qcore_pre_g10.dump                                 # 执行前生产库备份
tools/*.py                                         # 本次运行的辅助脚本
```

Manifest 结构（每 unit）：`unit_id / unit_type / question_numbers / printed_number / original_question_type / section / stem_lines / options / questions_lines / material_lines / answer_lines / answers / answer_completeness / status / reasons`；`answers` 含 `slot_id/value_text/evidence_lines/status`。

重跑方式：`python Preprocessing/exam_import/batch.py --phase parse --workers 6`（解析）；`--phase admit --db-url <生产 DSN> --workers 6`（Admission+发布，幂等）。

---

## 9. 未受影响项与 Git

- Root HEAD：`42c4ca3230009a666bc85e42dffda5711f3018eb`（未变）
- DeepTutor HEAD：`ef08a64767ce90cb32d6ffe18200e529f74a2c3a`（未变）
- Preprocessing HEAD：`5c3f4d388b01b38b9a06eafef7ae4cde1dd925f0`（未变）
- Preprocessing 8 项既有 tracked dirty 全部保留：`bugs.md`、`data/ocr_page_usage.json`、`log.md`、`logs/ocr_batch_log.txt`、`ocr_service/batch_convert_pdf.py`、`prd.md`、`scripts/pac_ocr_runner.py`、`scripts/reslice_pipeline.py`。
- 本任务未 commit、未 push。建议提交（待 Owner 授权）：
  - `Preprocessing` 新分支/提交：`feat(exam-import): grade10 dual-format exam import pipeline`（仅 `exam_import/` 与本文档；不包含 `runs/`、原始试卷、Token）。
  - Root 文档提交：`docs(acceptance): grade10 exam import final report`。
- 未提交 `Question Core/runs/`、原始 PDF/DOC/DOCX、数据库 dump、日志。

---

## 10. 限制与未处理项（必须随交付披露）

1. **扫描型 PDF 未 OCR**：2,097 个扫描 PDF（其中 PDF-only 1,594 个）未进入解析；另 1,014 个混合 PDF 中 PDF-only 795 个已尝试文本层解析，但文本层不完整，**0 个 unit 通过门禁**。本轮按"必要时 OCR"的边界未批量调用 PaddleOCR-VL，避免 13k PDF 级 OCR 风险与不可恢复长任务；保留盘点与 PDF 类型，可后续专项 OCR。
2. **混合型 PDF 无产出**：795 个混合型 PDF 已解析，但文本层不足以支持题号/答案区识别，保留为 `NEEDS_REVIEW`，未发布。
3. **发布范围仅文本完整的选择题**：152,792 个 `NEEDS_REVIEW` 包含非选择题（简答/填空/作文）、图像题、公式图题、表格题、复合题与答案不规范题。未以降低门禁换取通过率。
4. **图像/公式资产未入库**：本轮未把 DOCX media / PDF 图像作为 QCore Asset 发布；含图/公式图的题目全部留在 Candidate，避免"图丢失仍发布"。
5. **解析/答案格式局限**：部分教师版答案区为"解析在前、答案嵌在解析中"或答案表；已支持 `【答案】`、`故选：X`、`1-5 DBBDB` 范围、英文简答列表等常见形态，但仍存在 `answer_not_letter` 85,187 次与 `option_count` 91,208 次拒绝。
6. **材料关联为启发式**：阅读材料通过题前 prelude 推断；部分阅读题可能没有挂上材料。未做全量材料-题目关系审计。
7. **282 个审计失败**：现有 `content_audit._strip_tags` 把 `<`/`>` 当 HTML 标签，数学不等式题被误判；已保留 Manifest，可在修复审计规则后从同一 Manifest 重跑。
8. **配对为文件名级**：13,299 组未做全量内容相似度复核；`汇编` 目录中的合订本/多卷合并可能被当作一个"考试源"，影响"唯一试卷数"的严格性。
9. **学期不明 7,471 个考试源**：目录/文件名未携带学期信息（汇编、月考、分班考等），按 `GRADE_SEMESTER_UNCERTAIN` 保留，未强行归类。
10. **7 个题目各追加 1 个 Revision**：来自同一 anchor 的二次 Admission（内容哈希不同）；旧 Revision 保留未删，最新 Revision 已发布。
11. **DeepTutor 浏览器端到端未重跑**：仅验证 Student API 与 `build_qcore_context`；未启动 web/chat 全链路。
12. **解析器未覆盖 PDF 表格/双栏复杂版式**：PDF-only 文本型解析按阅读顺序行文本，复杂表格/双栏可能错序；此类题多在门禁被拒。
13. **DOC 转换环境说明**：67 个 DOC 已全部转换为 DOCX（逐文件 Word COM + Start-Process 超时控制，0 失败）；转换工件在 `artifacts/doc_converted/`，原始 DOC 未修改。

---

## 11. MIMO 复核清单（只读）

建议 MIMO 优先核验：

1. `inventory.sqlite3` 与源目录文件数/路径一致；随机抽取 20 个 SHA256 与源文件重算一致。
2. `pairing.jsonl` 中随机 20 组：DOCX/PDF 是否确实同一试卷；`MATCHED_VERSION_VARIANT` 的 68 组是否保留差异。
3. 随机 30 个 `artifacts/exams/*/manifest.json`：units 行号区间、status、reasons 与 `source.md` 对应。
4. 随机 30 个 `admission.json`：admitted/failed 与 QCore 记录可对应；失败原因可复现。
5. 随机 20 道生产 QCore 新题：Student API 题干/选项/答案/解析与 `source.md`、源 PDF 比对。
6. QCore DELTA：`qcore_questions` 增量 78,250、`qcore_state_history` 最新快照 published 增量 78,250、旧 175 题状态未变。
7. LML/KFC/V0.1：`qcore_dev_test.learning_materials` 计数 141/9,723/5,048/14,006；V0.1 manifest SHA `56076aee…`；KFC 无改动。
8. 确认原始 `original/高一` 未被修改（文件 mtime/SHA 与盘点一致）。
9. 确认未 push：三仓库 HEAD 未变；`Preprocessing/exam_import/` 未提交。
10. 确认无 LLM 写入路径：流水线仅规则解析 + 现有 Admission/状态机；QCore 写入调用栈不含 LLM。

---

## 12. 关键证据路径

| 内容 | 路径 |
|---|---|
| 盘点 SQLite | `Question Core/runs/grade10_exam_import_01/inventory/inventory.sqlite3` |
| 盘点 JSONL | `.../inventory/inventory.jsonl` |
| 配对报告 | `.../reports/pairing.jsonl`、`.../reports/pairing_summary.json` |
| 每考试 Manifest/索引/源文/Admission | `.../artifacts/exams/<exam_id>/` |
| DOC 转换工件 | `.../artifacts/doc_converted/` |
| 汇总指标 | `.../metrics.json`、`.../subject_summary.json` |
| 试运行 | `.../pilot_result.json` |
| 执行前备份 | `.../qcore_pre_g10.dump` |
| 代码 | `Preprocessing/exam_import/` |

---

## 13. 最终声明

- 本报告所有数量来自 2026-12-06 实际运行结果，未用估计值替代。
- 未发布题目未被静默丢弃：每一条都在对应 Manifest 中带 `status` 与 `reasons`，可按 exam_id/unit_id 追溯。
- 未以降低质量门禁、修改统计口径或删除异常样本提高通过率。
- 正式发布只经过现有 Admission + 状态机；LLM 未直接写入 QCore。
- 本轮不自动授权代码推送；提交与推送建议见 §9，等待 Owner 裁决。
