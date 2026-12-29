# AITUTORS-GRADE10-QUESTION-IMPORT-ARCHITECTURE-RECOVERY-01 — 当前状态

- 日期：2026-12-06
- 任务状态：**进行中**（B2 全量、B3 剩余形态、D 未完成）
- 生产基线：Questions 78,712 / Revisions 90,783 / Published 78,706；高一 78,537 全部 Published
- 原始文件未修改；未 commit / 未 push

## A. 定向收口

| 项 | 结果 |
|---|---|
| A1 Preamble 行级重检 | 3,955 个 material 单元；追加 3,958 个 Revision |
| 最终 Published material | 3,678 |
| 仍含 Preamble 行 | 0（同一行级判定） |
| 多 Revision 题 body/answers 变化 | 0（11,985 个） |
| A2 Candidates | 78,737（修正原 86,825） |
| 287 条失败发布 | retry + line-plane + 直接修复组合路径；retry 结果文件为空，不能单独归因 |
| Restore 7 题 | 最新 Published content_hash 与原始 Revision 1 一致 |
| INVALID residual | 53 条合法相邻材料，保留并记录 |

## B1. 代码审计（完成）

见 `AITUTORS-GRADE10-QUESTION-IMPORT-ARCHITECTURE-RECOVERY-01-B1-AUDIT.md`。

结论：正式链路为 OCR → `reslice_pipeline.py` 正式 Manifest → `generic_executor` → mapper → admission → persist；DOC/DOCX 无正式入口；`exam-import-manifest/1` 缺 `image_assets`、图片/表格引用、`sub_questions`、`answer_evidence` 等字段。

## B2/B3. 正式链路试点（已完成的范围）

| 形态 | 规模 | 结果 |
|---|---|---|
| DOCX 选择题（文本） | 13 units | mapped/admitted 13 |
| DOCX 选择题（含 31 图、表格） | 18 units | mapped/admitted 18；5 new + 13 rev；2 Revision 含 TableBlock |
| DOCX 图片题 | 1 题 | Revision 含 Asset `img_0001` → `_imgs/img_0001.png` |
| PDF 文本 | 10 卷 / 66 units | mapped 66；admitted 58；persist 58 |
| DOCX 填空/多空 | 1 unit | mapped/admitted 1 |
| DOCX 复合题/13 小问 | 1 unit | mapped/admitted 1；Revision 14 bodies |
| DOCX 简答 | 1 unit | mapped/admitted 1 |

所有试点走 `strict_adapter.generic_executor` → 现有 Mapper/Admission/Revision/State；生产库未受影响。

## C. 历史来源标识（完成）

- `remediation/historical_provenance.jsonl`：78,537 行
- 格式：DOCX 71,459 / PDF 6,589 / DOC 489
- 标记 `HISTORICAL_NONSTANDARD_MANIFEST`
- 未改 QCore schema、未重导

## 未完成

1. **B2 全量**：正式包生成器扩展到 11,754 个考试源（含扫描 PDF 的 OCR 输入）；当前仅 DOCX 与 PDF 文本试点。
2. **B3 剩余**：作文/其他特殊题型；复杂材料嵌套与表格图归属的全量验证。
3. **D**：架构归并后重新评估 152,792 个 NEEDS_REVIEW；当前尚未开始。

## 证据

- `Question Core/runs/grade10_exam_import_01/arch_pilot/PILOT_SUMMARY.json`
- `arch_batch/BATCH_PILOT_SUMMARY.json`、`arch_pdf_batch/`
- `remediation/historical_provenance.jsonl`
- `remediation/preamble_trim.jsonl`
- `docs/architecture/AITUTORS-GRADE10-QUESTION-IMPORT-ARCHITECTURE-RECOVERY-01-B1-AUDIT.md`
