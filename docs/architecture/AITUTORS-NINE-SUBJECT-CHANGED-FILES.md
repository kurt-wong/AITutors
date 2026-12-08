# changed_files_and_git_status.md

- 日期：2026-12-08（任务 FINAL-TAIL-CLOSURE 收口）
- Git：**未 commit / 未 push / 未 reset / 未 clean / 未 stash**
- 服务：未重启（QCore 8801、Retrieval 8810、DeepTutor 18010、Web 3000 保持运行）

## 1. 三仓库 HEAD 与 dirty 状态

| 仓库 | HEAD | Branch | Dirty |
|---|---|---|---|
| Root（AITutors） | `42c4ca3230009a666bc85e42dffda5711f3018eb` | main | 本任务代码/测试/文档修改 + 既有未跟踪报告；Preprocessing、DeepTutor gitlink 变更保持原状 |
| DeepTutor | `87a100ff4e99738240d30f7e98dfcc4986f034f9` | aitutor/deeptutor-integration | 28 行既有 dirty，未处理 |
| Preprocessing | `5c3f4d388b01b38b9a06eafef7ae4cde1dd925f0` | main | 8 项既有 tracked modified **全部原样保留** |

Preprocessing 既有 8 项（未被本轮触碰）：
`bugs.md`、`data/ocr_page_usage.json`、`log.md`、`logs/ocr_batch_log.txt`、`ocr_service/batch_convert_pdf.py`、`prd.md`、`scripts/pac_ocr_runner.py`、`scripts/reslice_pipeline.py`。

## 2. 本轮代码修改（Question Core）

| 文件 | 原因 |
|---|---|
| `question_core/contracts/v1/common.py` | 新增 AnswerStatus / ExplanationStatus |
| `question_core/contracts/v1/candidate.py` | CandidateCore 状态字段；答案 pending 不影响本体 complete |
| `question_core/contracts/v1/question.py` | Revision 增加 answer_status / explanation_status |
| `question_core/contracts/v1/__init__.py` | 导出新枚举 |
| `strict_adapter/mapper.py` | 内容轴完整性；答案 pending；声明答案不可表示时改 pending 而非 incomplete（485 修复关键） |
| `strict_adapter/admission.py` | Revision 透传状态 |
| `strict_adapter/ingest.py` | 追加 Revision 透传状态 |
| `strict_adapter/student_api.py` | 输出 pending 状态、不自动判分/不伪造解析；book-id subject 显示映射 |
| `strict_adapter/generic_executor.py` | **DOCX-only 独立输入**：source_pdf_path 可选、无 PDF 时 md 身份绑定、跳过 OCR 截断门 |
| `strict_adapter/extract.py` | 早前 P0 标签正则修复（`<`/`>` 比较符） |
| `strict_adapter/content_audit.py` | 早前页脚溯源对齐 |

## 3. 测试修改/新增

- 修改：`tests/persistence/test_serialize.py`、`tests/strict_adapter/test_mapper_real_manifest.py`、`tests/strict_adapter/test_missing_answer_slot.py`（schema hash/契约预期）。
- 新增：
  - `tests/strict_adapter/test_answer_pending_contract.py`（11 passed）
  - `tests/strict_adapter/test_docx_only_input.py`（2 passed）
  - `tests/strict_adapter/test_content_audit_footer_trace.py`
  - `tests/strict_adapter/test_manifest_line_range_contract.py`
  - `tests/strict_adapter/test_strip_tags_math.py`
  - `tests/strict_adapter/test_visible_text_math.py`

回归：**406 passed / 61 skipped / 12 environment errors**（tmp_path 权限问题，非断言失败）。

## 4. 运行产物（gitignored `runs/`）

- `Question Core/runs/grade10_exam_import_01/`：官方包、批次日志、recon、deliverables、DOCX-only 包与运行记录。
- 未将这些运行产物纳入 Git 修改；未新增根目录临时文件。

## 5. 文档

- `docs/architecture/provenance_audit_amendment.md`（口径勘误）
- 本轮最终报告副本（生成后）：`AITUTORS-NINE-SUBJECT-FINAL-REPORT.md`、`...-DATABASE-INTEGRITY.md`、`...-TEST-REPORT.md`、`...-MIMO-REVIEW-PACKAGE.md`、`...-FORMAT-INDEPENDENT-AUDIT.md`
- 均为未跟踪新文件，不 commit。

## 6. 原始文件

- 未修改任何 PDF / DOC / DOCX / IMG。
- 抽样 100 个原始文件 SHA256 与制品索引一致（100/100）。

## 7. OCR RETRY 专项（2026-12-08 下午）

- 新增测试：`Question Core/tests/strict_adapter/test_ocr_retry_client.py`（3 passed）。
- 运行工具（gitignored `runs/`）：`tools/ocr_retry_batch.py`、`tools/ocr_native_probe.py`、`tools/test_ocr_tls12.py`、`tools/test_ocr_httpclient_multipart.py`、`tools/build_ocr_pdf_packages.py`、`tools/write_ocr_retry_reports.py`、`tools/write_ocr_inventory_updated.py`。
- 核心代码本轮未修改（TLS1.2 传输修复在运行工具内，未改正式 OCR 客户端 `batch_convert_pdf.py`；该文件属 Preprocessing 既有 dirty，未触碰）。
- 仍未 commit/push；HEAD 不变。
- OCR Token 未出现在任何文件/报告/输出中。

## 8. REMAINING UNIT DEFECT 专项

- 核心代码：未修改。
- 运行工具（gitignored）：`build_doc_packages.py`、`fix_doc_withdrawn.py`、`republish_doc_prior.py`、`investigate_remaining.py`、`doc_prior_state.py`、`inspect_doc_run.py`。
- 数据：DOC run 507 新题 + 438 existing revision；438 恢复 Revision；四态 closure 更新。
- 未 commit/push；Preprocessing 8 项 dirty 未触碰；原始文件只读；Token 未泄露。
- MIMO 复核后新增：`restore_doc_pre_doc.py`（以 pre-DOC published revision 为源）、`verify_doc_true_restore.py`；证据 `recon/doc_true_restore.jsonl`（438/438）。
- 剩余修复任务新增：`fix_unpublished22.py`、`fix_acceptance6.py`、`probe_option_remediation.py`、`investigate_remaining.py`；证据 `recon/unpublished22_fix.jsonl`、`recon/acceptance6_fix.jsonl`、`defect_evidence_summary.json`。
- Capability 批次新增：`build_option_remediation.py`、`ocr_gate_batch.py`、`build_remaining_evidence.py`、`probe_options_lines_span.py`、`show_produced_options.py`；证据 `prod_option_remediation_run/`、`remediation_batches.csv`、`ocr_gate_retry/`。
- 核心代码修正：`strict_adapter/rules.py` 增加 canonical `multi_choice` / `fill_blank` 映射（显式、非 catch-all）；`tests/strict_adapter/test_rules.py` 增加对应测试（410 passed）。
- Mapper 新增“选项行内未引用图片资产”登记与选项 ImageBlock 插入（`strict_adapter/mapper.py`），用于 DOCX 表格图片选项；测试 410 passed。
- 仍未 commit/push；HEAD 不变；Preprocessing 8 项 dirty 未触碰。
