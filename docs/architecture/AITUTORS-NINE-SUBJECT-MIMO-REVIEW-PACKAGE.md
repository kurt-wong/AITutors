# MIMO_REVIEW_PACKAGE — REMAINING UNIT DISPOSITION

- 日期：2026-12-08
- 复核方：MIMO（只读）
- 基线：Root `42c4ca323` / DeepTutor `87a100ff` / Preprocessing `5c3f4d388`；未 commit/push

## 1. 复核重点

1. DOC 是否按“现有读取→配对 PDF 交叉→转换（不可用）→分类”顺序探测；507 新题是否经正式链。
2. 438 个 DOC revision_added 是否被正确恢复为既有 Question（DUPLICATE），而非新增/覆盖。
3. OCR_SOURCE_DEFECT 抽样是否证明 PDF 可读（源内容存在），从而归 SYSTEM 而非 SOURCE_DEFECT。
4. 图片选项抽样是否证明 A–D 标签存在，从而归结构能力而非源缺陷。
5. `SOURCE_DEFECT_CONFIRMED` 是否为 0（无双人门槛证据时不虚标）。
6. 四态是否互斥且合计 231,336。
7. 22 unpublished 是否保持；历史 1,178 是否未改。
8. 原始文件/SHA、Token、Git 是否安全。

## 2. 证据

| 文件 | 用途 |
|---|---|
| `deliverables/FINAL_REPORT.md` | 调查与处置总报告 |
| `deliverables/remaining_disposition.csv` | 剩余 Unit + Question 级四态 |
| `deliverables/source_defect_evidence.csv` | 0 条（未确认源缺陷） |
| `deliverables/defect_evidence_summary.json` | OCR/选项抽样证据 |
| `deliverables/final_unit_closure.csv` / summary | 231,336 四态闭合 |
| `prod_doc_run/run_summary.json` | DOC 507 新题 + 438 revision |
| `recon/doc_withdrawn_correction.jsonl`、`doc_republish_correction.jsonl` | 438 恢复轨迹 |
| `deliverables/database_integrity_report.md` | 前后计数 |
| `deliverables/test_report.md` | 测试 |
| `deliverables/changed_files_and_git_status.md` | Git 状态 |

## 3. 核对值

| 指标 | 值 |
|---|---:|
| DOC 新 Question | 507 |
| DOC existing revision/恢复 | 438 |
| **438 真恢复（latest hash == pre-DOC hash）** | **438/438** |
| PRODUCED | 113,766 |
| DUPLICATE_OR_ALREADY_RESOLVED | 111,789 |
| SYSTEM_REMEDIATION_REQUIRED | 5,781 |
| SOURCE_DEFECT_CONFIRMED | 0 |
| QCore 终态 | 223,443 / 238,830 / 223,421 / 22 |
| 四态合计 | 231,336 |
| 测试 | 410 passed / 12 env errors |

## 3.1 阻断项修复证据（DOC 438）

- 第一次恢复使用“当前 latest published”（已被 DOC 内容覆盖）作为源，438 个恢复 Revision 的 hash 仍等于 DOC hash → MIMO 判定 0/438，REJECTED。
- 已改为：DOC Revision 首次 state 位置之前、最后一次 `publication=published` 的 Revision 作为恢复源，重新走正式 Revision → approve → publish。
- 独立 SQL：**438/438** 当前 latest published `content_hash` == pre-DOC `content_hash`；0 未恢复。
- 逐题证据：`recon/doc_true_restore.jsonl`（pre_doc_hash / wrong_restore_hash / new_restore_hash）。
- 历史 Revision 未删除；错误恢复 Revision 保留但不再是 current published。

## 4. 判定建议

- 若 438 的 latest published hash 仍等于 DOC hash / 不等于 pre-DOC hash → REJECTED。
- 若 438 existing 被计为新增或历史内容被覆盖 → REJECTED。
- 若把 DOC/OCR/选项能力问题写成 SOURCE_DEFECT_CONFIRMED → REJECTED。
- 若四态合计不等于 231,336 或存在重复 → REJECTED。
- 非阻断：剩余 5,780 SYSTEM（选项/OCR 门/MAP/DOC 失败）与 15 unpublished，均有具体原因；`remaining_disposition` 已将旧 `SOURCE_DEFECT` 标签改为 `OCR_GATE_OR_LEGACY_LABEL` 以避免误读。

## 5. REMAINING REMEDIATION（2026-12-08 晚）

| 项 | 结果 |
|---|---|
| 22 unpublished 重评 | 7 published（1 D + 6 验收归档）；15 仍 unpublished（table_content_loss） |
| 图片选项修复探测 | 30 个样本：admitted_complete 10、labels missing 17、error 3 → 全量生产会引入错误选项，保留 SYSTEM + 最小方案 |
| OCR_SOURCE_DEFECT | 抽样 PDF 可读；归 SYSTEM（提取/OCR 损失），保留重提取/重分段方案 |
| 四态 | PRODUCED 113,767 / DUPLICATE 111,789 / SYSTEM 5,780 / SOURCE 0 = 231,336 |
| 终态 | 223,443 / 238,837 / 223,428 / 15 |

非阻断复核建议：确认 15 unpublished 均为 table_content_loss；确认 5,780 SYSTEM 每行有 category/reason；确认无新增生产绕过正式链。

## 6. CAPABILITY REMEDIATION BATCH 2

- OptionItem gapped-D：三批累计 committed/published **963**。
- **更正**：1,612 个“OCR_SOURCE_DEFECT”实为 1,597 .docx + 15 .doc（0 PDF）；OCR 探测批已隔离，无生产。
- 正确路径 DOCX-only：79 卷 / 1,046 units → mapped 712 → admitted 706 → **committed/published 706**。
- 四态：PRODUCED **117,678**；DUPLICATE **112,019**；SYSTEM **1,639**；SOURCE **0** = 231,336。
- 生产：227,354 / 242,752 / 227,339 / 15。
- 批次台账：`remediation_batches.csv`；更正证据：`docx_gate_reclassification.csv`。

## 7. REPORT CORRECTION BASELINE（现行唯一口径）

- QCore：Questions **227,354** / Revisions **242,752** / Published **227,339** / Unpublished **15**。
- 四态：PRODUCED **117,678**；DUPLICATE **112,019**；SYSTEM **1,639**；SOURCE **0** = **231,336**。
- OCR 重分类：DOCX **1,597** + DOC **15** + PDF **0** = **1,612**；OCR 探测批生产 0。
- 剩余 SYSTEM：DOCX_CONTENT_GATE 1,305；NOT_PRODUCED 193；DOC_CONVERSION_UNAVAILABLE 79；CONTENT_LIMITATION 39；OCR_GATE_OR_LEGACY_LABEL 15；RETRYABLE 6；NEW_QUESTION 2；合计 1,639。
- 本次仅报告/台账勘误：未新增/修改 Question、Revision、发布状态，未重跑批次；未 commit/push。
- 复核建议：以数据库与 `final_unit_closure.csv` 为准，拒绝任何 227,354/227,339/+3,911 旧数字。



