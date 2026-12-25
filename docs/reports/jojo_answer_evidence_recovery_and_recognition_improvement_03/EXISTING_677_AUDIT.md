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
