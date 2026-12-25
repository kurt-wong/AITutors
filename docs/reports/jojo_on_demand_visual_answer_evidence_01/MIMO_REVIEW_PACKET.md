# MIMO 独立只读复核包

任务：`AITUTORS-JOJO-ON-DEMAND-VISUAL-ANSWER-EVIDENCE-ENHANCEMENT-01`
状态：`MIMO REVIEW: PENDING`（尚未收到独立 MIMO 结论；不声明 PASS）

## 复核范围（只读）

- 代码：
  - `DeepTutor/deeptutor/services/student_paper/visual_evidence.py`
  - `DeepTutor/deeptutor/services/student_paper/answer_sheet.py`
  - `DeepTutor/deeptutor/services/student_paper/models.py`
  - `DeepTutor/deeptutor/services/student_paper/__main__.py`
  - `DeepTutor/tests/services/test_student_paper_visual_evidence.py`
  - `DeepTutor/tests/services/test_student_paper_answer_sheet.py`
- 数据证据目录：`Question Core/runs/jojo_on_demand_visual_answer_evidence_01/`
- 备份：该目录 `backups/`；初始备份 `mastery-answer-sheet-ocr-20261215-234422.db` / `chat_history-answer-sheet-ocr-20261215-234422.db`
- 报告：`docs/reports/jojo_on_demand_visual_answer_evidence_01/REPORT.md`

## 复核清单

1. 32 条 `official_answer` 撤回是否都有“学生手写/学生填表”依据；旧值/原因是否保存在 `official_answer_history`；是否改变任何既有 verdict。
2. 59 条新增答案（49 答题纸 + 10 视觉）是否有 source/page/crop 或 OCR 来源；是否误覆盖既有 576 条作答或 48 条旧 needs_review。
3. 26期中数学 q8（学生 C，官方 D）和强基 q9（学生只写 7/3；旧 7/3 官方答案撤回；LLM solution 判不完整）两条新错题是否成立；q9 是否有足够人工抽查依据。
4. 26期中化学 q27 红笔 A 混入 `(2) CA` 是否已撤回，是否仍有 answer 字段污染；证据是否保留为 rejected 并变为 ungradable。
5. 既有 42 条 correct、3 条 incorrect、4 条 needs_review 活跃官方答案污染风险是否已如实列出而未静默覆盖。
6. 验证样本映射：26期中物理 printed 15/16/17 对 request 14/15/16；1 条已判分参考、4 条官方答案审计是否已从覆盖统计剔除但如实披露。
7. Provider 外发：视觉是否仅 crop；答题纸 OCR 整页送 PaddleOCR 是否已明确披露；授权边界是否可接受。
8. 是否新增独立视觉系统/第二个 DB/Judge API/新表；是否改 QCore 正式数据/LML/Preprocessing。
9. 回归测试 160 passed 的真实性；最终 834/576/64/48/987/101 保留。
10. 是否还有会把 red 当学生、把学生当 official、把低置信度当错题的路径。

## 已知待决

- 缺失覆盖率未达 ≤10%：仍 199/834（23.86%）。
- 既有活跃官方答案污染 49 条未处理。
- 41 条新答题纸 needs_review + 1 条视觉 needs_review 需人工/视觉二次抽查。
- 2 条长答案未解析、1 条跨题号 attempt、1 条红笔污染撤回、15 条缺答题纸图。
- 货币成本未取得（本地无单价）；token/耗时已记录。
- 严格的“已判分记录不再送视觉”口径下，本轮的 5 次验证调用（4 审计 +1 映射参考）应视为需要复核的流程偏差；均未写入。
