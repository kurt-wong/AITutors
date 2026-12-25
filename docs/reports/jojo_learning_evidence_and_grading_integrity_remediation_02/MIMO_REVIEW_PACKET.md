# MIMO 独立只读复核包 — AITUTORS-JOJO-LEARNING-EVIDENCE-AND-GRADING-INTEGRITY-REMEDIATION-02

状态：**MIMO REVIEW: PENDING**。DSH 尚未收到 MIMO 结论；不声明当前任务 PASS。

## 复核范围（只读）

- 主报告：`docs/reports/jojo_learning_evidence_and_grading_integrity_remediation_02/REPORT.md`
- 逐条表：`P0_RECORDS.md`、`P1_RECORDS.md`、`P2_RECOVERED.md`
- 数据证据：`Question Core/runs/jojo_learning_evidence_and_grading_integrity_remediation_02/`
  - `p0_classification.json`、`p1_decisions.json`、`p2_missing_ledger.json`
  - `final_stats.json`、`final_verification.json`、`final_tables.json`
  - `backups/`（pre-p0 / pre-p1 / pre-p2 / final）
- 上一任务证据（只读）：`Question Core/runs/jojo_on_demand_visual_answer_evidence_01/` 的 Phase 1/2 审计与表格。

## 复核重点

1. P0 49 条是否逐条分类：8 印刷官方键 / 40 学生手写或填表 / 1 来源不确定；是否出现错误撤回。
2. 原 official_answer、原 verdict、原 judge reason、原 error_record 是否在 `official_answer_history` / `grading_history` 完整保留。
3. 新判分是否基于真实证据：P0 2 新错题、P1 6 新错题、P2 8 新错题；是否存在错误判分、重复错题、错误题号匹配。
4. 41 条答题纸 needs_review + 1 视觉 needs_review 的 23/19 分类；q9 数学复核是否成立；q27 红笔拒绝是否仍有效。
5. P2 42 条恢复来源：26 条上一轮撤回 official 的 OCR 历史值、9 条氧化还原题面系数、7 条清晰选择/短填；是否把旧 official 值重新当 official（应否）。
6. 157 条剩余 missing 的分类与客观原因；是否存在应恢复而未恢复的明确证据。
7. 834 attempts / 49 papers / 987 old / 101 old errors / 原 576 作答 / 原 48 needs_review 是否保留；原 66 errors 是否保留；原判分历史是否可审计。
8. 是否新增第三方视觉/OCR 外发（本轮为 0）；是否有整页含姓名/学号外发（本轮无）。
9. QCore 正式数据、LML、Preprocessing 是否保持边界不变。
10. 是否存在环境性测试失败或未处理的 pending 状态（应为 0）。

## 关键已知事实

- 基线 635 answers / 199 missing / 545 graded / 90 needs / 479 correct / 66 incorrect / 66 errors。
- 最终 677 answers / 157 missing (18.82%) / 588 graded / 89 needs / 157 ungradable / 508 correct / 80 incorrect / 82 errors (active 80, review 2)。
- 原 576 答案 576/576 保留；原 48 needs_review 48/48 保留；旧 987/101 保留；原 66 errors 保留；新增 16 errors。
- 本轮视觉 API 0 次、OCR API 0 次；现有 Judge 文本调用 32 次，148,590 tokens；未外发图片。
- 2 条上一轮新增答案在 P1 复核中被人工修正（26期中数学 q22/q23）；旧 user_answer 保存在 `p1_review_history`，原 576 不受影响。
- `practice_review_state` 82 行，其中 80 个 active mistake；2 个 ungraded/needs_review 行已置 `is_mistake=0`（行未删除）。
- 190 passed；一次 Judge 对 1124 q11 的 invalid source-selection 重试两次失败，已转 needs_review。

## 待 MIMO 裁决的问题

- 是否接受 8 条印刷键验证、41 条撤回、23/19 P1 分类和 42 条 P2 恢复。
- 是否接受 15 条原 correct 因无可靠官方键进入 needs_review（而不是保留 correct）。
- 是否接受 P2 把 26 条上一轮撤回的 official OCR 值作为学生答案重新恢复（official 仍为空）。
- 是否接受 190 tests 与 QCore/LML/Preprocessing 边界声明。
