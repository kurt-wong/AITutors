# FINAL_REPORT — NINE-SUBJECT CAPABILITY REMEDIATION

- 执行方：DSH
- 日期：2026-12-08
- 状态：**REPORT CORRECTION COMPLETE**（仅报告/台账勘误，未重跑生产）
- 复核：MIMO 独立只读
- 约束：未新增/修改 Question、Revision、发布状态；未重跑 OCR/批次；未改原始文件；未 commit/push。

---

## 0. 本次勘误（三项）

1. **QCore 终态**
   - Questions **227,354**
   - Revisions **242,752**
   - Published **227,339**
   - Unpublished **15**
   - 本轮 Delta：Questions/Published 均 +3,911（不以四态迁移量 4,141 代替新增题数）。

2. **OCR 重分类**
   - DOCX **1,597**
   - DOC **15**
   - PDF **0**
   - Total **1,612**
   - 该 1,612 是 DOCX/DOC 提取与内容门问题，不是 PDF OCR 失败；OCR 探测批已隔离，生产数量为 0。

3. **剩余 SYSTEM 分类**（现行唯一口径）

| Category | Units |
|---|---:|
| DOCX_CONTENT_GATE | 1,305 |
| NOT_PRODUCED | 193 |
| DOC_CONVERSION_UNAVAILABLE | 79 |
| CONTENT_LIMITATION | 39 |
| OCR_GATE_OR_LEGACY_LABEL | 15 |
| RETRYABLE | 6 |
| NEW_QUESTION | 2 |
| **Total** | **1,639** |

## 1. 四态最终基线（231,336）

| Final conclusion | Units |
|---|---:|
| PRODUCED | **117,678** |
| DUPLICATE_OR_ALREADY_RESOLVED | **112,019** |
| SYSTEM_REMEDIATION_REQUIRED | **1,639** |
| SOURCE_DEFECT_CONFIRMED | **0** |
| **Total** | **231,336** |

- 231,336 行、231,336 distinct identity key。
- `SOURCE_DEFECT_CONFIRMED=0`：无 Unit 同时满足五条件+原始证据，未虚标。

## 2. Question 级（独立统计）

| 项 | 数量 |
|---|---:|
| Questions | **227,354** |
| Revisions | **242,752** |
| Published | **227,339** |
| Unpublished | **15**（table_content_loss） |
| 历史 CONTRACT_REPAIR_REQUIRED | **1,178**（Question 级另册，不并入 Unit 1,639） |

## 3. 剩余 1,639 的边界与最小方案

- **DOCX_CONTENT_GATE 1,305**：表格/图片/多行选项残余；需稳定表格→题目关联与 OptionItem 子行/字符范围。
- **NOT_PRODUCED 193**：逐题拆失败原因。
- **DOC_CONVERSION_UNAVAILABLE 79**：DOC 提取/构建失败；已有 `source.md` 的继续走 DOCX-only，其余需可靠转换。
- **CONTENT_LIMITATION 39、OCR_GATE_OR_LEGACY_LABEL 15、RETRYABLE 6、NEW_QUESTION 2**。
- 均非源缺陷；未放低 Content Audit / Admission。

## 4. 交付与核对

- `final_unit_closure.csv`：231,336 行 / 231,336 distinct。
- `final_unit_closure_summary.csv`：四态汇总。
- `remaining_disposition.csv`：1,639 Unit + Question 级记录，七类合计 1,639。
- `database_integrity_report.md`：数据库终态与完整性。
- `test_report.md`：410 passed / 61 skipped / 12 environment errors。
- `MIMO_REVIEW_PACKAGE.md`：同一现行口径。
- `deliverables_manifest.json`：重新生成的 SHA256。
