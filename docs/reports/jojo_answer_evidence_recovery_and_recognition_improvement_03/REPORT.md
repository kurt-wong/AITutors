# AITUTORS-JOJO-ANSWER-EVIDENCE-RECOVERY-AND-RECOGNITION-IMPROVEMENT-03

日期：2026-12-16
执行：DSH（Root Agent）；独立复核：MIMO（本轮尚未给出）；最终裁决：Owner
基线：`AITUTORS-JOJO-LEARNING-EVIDENCE-AND-GRADING-INTEGRITY-REMEDIATION-02` 最终验收结果（MIMO：ACCEPTED WITH DOCUMENTED LIMITATIONS）

## 最终状态

**COMPLETED WITH DOCUMENTED LIMITATIONS**

- 157 条剩余 missing 全部完成逐条证据审计；本轮恢复 **43** 条真实学生作答，157 → **114**。
- 最终缺失率 **13.67%**（114/834）；未达到 ≤10%，但未为压数字制造答案。
- 最终：720 条有答案；524 correct / 80 incorrect / 230 null；604 graded / 116 needs_review / 114 ungradable；86 error_records（active 80 / review 6）。
- 新恢复 43 条中：17 correct / 3 incorrect / 23 needs_review。
- 既有 677 条风险分层审计：高风险 137 条 + 低风险随机样本 30 条；发现并纠正 7 条既有答案/官方来源问题（详见 D）。
- 本轮视觉 API **0 次**、OCR API **0 次**；现有文本 Judge 11 次调用、21,252 tokens、55.5 s。
- 未改 QCore、LML、Preprocessing、原始 JPG/PDF；未改生产代码、未新建数据库/服务；未 commit/push。
- **MIMO REVIEW: PENDING**（本轮未收到独立 MIMO 结论）。

> 本轮的核心不是把 missing 压到某个数字，而是把剩余证据逐条盘清：43 条能可靠追溯的作答已恢复；114 条中 36 条确认空白、15 条缺图、27 条原页无学生作答、11 条只有印刷参考答案、其余是映射/标记/长答案/OCR/独立答案纸等明确限制。未恢复项目全部保留 `ungradable`，未用猜测填满。

---

## A. 执行摘要

1. **实际恢复 43 条**：32 条 uncertain、6 条原 blank（九月数学统练 11/12/14/16/17/18，学生答案在答题纸第 5/6 页，旧流程只映射了题目页）、5 条 handwritten_working（25期中 q17/q18、1130 q13/q14、十月物理 q16）。
2. **归属优先**：恢复前先核对原始题号/题号偏移/答题纸空间位置。43 条新恢复均有独立题目归属依据；43 条中 0 条出现已知归属错误。
3. **发现并纠正隐藏的官方答案来源问题**：14 条官方答案实际来自学生解答/学生答题纸，已撤回并保留历史：25期中 q17/q18、1130 q13/q14/q19/q30、九月数学 q17/q18、期中复习练习一 q19–q24。其中 5 条是既有 677 条中的记录（期中复习练习一 q19–q23）；9 条是本轮从 missing 中恢复的。
4. **既有 677 条质量审计发现 7 条问题**：
   - 5 条既有记录把学生自己的解答当官方答案（期中复习练习一 q19–q23）；已撤回官方答案，旧结果/旧错题保留，q20/q21/q22 从 correct/incorrect 转 needs_review。
   - 1 条既有答案提取截断（九月数学统练 q15：原 OCR 只取 ①，原图为 ①②④）；已纠正并判 correct（旧错题保留为 review）。
   - 1 条既有答案格式/完整性错误（期中复习热身卷 q12：原 `[0,)`，原图为学生只写 `(0,`、右端点空白）；已改为部分答案并转 needs_review。
   - 另有 1 条新恢复的来源答案键冲突（国庆练习一 q12：印刷键 `(-2,+∞]∪[1,+∞)` 与学生数学上正确的 `(-∞,-2]∪[1,+∞)` 冲突）；不修改 PDF/官方键，记录转 needs_review 并保留冲突证据。
5. **没有发现新的错误恢复/错误归属**：43 条新恢复答案均来自原图/原答题纸或已确认是学生解答的旧 OCR；没有把标准答案、教师红笔、草稿或污染内容当学生答案。
6. **未解决的 P0/P1 问题**：17 条映射/标记类 missing（13 选择题 + 4 独立答题纸）仍无法唯一确认，全部保留 missing；43 条 uncertain 未恢复，保留并逐条给出原因。MIMO 结论尚未给出。
7. **过程限制**：现有 notebook sync 在本轮 mastery 结果转为 needs_review 后留下 5 条下游 stale 投影；已用现有下游记录直接修复并留审计（`notebook_projection_repair.json`），未修改生产代码。该同步缺陷建议后续单独修复。

---

## B. 157 条逐条审计结果

完整 157 行逐条表见下。字段：原始分类 → 最终分类；`结果/状态` 为最终 LearningStore 结果；原因、证据与动作均对应原始日期/页码或明确的无证据说明。原始图 SHA、source_ranges 在 `task03_audit_157.json` 中逐条保存。

# Task 03 157 条逐条审计结果

| paper | q | 原始分类 | 最终分类 | 结果/状态 | 证据/动作 | 未恢复原因 |
|---|---:|---|---|---|---|---|
| 高一-化学-26高一期中化学 | 27 | separate_answer_sheet | red_contamination_rejected | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\化学\26高一期中化学-07.jpg | separate answer sheet/red contamination; no reliable student answer extracted |
| 高一-化学-十一作业一 | 8 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\化学\十一作业一-1.jpg p.1 \| 一、选择题 8（学生写 BD） | student answer recovered from original local image/history |
| 高一-化学-十一作业三 | 4 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\化学\十一作业三-1.jpg p.1 \| 一、选择题 4（学生写 C） | student answer recovered from original local image/history |
| 高一-化学-十一作业二 | 12 | uncertain | recovered/partial | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\化学\十一作业二-3.jpg p.3 \| 12（1）—（5）离子方程式；第（2）式漏沉淀符号 | 5 sub-answers present; (2) omits precipitate arrow, so not auto-graded. |
| 高一-化学-十月化学统练 | 18 | separate_answer_sheet | separate_answer_sheet_long_not_parsed | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\化学\十月化学统练-2.jpg | separate answer sheet/red contamination; no reliable student answer extracted |
| 高一-化学-氧化还原反应 | 5 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\化学\氧化还原反应-1.jpg p.1 \| 一、选择题 5（学生写 C） | student answer recovered from original local image/history |
| 高一-化学-氧化还原反应方程式书写 | 11 | ocr_or_alignment_failure | ocr_unreliable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\化学\氧化还原反应方程式书写-1.jpg | existing OCR is unreliable; original answer image not re-OCR'd in this pass |
| 高一-化学-氧化还原反应方程式书写 | 12 | ocr_or_alignment_failure | ocr_unreliable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\化学\氧化还原反应方程式书写-1.jpg | existing OCR is unreliable; original answer image not re-OCR'd in this pass |
| 高一-化学-氧化还原反应方程式书写 | 16 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\化学\氧化还原反应方程式书写-2.jpg p.2 \| 二、16 化学方程式与离子方程式 | student answer recovered from original local image/history |
| 高一-化学-氧化还原反应方程式书写 | 17 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\化学\氧化还原反应方程式书写-2.jpg p.2 \| 二、17 化学方程式与离子方程式 | student answer recovered from original local image/history |
| 高一-数学-0924周末练习 | 13 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\0924周末练习-2.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-1024周末练习 | 15 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\1024周末练习-2.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-数学-1127周末练习 | 15 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\1127周末练习-02.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-数学-1211周末练习 | 18 | uncertain | student_process_present_no_complete_final | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\1211周末练习-04.jpg | student working/graph exists but no complete final answer; not fabricated |
| 高一-数学-25高一期中数学 | 1 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-1.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 2 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-1.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 3 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-1.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 4 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-1.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 5 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-1.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 6 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-1.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 7 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-2.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 8 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-2.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 9 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-2.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 10 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-2.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 11 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-2.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 12 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-2.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 13 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-3.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 14 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-3.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 15 | image_unavailable | image_unavailable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-3.jpg | answer sheet image not available; no evidence to recover |
| 高一-数学-25高一期中数学 | 16 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-3.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-25高一期中数学 | 17 | handwritten_working | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-4.jpg p.4 \| q17 学生完整解答（原 official 的 {1≤x<2} 是学生 OCR 误读） | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-数学-25高一期中数学 | 18 | handwritten_working | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-4.jpg p.4 \| q18 学生完整解答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-数学-25高一期中数学 | 22 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-5.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-25高一期中数学 | 26 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\25高一期中数学-6.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-九月数学统练 | 11 | blank_or_unanswered | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\九月数学统练-5.jpg p.5 \| 答题纸 二、填空题 11 | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-九月数学统练 | 12 | blank_or_unanswered | recovered/complete_final | incorrect/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\九月数学统练-5.jpg p.5 \| 答题纸 二、填空题 12 | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-九月数学统练 | 14 | blank_or_unanswered | recovered/complete_final | incorrect/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\九月数学统练-5.jpg p.5 \| 答题纸 二、填空题 14（红笔 -5 为教师批注，不采用） | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-九月数学统练 | 16 | blank_or_unanswered | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\九月数学统练-5.jpg p.5 \| 答题纸 16 解答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-数学-九月数学统练 | 17 | blank_or_unanswered | recovered/partial | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\九月数学统练-5.jpg p.5 \| 答题纸 16—18 解答题（第 2 页） | old official was the student's own solution; it was moved to student evidence, not retained as official. |
| 高一-数学-九月数学统练 | 18 | blank_or_unanswered | recovered/partial | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\九月数学统练-6.jpg p.6 \| 答题纸 16—18 解答题（第 2 页） | old official was the student's own solution; it was moved to student evidence, not retained as official. |
| 高一-数学-十一月数学统练 | 18 | separate_answer_sheet | separate_answer_sheet_long_not_parsed | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\十一月数学统练-03.jpg | separate answer sheet/red contamination; no reliable student answer extracted |
| 高一-数学-国庆练习一 | 12 | uncertain | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\国庆练习一-2.jpg p.2 \| 二、填空题 12 | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-国庆练习一 | 14 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\国庆练习一-2.jpg p.2 \| 二、填空题 14 | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-国庆练习一 | 16 | uncertain | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\国庆练习一-3.jpg p.3 \| 三、解答题 16 学生完整解答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-数学-国庆练习一 | 17 | uncertain | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\国庆练习一-3.jpg p.3 \| 三、解答题 17 学生完整解答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-数学-国庆练习一 | 18 | uncertain | recovered/partial | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\国庆练习一-4.jpg p.4 \| 三、解答题 18 学生部分解答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-数学-国庆练习二 | 10 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\国庆练习二-2.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-数学-强基摸底考试 | 2 | ocr_or_alignment_failure | ocr_unreliable | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\强基摸底考试-1.jpg | existing OCR is unreliable; original answer image not re-OCR'd in this pass |
| 高一-数学-强基摸底考试 | 3 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\强基摸底考试-1.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-强基摸底考试 | 4 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\强基摸底考试-1.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-强基摸底考试 | 8 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\强基摸底考试-2.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-强基摸底考试 | 11 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\强基摸底考试-2.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-强基摸底考试 | 12 | choice_marking | choice_mark_incomplete | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\强基摸底考试-2.jpg | only partial markings; no unique final option |
| 高一-数学-强基摸底考试 | 13 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\强基摸底考试-3.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-强基摸底考试 | 14 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\强基摸底考试-3.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-强基摸底考试 | 15 | choice_marking | choice_mark_incomplete | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\强基摸底考试-3.jpg | only partial markings; no unique final option |
| 高一-数学-强基摸底考试 | 16 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\强基摸底考试-3.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-强基摸底考试 | 17 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\强基摸底考试-3.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-强基摸底考试 | 18 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\强基摸底考试-4.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-数学-期中复习热身卷 | 5 | uncertain | recovered/complete_final | incorrect/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习热身卷-1.jpg p.1 \| 一、选择题 5（学生写 D） | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-期中复习热身卷 | 10 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习热身卷-2.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-数学-期中复习热身卷 | 13 | uncertain | printed_answer_key_only_no_student | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习热身卷-2.jpg | only printed reference answer/solution; no student answer |
| 高一-数学-期中复习热身卷 | 14 | uncertain | printed_answer_key_only_no_student | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习热身卷-3.jpg | only printed reference answer/solution; no student answer |
| 高一-数学-期中复习热身卷 | 15 | uncertain | printed_answer_key_only_no_student | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习热身卷-3.jpg | only printed reference answer/solution; no student answer |
| 高一-数学-期中复习热身卷 | 16 | uncertain | printed_answer_key_only_no_student | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习热身卷-3.jpg | only printed reference answer/solution; no student answer |
| 高一-数学-期中复习热身卷 | 17 | uncertain | printed_answer_key_only_no_student | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习热身卷-4.jpg | only printed reference answer/solution; no student answer |
| 高一-数学-期中复习热身卷 | 18 | uncertain | printed_answer_key_only_no_student | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习热身卷-4.jpg | only printed reference answer/solution; no student answer |
| 高一-数学-期中复习第三章 | 7 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第三章-1.jpg p.1 \| 一、选择题 7（学生写 D） | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-期中复习第三章 | 11 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第三章-2.jpg p.2 \| 二、填空题 11 | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-期中复习第三章 | 12 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第三章-2.jpg p.2 \| 二、填空题 12 | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-期中复习第三章 | 14 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第三章-2.jpg p.2 \| 二、填空题 14 | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-期中复习第三章 | 15 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第三章-2.jpg p.2 \| 二、填空题 15 | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-期中复习第三章 | 16 | uncertain | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第三章-3.jpg p.3 \| 三、解答题 16 学生解答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-数学-期中复习第三章 | 17 | uncertain | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第三章-3.jpg p.3 \| 三、解答题 17 学生解答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-数学-期中复习第三章 | 18 | uncertain | student_process_present_no_complete_final | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第三章-4.jpg | student working/graph exists but no complete final answer; not fabricated |
| 高一-数学-期中复习第二章 | 8 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第二章-1.jpg p.1 \| 一、单选题 8（学生勾选 B） | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-期中复习第二章 | 9 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第二章-2.jpg p.2 \| 一、单选题 9（学生写 C） | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-期中复习第二章 | 10 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第二章-2.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-数学-期中复习第二章 | 13 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第二章-2.jpg p.2 \| 二、填空题 13 | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-期中复习第二章 | 14 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第二章-2.jpg p.2 \| 二、填空题 14 | Official printed key retained; student answer extracted from local image, not copied from key. |
| 高一-数学-期中复习第二章 | 15 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第二章-2.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-数学-期中复习第二章 | 16 | uncertain | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第二章-2.jpg p.2 \| 三、解答题 16 学生解答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-数学-期中复习第二章 | 17 | uncertain | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第二章-3.jpg p.3 \| 三、解答题 17 学生解答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-数学-期中复习第二章 | 18 | uncertain | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第二章-3.jpg p.3 \| 三、解答题 18 学生解答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-数学-期中复习第二章 | 19 | uncertain | recovered/partial | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习第二章-4.jpg p.4 \| 三、解答题 19 学生部分解答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-物理-1016弹力补充练习 | 1 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-01.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1016弹力补充练习 | 2 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-01.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1016弹力补充练习 | 3 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-01.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1016弹力补充练习 | 5 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-01.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1016弹力补充练习 | 6 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-01.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1016弹力补充练习 | 7 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-02.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1016弹力补充练习 | 8 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-02.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1016弹力补充练习 | 9 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-02.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1016弹力补充练习 | 10 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-02.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1016弹力补充练习 | 11 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-02.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1016弹力补充练习 | 12 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-03.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1016弹力补充练习 | 13 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-03.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1016弹力补充练习 | 14 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1016弹力补充练习-03.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-1124传送带专题 | 13 | uncertain | printed_answer_key_only_no_student | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1124传送带专题-03.jpg | only printed reference answer/solution; no student answer |
| 高一-物理-1130周末作业连接体与临界 | 6 | uncertain | recovered/complete_final | correct/graded | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1130周末作业连接体与临界-01.jpg p.1 \| 第1部分 q6 学生写 D（题号 6） | student answer recovered from original local image/history |
| 高一-物理-1130周末作业连接体与临界 | 13 | handwritten_working | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1130周末作业连接体与临界-03.jpg p.3 \| q13（1）（2）学生解答 | old official was the student's own solution; it was moved to student evidence, not retained as official. |
| 高一-物理-1130周末作业连接体与临界 | 14 | handwritten_working | recovered/partial | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1130周末作业连接体与临界-03.jpg p.3 \| q14（1）—（4）学生解答 | old official was the student's own solution; it was moved to student evidence, not retained as official. |
| 高一-物理-1130周末作业连接体与临界 | 18 | uncertain | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1130周末作业连接体与临界-04.jpg p.4 \| 第2部分 传送带 q4 学生写 B（manifest 映射到全局 q18；印 | student answer recovered from original local image/history |
| 高一-物理-1130周末作业连接体与临界 | 19 | uncertain | recovered/complete_final | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1130周末作业连接体与临界-05.jpg p.5 \| q19（1）（2）学生解答 | old official was the student's own solution; it was moved to student evidence, not retained as official. |
| 高一-物理-1130周末作业连接体与临界 | 30 | uncertain | recovered/partial | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1130周末作业连接体与临界-07.jpg p.7 \| q30 学生解答 | old official was the student's own solution; it was moved to student evidence, not retained as official. |
| 高一-物理-1130周末作业连接体与临界 | 32 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1130周末作业连接体与临界-07.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-1130周末作业连接体与临界 | 33 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1130周末作业连接体与临界-08.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-1130周末作业连接体与临界 | 34 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\1130周末作业连接体与临界-08.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-26高一期中物理 | 2 | separate_answer_sheet | cross_number_mapping_unresolved | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\26高一期中物理-01.jpg | separate answer sheet/red contamination; no reliable student answer extracted |
| 高一-物理-九月物理统练 | 9 | uncertain | choice_mark_incomplete | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\九月物理统练-2.jpg | only partial markings; no unique final option |
| 高一-物理-九月物理统练 | 10 | uncertain | choice_mark_incomplete | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\九月物理统练-3.jpg | only partial markings; no unique final option |
| 高一-物理-九月物理统练 | 13 | uncertain | student_process_present_no_complete_final | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\九月物理统练-4.jpg | student working/graph exists but no complete final answer; not fabricated |
| 高一-物理-九月物理统练 | 14 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\九月物理统练-5.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-九月物理统练 | 15 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\九月物理统练-5.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-九月物理统练 | 16 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\九月物理统练-6.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-匀变速补充例题 | 3 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\匀变速补充例题-1.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-匀变速补充例题 | 4 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\匀变速补充例题-1.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-匀变速补充例题 | 5 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\匀变速补充例题-2.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-匀变速补充例题 | 6 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\匀变速补充例题-2.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-匀变速补充例题 | 7 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\匀变速补充例题-2.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-十月物理统练 | 2 | choice_marking | attribution_unresolved_offset | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\十月物理统练-1.jpg | source question number offset; no unique mapping |
| 高一-物理-十月物理统练 | 5 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\十月物理统练-1.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-十月物理统练 | 10 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\十月物理统练-2.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-十月物理统练 | 12 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\十月物理统练-3.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-十月物理统练 | 14 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\十月物理统练-4.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-十月物理统练 | 16 | handwritten_working | recovered/partial | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\十月物理统练-5.jpg p.5 \| q16 第(3)问学生作答；其余小问未作答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-物理-十月物理统练 | 17 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\十月物理统练-6.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-十月物理统练 | 18 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\十月物理统练-6.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-十月物理统练 | 19 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\十月物理统练-6.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-十月物理统练 | 20 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\十月物理统练-6.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-十月物理统练 | 21 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\十月物理统练-6.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-国庆统练一 | 2 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\国庆统练一-1.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-实验-小车 | 8 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\实验-小车-8.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-实验-小车 | 9 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\实验-小车-8.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-实验-探究弹簧弹力与形变量的关系 | 5 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\实验-探究弹簧弹力与形变量的关系-2.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-实验-探究弹簧弹力与形变量的关系 | 6 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\实验-探究弹簧弹力与形变量的关系-2.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-实验-探究弹簧弹力与形变量的关系 | 7 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\实验-探究弹簧弹力与形变量的关系-2.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-物理-曲线运动基础补充练习 | 9 | choice_marking | attribution_unresolved_numbering | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\曲线运动基础补充练习-02.jpg | duplicate/offset printed numbering; mapping not unique; no recovery |
| 高一-物理-曲线运动基础补充练习 | 11 | choice_marking | attribution_unresolved_numbering | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\曲线运动基础补充练习-02.jpg | duplicate/offset printed numbering; mapping not unique; no recovery |
| 高一-物理-曲线运动基础补充练习 | 17 | choice_marking | attribution_unresolved_numbering | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\曲线运动基础补充练习-03.jpg | duplicate/offset printed numbering; mapping not unique; no recovery |
| 高一-物理-曲线运动基础补充练习 | 18 | choice_marking | attribution_unresolved_numbering | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\曲线运动基础补充练习-03.jpg | duplicate/offset printed numbering; mapping not unique; no recovery |
| 高一-物理-曲线运动基础补充练习 | 20 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\曲线运动基础补充练习-04.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-曲线运动基础补充练习 | 21 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\曲线运动基础补充练习-04.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-曲线运动基础补充练习 | 22 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\曲线运动基础补充练习-04.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-曲线运动基础补充练习 | 23 | blank_or_unanswered | confirmed_blank_or_unanswered | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\曲线运动基础补充练习-04.jpg | prior DSH image/crop evidence shows no student answer; not algorithm failure |
| 高一-物理-期中复习练习一 | 24 | uncertain | recovered/partial | /needs_review | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\期中复习练习一-8.jpg p.8 \| q24 学生部分解答 | Long/process or incomplete answer retained as needs_review; no automatic grading. |
| 高一-物理-牛顿定律周末练习 | 28 | choice_marking | no_unique_choice_mark | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\牛顿定律周末练习-06.jpg | question page has no unique final mark after mapping check |
| 高一-物理-牛顿定律周末练习 | 29 | choice_marking | no_unique_choice_mark | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\牛顿定律周末练习-06.jpg | question page has no unique final mark after mapping check |
| 高一-物理-牛顿定律周末练习 | 30 | choice_marking | no_unique_choice_mark | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\牛顿定律周末练习-06.jpg | question page has no unique final mark after mapping check |
| 高一-物理-牛顿定律周末练习 | 33 | choice_marking | no_unique_choice_mark | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\牛顿定律周末练习-07.jpg | question page has no unique final mark after mapping check |
| 高一-物理-牛顿定律周末练习 | 35 | choice_marking | no_unique_choice_mark | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\牛顿定律周末练习-07.jpg | question page has no unique final mark after mapping check |
| 高一-物理-牛顿定律周末练习 | 36 | choice_marking | no_unique_choice_mark | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\牛顿定律周末练习-08.jpg | question page has no unique final mark after mapping check |
| 高一-物理-牛顿定律周末练习 | 37 | uncertain | no_student_answer_in_source_image | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\物理\牛顿定律周末练习-08.jpg | original page contains printed question/answer key but no student answer at this question |
| 高一-生物-十月生物统练 | 31 | uncertain | printed_answer_key_only_no_student | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\生物\十月生物统练-5.jpg | only printed reference answer/solution; no student answer |
| 高一-生物-十月生物统练 | 32 | uncertain | printed_answer_key_only_no_student | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\生物\十月生物统练-6.jpg | only printed reference answer/solution; no student answer |
| 高一-生物-十月生物统练 | 33 | uncertain | printed_answer_key_only_no_student | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\生物\十月生物统练-6.jpg | only printed reference answer/solution; no student answer |
| 高一-生物-十月生物统练 | 34 | uncertain | printed_answer_key_only_no_student | /ungradable | D:\Project\AITutors\Preprocessing\original\Jojo统练\生物\十月生物统练-7.jpg | only printed reference answer/solution; no student answer |


---

## C. 分类型恢复统计

### C.1 157 条原始分类 → 恢复/剩余

| 原始分类 | 开始 | 本轮恢复 | 最终剩余 | 说明 |
|---|---:|---:|---:|---|
| uncertain | 75 | **32** | 43 | 恢复含 25期中 q17/q18、九月数学 11/12/14/16/17/18、国庆 5、期中复习第二章 8、第三章 7、期中复习热身 q5、1130 q19/q30、1130 q6/q18、化学 6 等 |
| handwritten_working | 5 | **5** | 0 | 25期中 q17/q18、1130 q13/q14、十月物理 q16；长答案/部分答案保留 needs_review |
| blank_or_unanswered | 42 | **6** | 36 | 6 条是九月数学统练答题纸第 5/6 页的独立答案，旧流程仅映射题目页；其余 36 条原页无学生答案 |
| choice_marking | 13 | 0 | 13 | 强基 2 标记不完整；曲线 4 题号重复/偏移；牛顿 6 无唯一标记；十月 q2 题号偏移 |
| separate_answer_sheet | 4 | 0 | 4 | q27 红笔污染拒绝；两科长答案未解析；26期中物理 q2 跨题号 |
| ocr_or_alignment_failure | 3 | 0 | 3 | 强基 q2、氧化还原 q11/q12 现有 OCR 不可靠 |
| image_unavailable | 15 | 0 | 15 | 25期中 q1–q15 答题纸未扫描 |
| **合计** | **157** | **43** | **114** | |

### C.2 新恢复 43 条的判分去向

| 去向 | 数量 |
|---|---:|
| correct | 17 |
| incorrect | 3 |
| needs_review | 23 |

- 43 条中 34 条为 complete_final，9 条为 partial；partial 全部保留 needs_review，不做自动判分。
- 3 条 incorrect：九月数学统练 q12、q14；期中复习热身卷 q5。均为独立 Judge/答案键一致，非提取错误。
- 恢复 43 条中：32 条来自 uncertain、6 条来自原 blank 的独立答题纸、5 条来自 handwritten；无一条通过视觉/OCR API 外发。

### C.3 最终 114 条 missing 的原因分布

| 最终原因 | 数量 |
|---|---:|
| confirmed_blank_or_unanswered | 36 |
| no_student_answer_in_source_image | 27 |
| image_unavailable | 15 |
| printed_answer_key_only_no_student | 11 |
| no_unique_choice_mark | 6 |
| choice_mark_incomplete | 4 |
| attribution_unresolved_numbering | 4 |
| attribution_unresolved_offset | 1 |
| separate_answer_sheet_long_not_parsed | 2 |
| red_contamination_rejected | 1 |
| cross_number_mapping_unresolved | 1 |
| ocr_unreliable | 3 |
| student_process_present_no_complete_final | 3 |
| **合计** | **114** |

---

## D. 既有 677 条答案质量审计

### D.1 抽样与覆盖

- 基线 677 条已有答案（任务 03 开始前）。
- 高风险去重 **137** 条：P0 49 + P1 推广 23 + P2 恢复 42 + 既有官方撤回 5 + vision 10 + ocr_table 8。高风险逐项按来源证据、历史、原图/答题纸、官方向量来源核验。
- 低风险可抽样 480 条（已判分）；随机种子 20261216，抽样 **30** 条；做字段、映射、答案格式与一致性检查；0 个结构字段错误、0 个归属错误；
- **发现 1 条低风险样本提取/完整性错误**：期中复习热身卷 q12 (`[0,)` → 原图学生只写 `(0,`)，已转 needs_review。
- 未对 677 条全量重新 OCR/重新逐页读图；低风险未抽样 510 条未逐条重开，属于明确限制（见 G）。
- 详细样本清单、规则、发现见 `EXISTING_677_AUDIT.md`。

### D.2 发现与纠正（7 条既有问题）

| 问题 | 数量 | 处理 |
|---|---:|---|
| 既有学生解答被当官方答案（期中复习练习一 q19–q23） | 5 | 撤回官方答案；q19/q23 原已 needs；q20/q21 原 correct、q22 原 incorrect 均转 needs_review；旧结果/旧 Judge/旧 error 全部保留 |
| 九月数学统练 q15 答案提取截断（① → ①②④） | 1 | 从原答题纸纠正 user_answer；旧错题 review；按旧 Judge 的 LLM 解答与答案键判 correct |
| 期中复习热身卷 q12 格式/完整性（`[0,)` → `(0,（右端点未写）`） | 1 | 转 needs_review；旧错题 review；不猜右端点 |

另有 1 条**新恢复**记录的来源键冲突（国庆练习一 q12）不计入 677 条：印刷官方键与学生数学上正确解冲突，官方键保持，记录 needs_review；详见 G。

### D.3 高风险官方来源审计的额外发现

- 14 条官方答案实际来自学生解答/学生答题纸，已撤回：25期中 q17/q18、1130 q13/q14/q19/q30、九月数学 q17/q18、期中复习练习一 q19–q24。
- 既有 677 条中 5 条为上述期中复习练习一 q19–q23；其余 9 条属于本轮 157 条 missing。
- 没有发现新的“标准答案/教师红笔/草稿被当学生答案”案例；新恢复 43 条全部有学生原图/答题纸或已确认学生解答的旧 OCR 来源。
- q12 国庆的来源键冲突是新恢复记录，不是 677 条既有答案；保留冲突，不修改官方 key。

---

## E. 数据一致性

### E.1 任务 03 前 → 最终

| 指标 | 任务 03 前 | 最终 |
|---|---:|---:|
| attempts / papers | 834 / 49 | 834 / 49 |
| 有答案 | 677 | **720** |
| missing | 157 | **114** |
| missing 率 | 18.82% | **13.67%** |
| correct / incorrect / null | 508 / 80 / 246 | **524 / 80 / 230** |
| graded / needs_review / ungradable | 588 / 89 / 157 | **604 / 116 / 114** |
| error_records | 82（active 80 / review 2） | **86（active 80 / review 6）** |
| notebook_entries | 834（508/80/246） | **834（524/80/230）** |
| practice_review_state | 82 行（active 80 / 2 off） | **86 行（active 80 / 6 off）** |
| official_answer_status | provided 608 / leading 49 / source 104 / inline 72 / unverified_source 1 | **provided 594 / leading 49 / source 104 / inline 72 / unverified_source 15** |
| answer_source | transcription 380 / ocr_region 279 / vision 10 / ocr_table 8 / missing 157 | **transcription 379 / ocr_region 323 / vision 10 / ocr_table 8 / missing 114** |

- 新增 4 条 error：九月数学 q12、q14，国庆 q12，期中复习热身卷 q5；其中国庆 q12 因来源键冲突为 review，其余 3 条 active。
- 旧错题：`期中复习练习一 q22`、`九月数学 q15`、`期中复习热身卷 q12` 的旧 error 保留为 review；旧的 `牛顿 q7`、`实验-弹簧 q2` review 记录也保留。error 总数 86，active 80，review 6。
- `pending = 0`；`needs_review` / `ungradable` 的 result 均为 null；`graded` 的 result 均为 correct/incorrect（核验脚本无 inconsistency）。
- 原 576 条答案：**574 条文本相同；2 条经审计纠正并保留旧值**：`期中复习热身卷 q12`、`期中复习练习一 q22`。原 48 条 needs_review 仍 48/48 needs_review 且 result null。
- 旧 987 条 attempt、旧 101 条 error、旧 attempt ID 全部保留；old 987 未改动。
- 原 576 条 identity / 834 attempts / 49 papers 全部保留。

### E.2 备份（本轮独立，未覆盖上一轮）

| 备份 | SHA256 |
|---|---|
| `mastery-pre-task03-20261216-080047.db` | `9583bbb8b872fbef1459c5c2561ef877c149094aa49b8ef6db691ab34c1d543a` |
| `chat_history-pre-task03-20261216-080047.db` | `06ae7d0e9c5e5021282ba6e2ff65fd5461b702425125b7764cb04769d27ec7c9` |
| `mastery-pre-p3-apply-20261216-080857.db` | `9583bbb8b872fbef1459c5c2561ef877c149094aa49b8ef6db691ab34c1d543a` |
| `chat_history-pre-p3-apply-20261216-080857.db` | `06ae7d0e9c5e5021282ba6e2ff65fd5461b702425125b7764cb04769d27ec7c9` |
| `mastery-final-task03-20261216-082535.db` | `a381f2f69d36153125e6c6e64d7154ec6d5d836d6a3d8556b6ec83cdaf366562` |
| `chat_history-final-task03-20261216-082535.db` | `18670d1c80eff8670a1bc48b45dec8988187a801b9c6106e1f17879097b3194b` |

- 备份目录：`Question Core/runs/jojo_answer_evidence_recovery_and_recognition_improvement_03/backups/`。
- 任务 03 前源库 SHA：mastery `58d46ec86c66945c4bd7762206a2c8193a73c9551a6e34112624976981202173`；chat_history `85116b01c8da37ece3d946941444b1fbf8102b43ed27781b757f3ae235a039e5`。

### E.3 QCore / 原始资料 / 第三方边界

- **未执行 QCore 写入**；未修改 Questions/Instances/Revisions，未改 QCore 正式数据。
- 原始 JPG/PDF 只读；未覆盖原始文件；未重建 Preprocessing；未改 LML；未新建表/列/服务/视觉平台。
- 本轮视觉 API 0 次、OCR API 0 次；未向第三方发送任何图像、姓名或学号。
- 仅现有文本 Judge 11 次调用：prompt 8,588 + completion 12,664 = 21,252 tokens；累计 55.5 s；模型 deepseek-flash；无货币单价。
- 新恢复答案来自本地 DSH 原图读取、旧 OCR/旧官方历史中已确认的学生解答；无整页外发。

### E.4 下游 notebook/practice 同步异常

- 既有 `sync_notebook_entries` 在 mastery 结果从 correct/incorrect 改为 needs_review/None 后，留下 5 条 notebook 行仍为旧 result（国庆 q12、期中复习热身卷 q12、期中复习练习一 q20/q21/q22；其中 q15 的 practice 行也需关闭）。原因是现有同步在 `to_question_bank_items` 的 `records` / 状态读取上未覆盖这些记录（运行时表现，未改生产代码）。
- 已在 mastery 不再变更后，通过现有下游 SQL 直接修复 notebook 结果与 6 条 practice `is_mistake=0`；旧/新值审计见 `notebook_projection_repair.json`。
- 修复后 notebook 与 mastery 完全一致：524/80/230；practice 86 行 active 80 / off 6；`active_non_incorrect=0`、`incorrect_not_active=0`。
- **未修复生产同步代码**；这是本轮明确限制，建议后续单独修复。

---

## F. 工程与测试

### F.1 修改文件

- **生产代码：未修改**（DeepTutor/Question Core/Preprocessing/LML 无代码变更）。
- 数据：仅 Jojo LearningStore（`mastery.sqlite3`）与下游 `chat_history.db` 的既有记录；所有 mastery 变更经 `StudentPaperStore` 完成；notebook/practice 在下游修复。
- 运行脚本与审计产物：`Question Core/runs/jojo_answer_evidence_recovery_and_recognition_improvement_03/`（inventory、审计、应用脚本、备份、验证、日志）。
- 报告：`docs/reports/jojo_answer_evidence_recovery_and_recognition_improvement_03/`。
- 未新增数据库表/列/独立视觉系统/第二 Judge/平行 LearningStore；未引入新 Provider。

### F.2 测试与回归

- `190 passed in 22.42s`；日志：`pytest_task03.log`。
- 覆盖：student paper pipeline、answer sheet parser、visual evidence、red marks、Manifest Bridge、LearningStore、practice/notebook API、sqlite runtime/health/backup rotation。
- 无环境性测试失败。
- 本轮 Judge 11 次调用均完成，没有模型调用失败；不新增视觉/OCR 调用。
- 现有 notebook 同步缺陷（见 E.4）是本轮发现的工程限制，未修改代码。

### F.3 Git

- Root: `main`, HEAD `abe9fbc2fe852f8297da693511ee8bff938a9989`
- DeepTutor: `aitutor/deeptutor-integration`, HEAD `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654`
- Preprocessing: `main`, HEAD `5c3f4d388b01b38b9a06eafef7ae4cde1dd925f0`
- 未 commit/push；未 reset/clean/stash；HEAD 未变；原有 dirty working tree 保留。

### F.4 未解决问题

- 114 条 missing（原因见 C.3/G）。
- 677 条中低风险 510 条未逐条重开；仅高风险 137 + 低风险样本 30 审核。
- notebook sync 的生产代码缺陷未修；仅下游数据修复。
- q12 国庆的官方答案键冲突未修改源键（按 PDF 忠实原则保留）。
- MIMO 独立复核尚未给出。

---

## G. 明确限制

### G.1 114 条未恢复逐项原因

**36 条 confirmed_blank_or_unanswered**：42 条原 blank 中 6 条已从九月数学统练独立答题纸恢复；其余 36 条原页/答题纸无学生作答（含 1016 弹力 13 条、强基等）。不是 OCR 失败，不伪造。

**27 条 no_student_answer_in_source_image**：原页在该题只有印刷题干/答案键或空白；包括数学 1024/1127/国庆二/期中复习第二章/热身等，物理 1130 32–34、九月 14–16、匀变速 3–7、十月 5/10/12、国庆统练一 q2、实验小车 q8/q9、实验弹簧 q5–7、牛顿 q37。

**15 条 image_unavailable**：25期中 q1–q15 答题纸未扫描；无图像证据。

**11 条 printed_answer_key_only_no_student**：期中复习热身卷 q13–q18、1124 q13、十月生物 q31–q34；只有印刷参考答案，没有学生答案；未把答案键当学生作答。

**13 条 choice_marking**：强基 q12/q15 标记不完整（4）；曲线 q9/q11/q17/q18 题号重复/偏移（4）；牛顿 q28/q29/q30/q33/q35/q36 无唯一标记（6）；十月 q2 题号偏移（1）。不按 OCR 文本猜选项。

**4 条 separate_answer_sheet**：26期中化学 q27 红笔污染拒绝；十月化学 q18、十一月数学 q18 长答案/独立答案纸未完成解析；26期中物理 q2 跨印刷 2/3 题号，映射不唯一。

**3 条 ocr_or_alignment_failure**：强基 q2、氧化还原 q11/q12 现有 OCR 不可靠；本轮未重新 OCR/视觉调用。

**3 条 student_process_present_no_complete_final**：1211 q18、期中复习第三章 q18、九月物理 q13；有过程/图但无完整最终答案；未补造。

> 说明：q12 国庆（恢复来源键冲突）与 q12 热身（既有格式/完整性）均已转 needs_review，不属于上面的 114 条 missing；二者分别在第 B 表和 D 节说明。

### G.2 质量审计限制

- 677 条不是全量重新 OCR/逐页读图；高风险 137 + 低风险样本 30 审核，剩余 510 低风险未逐条重开；报告不将其表述为 677 条全部通过。
- 发现 7 条既有问题：5 条官方来源、1 条提取截断（q15）、1 条格式/完整性（q12 热身）；新恢复来源键冲突 1 条（q12 国庆）。未发现新的错误恢复/归属，但不能据此保证未抽到的 510 条绝对无残留风险。
- q15 的 correction 采用原 Judge 的 LLM 解答（其已给出正确结论 ①②④）加答题纸原图纠正，不是重新调用模型；保留旧错误。
- q12 国庆的来源键 `(-2,+∞]∪[1,+∞)` 与数学正确解冲突；按“PDF 为事实源”保留官方键，不擅自改键，改记 needs_review。
- notebook sync 缺陷未修复，仅下游数据修复；未来批处理需修复或重跑 projection。
- 原 576 条中有 2 条学生答案文本经审计纠正（q12 热身、q22 期中复习一），旧值保留在 `student_answer_history`；其余 574 条文本未变。
- MIMO 独立复核尚未完成；不能声明当前任务的 MIMO PASS。

### G.3 关于缺失率

- 最终 114/834 = 13.67%，未达到 ≤10%。本轮 43 条恢复后，剩余 114 中至少 36 条已确认空白、15 条缺图、27 条原页无学生作答、11 条只有答案键、13 条选择映射/标记不确定、4 条独立答案纸、3 条 OCR 不可靠、3 条只有过程、2 条其他；这些不是靠增加 Judge 调用或猜测能可靠恢复的。
- False Recovery：本轮未发现“无证据恢复/错误归属/把标准答案或污染内容当学生答案”的案例；新恢复 43 条全部有原图/答题纸或已确认的学生解答来源。该结论覆盖已审计的 43 条新恢复、137 条高风险和 30 条低风险样本；不宣称 677 条全量绝对无残留。

---

## MIMO 独立复核

**MIMO REVIEW: PENDING**。本轮尚未收到独立 MIMO 结论，不声明当前任务 MIMO PASS/ACCEPTED；上一任务为 `ACCEPTED WITH DOCUMENTED LIMITATIONS`，仅属上一任务。

复核材料：`docs/reports/jojo_answer_evidence_recovery_and_recognition_improvement_03/MIMO_REVIEW_PACKET.md`、本报告、`TASK03_157_AUDIT.md`、`EXISTING_677_AUDIT.md`、`final_stats_task03.json`、`task03_verification.json`、运行目录及备份。

复核重点：

1. 157 条是否逐条审计，43/114 是否与数据库一致；
2. 43 条新恢复是否有原图/原答题纸/历史证据支持，是否存在标准答案/污染/草稿误录；
3. 14 条官方撤回的 5 条既有 / 9 条 missing 是否成立；
4. 5 条既有官方污染、q15 提取截断、q12 热身 malformed、q12 国庆来源键冲突的处理是否恰当；
5. 677 条审计的 137 高风险 + 30 低风险抽样是否足以支持结论；
6. 114 条未恢复原因是否具体，是否存在明显可恢复而被遗漏；
7. 原 576/48、旧 987/101、原 834/49、QCore 未变、原始文件未改；
8. 本轮视觉/OCR API 0 次，未外发整页/身份；
9. MIMO 结论待定。

---

## 附录

### 既有 677 条审计（含高风险发现、低风险样本清单）

# Task 03 既有 677 条答案质量审计

## 范围与规则

- 基线答案：677 条（任务 03 开始前已有答案；不含本轮新恢复 43 条）。
- 高风险去重：137 条 = P0 49 + P1 推广 23 + P2 恢复 42 + 既有官方撤回 5 + vision 10 + ocr_table 8。
- 低风险可抽样（已判分）：480 条；随机种子 20261216，抽样 30 条。
- 高风险逐项按来源证据/历史核验；低风险抽样做字段、映射、答案格式与一致性检查；未对 677 条全量重新 OCR/重新读图。

## 高风险发现

- 5 existing records (期中复习练习一 q19-q23) had student solutions used as official answers; official withdrawn; old verdicts/errors preserved; q20/q21/q22 correct/incorrect results moved to needs_review; q19/q23 already needs_review; q24 missing student answer recovered and official withdrawn.
- 1 existing extraction error: 九月数学统练 q15 was OCR-truncated to ① although answer sheet has ①②④; corrected and re-evaluated; old error retained as review.
- 1 low-risk sample extraction error: 期中复习热身卷 q12 was malformed/truncated '[0,)'; corrected to partial '(0,（右端点未写）' and needs_review; old error retained as review.
- 1 new-recovery source-key conflict: 国庆练习一 q12 printed key (-2,+inf] U [1,+inf) conflicts with student's mathematically correct (-inf,-2] U [1,+inf); official key preserved, record moved to needs_review.
- 0 attribution errors found in the 137 high-risk + 30 low-risk sample strata; full 677 were not individually re-OCR'd/re-opened (documented limitation).

## 低风险抽样发现

- 高一-数学-期中复习热身卷:q12：existing user_answer was '[0,)' while original page shows student wrote '(0,' and left the right endpoint blank；corrected user_answer to '(0,（右端点未写）'; moved graded/incorrect to needs_review; old verdict/error preserved; old error moved to review（原图 D:\Project\AITutors\Preprocessing\original\Jojo统练\数学\期中复习热身卷-2.jpg p.2）

## 低风险抽样清单（30 条）

- 高一-化学-十一作业三:q5
- 高一-数学-十一月数学统练:q1
- 高一-数学-0905周末练习:q15
- 高一-物理-期中复习练习二:q2
- 高一-数学-期中复习第三章:q9
- 高一-数学-期中复习热身卷:q12
- 高一-物理-国庆统练一:q12
- 高一-物理-牛顿定律周末练习:q27
- 高一-生物-十月生物统练:q24
- 高一-物理-期中复习练习一:q5
- 高一-数学-国庆练习二:q13
- 高一-生物-26高一期中生物:q2
- 高一-数学-国庆练习一:q10
- 高一-化学-离子反应作业一:q2
- 高一-物理-十月物理统练:q7
- 高一-数学-0924周末练习:q7
- 高一-化学-十一作业一:q4
- 高一-物理-十月物理统练:q11
- 高一-生物-十月生物统练:q13
- 高一-物理-国庆统练二:q16
- 高一-化学-十一作业一:q1
- 高一-数学-十月数学统练:q3
- 高一-数学-国庆练习二:q16
- 高一-生物-26高一期中生物:q21
- 高一-数学-1024周末练习:q4
- 高一-物理-牛顿定律周末练习:q16
- 高一-物理-1130周末作业连接体与临界:q2
- 高一-数学-1127周末练习:q8
- 高一-生物-十月生物统练:q20
- 高一-数学-1024周末练习:q8

