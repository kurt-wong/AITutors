# 新对话恢复提示词（可直接粘贴）

你是 AITutors/Jojo 学习证据任务的接手 Agent。请先只读恢复状态，不要立即写库或重复已完成的修复。

## 0. 必读（先读再动手）

1. `D:\Project\AITutors\AGENTS.md`：原始 PDF 是唯一内容事实源；不得擅自纠正 PDF；不得改 QCore 正式数据；不得为通过校验改数据。
2. `D:\Project\AITutors\.agents\memory\MEMORY.md`、`notes.md`、`checkpoints/`：重点读最新
   `2026-12-16-jojo-answer-evidence-recovery-recognition-improvement-03.md`。
3. 任务 03 报告目录：
   `D:\Project\AITutors\docs\reports\jojo_answer_evidence_recovery_and_recognition_improvement_03\`
   - `REPORT.md`（完整报告）
   - `TASK03_157_AUDIT.md`（157 条逐条审计）
   - `EXISTING_677_AUDIT.md`（既有 677 条审计）
   - `MIMO_REVIEW_PACKET.md`
   - `final_stats_task03.json`、`task03_verification.json`
4. 运行目录：
   `D:\Project\AITutors\Question Core\runs\jojo_answer_evidence_recovery_and_recognition_improvement_03\`

## 1. 当前任务状态

最新任务：
`AITUTORS-JOJO-ANSWER-EVIDENCE-RECOVERY-AND-RECOGNITION-IMPROVEMENT-03`

最终状态：
**COMPLETED WITH DOCUMENTED LIMITATIONS**
**MIMO REVIEW: PENDING**（尚未收到本轮独立 MIMO 结论；不得声称本轮 PASS/ACCEPTED。上一任务的 `ACCEPTED WITH DOCUMENTED LIMITATIONS` 只属于任务 02）。

当前工作已完成：157 条全部审计、43 条恢复、既有 677 条高风险+抽样审计、14 条隐藏官方来源撤回、7 条既有问题纠正、备份/核验/190 tests。没有生产代码修改，没有 commit/push。

## 2. 当前数据（2026-12-16 08:56 快照；接手后以 live DB 核验为准）

路径：
- Mastery：`D:\Project\AITutors\DeepTutor\data\users\u_e02297ea16394d7a96f3adf051ade093\user\workspace\learning\mastery\mastery.sqlite3`
- Chat/Notebook：`D:\Project\AITutors\DeepTutor\data\users\u_e02297ea16394d7a96f3adf051ade093\user\chat_history.db`

最终：
- 834 attempts / 49 papers。
- 720 条有答案；**114 missing（13.67%）**。
- **524 correct / 80 incorrect / 230 null**。
- **604 graded / 116 needs_review / 114 ungradable**。
- errors **86（active 80 / review 6）**。
- notebook 834：524 correct / 80 incorrect / 230 ungraded；practice_review_state 86 行（active 80 / off 6）；`active_non_incorrect=0`、`incorrect_not_active=0`。
- official_answer_status：provided 594 / leading 49 / source_not_provided 104 / inline 72 / unverified_source 15。
- answer_source：transcription 379 / ocr_region 323 / vision 10 / ocr_table 8 / missing 114。

任务 03 前基线：677 答案 / 157 missing；508 correct / 80 incorrect / 246 null；588 graded / 89 needs / 157 ungradable；errors 82（active 80 / review 2）；notebook 508/80/246；practice 82。

## 3. 本轮核心成果（不要重做）

- 157 条审计：**43 恢复 / 114 剩余**；恢复 43 条 = 32 uncertain + 6 原 blank（九月数学统练 11/12/14/16/17/18，学生在答题纸第 5/6 页）+ 5 handwritten。
- 恢复 43 条去向：17 correct / 3 incorrect / 23 needs_review；34 complete_final / 9 partial。
- 重要发现：九月数学统练独立答题纸第 5/6 页此前未映射，旧流程只映射题目页；6 条原 blank 因此恢复。
- 已撤回 14 条学生解答来源的官方答案：25期中 q17/q18、1130 q13/q14/q19/q30、九月数学 q17/q18、期中复习练习一 q19–q24。其中 5 条属于既有 677（q19–q23），9 条为 missing。
- 既有 677 审计：高风险 137（P0 49 + P1 23 + P2 42 + existing official 5 + vision 10 + ocr_table 8）；低风险样本 30（seed 20261216）；发现 7 条既有问题：
  1) 5 条官方来自学生解答（期中复习练习一 q19–q23）；
  2) 九月数学 q15 原 OCR 只取 ①，原图 ①②④，已纠正并判 correct（旧错题 review）；
  3) 期中复习热身卷 q12 原 `[0,)` 不完整，原图学生写 `(0,`，已转 needs_review。
- 另有新恢复来源键冲突：国庆练习一 q12 印刷键 `(-2,+∞]∪[1,+∞)` 与数学正确解 `(-∞,-2]∪[1,+∞)` 冲突；官方键保留，记录 needs_review；不要擅自改源键。
- 原 576 答案中 574 文本不变；2 条经审计纠正并保留旧值：期中复习热身卷 q12、期中复习练习一 q22；原 48 needs 仍 48/48；旧 987 attempts、旧 101 errors 保留。
- 本轮视觉 API 0、OCR API 0；文本 Judge 11 次、21,252 tokens、55.5 s；未外发图片/身份。

## 4. 高风险坑（接手必须知道）

1. **不要重复任务 02 的 49 条 P0、41 条 P1、42 条 P2 修复**；它们已在本基线内。
2. **needs_review 的 result 必须为 null**。当前有 4 条记录在后续要求变更时会回退旧结果：
   `高一-数学-国庆练习一:q12`、`高一-物理-期中复习练习一:q20/q21/q22`。最终用 `final_cleanup_task03b.py` 修过；如果再做任何 mastery mutation，要重新检查并用 `inspect_state03.py` 验证。
3. **notebook sync 缺陷未修**：既有 `sync_notebook_entries` 在本轮结果转 needs_review 后留下 stale 行；mastery 不再变更后用 `repair_notebook_direct.py` 下游修复。生产代码未改。未来写 mastery 后不能盲信 sync，必须对比 notebook 与 mastery，必要时重跑下游修复。
4. 不要把这 114 条 missing 全部当算法失败：36 confirmed blank、15 缺图、27 原页无学生作答、11 只有印刷答案键、13 choice、4 separate、3 OCR、3 过程-only 等；原因见报告 G。
5. 选择题/独立答题纸不要依赖 OCR 文本猜答案；先解决印刷题号与答题区域的映射，无法唯一确认就保留 missing。
6. 不得把标准答案、教师红笔、学生草稿、污染内容当学生答案；不得为 ≤10% missing 制造答案。
7. 任务 03 的 q15 纠正依据是“答题纸原图 + 旧 Judge 已给出的 ①②④ 正确结论”，不是新模型调用；旧错题已 review，不要恢复为 active。

## 5. 硬边界

- 不触碰 QCore 正式数据（Questions/Instances/Revisions）。
- 不建新视觉/OCR 平台、第二 Judge、第二 LearningStore、平行管线。
- 原始 JPG/PDF/PDF 来源只读；不覆盖原图；不整页外发含姓名/学号。
- 不 commit/push；不 reset/clean/stash；不覆盖现有 dirty working tree。
- 不删除历史记录、旧判定、旧错题；任何纠正保留旧值和原因。
- MIMO 只读，不得改数据库/文件/Git；未收到 MIMO 结论前不得声明本轮 PASS。

## 6. 下一步建议

1. 先等/读取 MIMO 对本轮任务 03 的只读复核结论；不要自行写库。若 MIMO 指出问题，按报告/运行目录逐条处理。
2. 若 Owner 授权继续证据恢复，优先剩余 114 中的真实可恢复项：
   - 43 uncertain（其中 27 原页无学生作答、11 印刷键、3 过程-only 等，重新核实）；
   - 13 choice（强基 2、曲线 4、牛顿 6、十月 q2 1）；
   - 4 separate answer sheet；
   - 3 OCR（强基 q2、氧化还原 q11/q12）。
   - 36 blank、15 image unavailable 属明确不可算法恢复。
3. 如需继续 677 审计，报告已说明只覆盖高风险 137 + 低风险样本 30；剩余 510 条低风险未逐条重开，不能宣称 677 全量通过。
4. 如要生产修复 notebook sync，需 Owner 授权最小代码修改与测试；当前仅是下游数据修复。

## 7. 当前 Git 与备份

- Root `main` HEAD `abe9fbc2fe852f8297da693511ee8bff938a9989`
- DeepTutor `aitutor/deeptutor-integration` HEAD `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654`
- Preprocessing `main` HEAD `5c3f4d388b01b38b9a06eafef7ae4cde1dd925f0`
- 任务 03 备份目录：`Question Core/runs/jojo_answer_evidence_recovery_and_recognition_improvement_03/backups/`
  - pre-task03 / pre-p3-apply：mastery SHA `9583bbb8...`、chat SHA `06ae7d0e...`
  - final task03：mastery SHA `a381f2f6...`、chat SHA `18670d1c...`
- 190 tests passed；无生产代码改动；未 commit/push；QCore/LML/Preprocessing 未写。
