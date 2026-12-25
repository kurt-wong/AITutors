# AITUTORS-JOJO-LEARNING-EVIDENCE-AND-GRADING-INTEGRITY-REMEDIATION-02

日期：2026-12-16
执行：DSH（Root Agent）；独立复核：MIMO（本轮尚未给出）；最终裁决：Owner
前置任务：`AITUTORS-JOJO-ON-DEMAND-VISUAL-ANSWER-EVIDENCE-ENHANCEMENT-01`

## 状态

| 标记 | 状态 |
|---|---|
| P0 官方答案污染修正 | 完成（49 条逐条分类；41 条撤回并重判；8 条印刷官方键验证） |
| P1 needs_review 复核 | 完成（41 答题纸 + 1 视觉；23 条可靠判分；19 条保持复核；q27 仍拒绝） |
| P2 定向恢复 | 完成本轮可恢复部分（199→157；恢复 42 条） |
| ≤10% missing | **未达成**：157/834 = 18.82% |
| 数据完整性核验 | 完成（既有 49/834/987/101/576/48 保留；历史留痕） |
| 回归测试 | 190 passed |
| MIMO 独立复核 | **PENDING**（本轮未收到 MIMO 结论；上一任务为 ACCEPTED WITH DOCUMENTED LIMITATIONS） |
| 第三方视觉/OCR 新调用 | **0 次**（本轮无新的视觉或 OCR API 调用；未外发整页） |

> 结论先行：P0 将上一轮遗留的 49 条活跃官方答案污染逐条处理：8 条有印刷参考答案支持、保留为 verified_official；40 条确认为学生手写/学生填表并撤回；1 条来源/题号映射不确定并撤回；41 条撤回后重判。P1 对 42 条（41 答题纸 + 1 视觉）新增 needs_review 逐条复核，23 条进入现有 Judge（17 correct / 6 incorrect），19 条继续 needs_review。P2 恢复 42 条（199→157），最终 508 correct / 80 incorrect / 89 needs_review / 157 ungradable。所有既有 834 attempts、49 papers、987 旧 attempt、101 旧错题、原 576 作答、原 48 needs_review 均保留；未改 QCore/LML/Preprocessing，未改建库结构/服务，未 commit/push。

---

## A. 总体结果

| 指标 | 任务开始 | 任务结束 |
|---|---:|---:|
| papers | 49 | 49 |
| attempts | 834 | 834 |
| 学生作答非空 | 635 | **677** |
| missing | 199 | **157** |
| 作答覆盖率 | 76.14% | **81.18%** |
| graded | 545 | **588** |
| needs_review | 90 | **89** |
| ungradable | 199 | **157** |
| correct | 479 | **508** |
| incorrect | 66 | **80** |
| null | 289 | **246** |
| error_records（高一-*） | 66 | **82**（active 80 / review 2） |
| notebook_entries | 834 | **834**（508 correct / 80 incorrect / 246 ungraded） |
| 旧 attempt / 旧错题 | 987 / 101 | 987 / 101 |

### 最终答案来源

| 来源 | 数量 |
|---|---:|
| transcription | 380 |
| ocr_region | 279 |
| vision | 10 |
| ocr_table | 8 |
| missing | 157 |
| 合计 | 834 |

### 最终官方答案状态

| 状态 | 数量 |
|---|---:|
| provided | 608 |
| unverified_stem_leading | 49 |
| source_not_provided | 104 |
| unverified_stem_inline | 72 |
| unverified_source | 1 |

`unverified_stem_inline` 72 条全部带 `official_answer_history`；`unverified_stem_leading` 49 条保持上一轮状态；`unverified_source` 1 条为实验-弹簧 q2 的来源/映射不确定记录。

---

## B. 官方答案污染修正（P0）

### B.1 49 条逐条分类结果

重新读取当前 mastery.sqlite3、chat_history.db、上一轮只读审计、Manifest、原始 JPG 与 OCR Markdown，确认当前仍为 **49** 条（42 correct / 3 incorrect / 4 needs_review）。逐条本地读图/OCR 核查后：

| 分类 | 数量 | 处理 |
|---|---:|---|
| `verified_official` | 8 | 印刷参考答案支持；保留官方答案；不改变当前 verdict |
| `student_answer_as_key` | 40 | 学生手写/学生填表被当官方答案；撤回官方答案；重判或进入复核 |
| `uncertain_source` | 1 | 官方答案来源/题号映射无法确认；撤回自动判分资格；进入复核 |
| `teacher_mark_as_key` | 0 | 未发现把教师红笔值当官方答案的 49 条记录 |
| `mixed_or_contaminated` | 0 | 上两类之外未发现独立混合类型 |
| **合计** | **49** | |

### B.2 8 条保留的印刷官方键

| 记录 | 印刷官方来源 | 当前官方值 |
|---|---|---|
| 1211周末练习 q1–q5 | 第 4 页印刷 `参考答案：1—5：BDBDC 6—10：CDCCC` | B / D / B / D / C |
| 国庆练习一 q11 / q15 | 第 4 页印刷答案：`11.-2`、`15.668` | -2 / 668 |
| 1124传送带专题 q14 | 第 4 页印刷 `【答案】(1)6N (2)3.75s, 11.25m` | 6N；3.75s, 11.25m |

这 8 条旧的“题干内来源”记录仍保留在 `official_answer_history`；当前 `official_answer` 使用印刷键来源，`official_answer_provenance` 标明 `verified_official`。1211 q1–q5、国庆 q11、1124 q14 的 correct 不变；国庆 q15 仍为 needs_review（其 user_answer 2022 是题干条件 OCR，不是真实作答）。

### B.3 41 条撤回（40 学生 + 1 不确定）

撤回记录：

- 25期中数学 q19、q20、q25（学生手写 A / B / ④；无印刷键）
- 十一月数学统练 q12、q13、q14（学生手写 9 / 24 / (-∞,-4)）
- 十月数学统练 q11、q14（学生手写/演算）
- 强基摸底 q1、q5、q7、q10（学生手写 8 / -12 / {-1,0,3} / X=-1）
- 1124传送带 q1–q9（学生题号前手写选项；第 3 页是学生填表；q14 见 B.2 印刷键）
- 实验-小车 q6、q7（学生手写 ACD / D）
- 实验-两个力 q1（学生长答案）
- 实验-弹簧 q1、q3（学生手写 G / 18.10）；q2 为 uncertain_source
- 曲线运动 q4、q5、q6、q13（学生手写 D / ACD / A / AC）
- 期中复习练习一 q17、q18（学生手写）
- 牛顿定律 q7–q11（第 8 页学生填表；q7 当前错误）
- 运动基本概念 q14（学生手写）
- 十月化学统练 q15（学生圈选/手写方程）
- 物质分类 q6（学生手写 20 个方程式）

每条均保存：原 official_answer、原 official_answer_status、原 verdict、原 judge reason、原 error_record（若有）、source_ranges/evidence_lines、manifest 路径、撤回时间、原因；使用现有 `official_answer_history` 与 `grading_history`，不新建第二套审计系统。没有把旧 official 值复制回 official_answer；没有新增 attempt。

### B.4 重判结果与受影响错题

41 条撤回中，36 条进入现有 Judge 重判，5 条因长答案/过程/来源不确定保持 needs_review。原 verdict 全部保留在 `grading_history`；新 Judge 写入独立的新证据：

| 49 条整体 | 旧结果 | 新结果 |
|---|---:|---:|
| correct | 42 | **27** |
| incorrect | 3 | **3** |
| needs_review/null | 4 | **19** |

- 新增错题 2 条（P0）：
  - `25高一期中数学:q25`：学生 ④，LLM 独立解为 ③④，判 incomplete；由原 correct 改为 incorrect。
  - `十一月数学统练:q14`：学生 (-∞,-4)，LLM 独立解为 (4,+∞)；由原 correct 改为 incorrect。
- 原 incorrect 中：
  - `十月化学统练:q15` 重判仍为 incorrect（学生多空未答、第 (8) 问写化学方程式而非离子方程式）。
  - `牛顿定律周末练习:q7` 重判为 needs_review（Judge confidence 0.78，低于 0.8；原错题记录保留，状态改为 review）。
  - `实验-弹簧:q2` 进入 needs_review（官方来源/映射不确定；原错题记录保留，状态改为 review）。
- 15 条原 correct 进入了 needs_review（图像依赖、LLM 无法可靠独立求解或题干/图不完整）；没有为了维持 correct 数量而降低门限。旧 verdict 和 judge reason 完整保留。
- P0 结束后 error 状态：旧 66 条全部保留；2 条旧 incorrect 转 review；新增 2 条 active。P0 结束时 active 66 条、review 2 条、总 68 条。

### B.5 P0 49 条逐条表

# P0 49 条官方答案污染处理逐条结果

| paper | q | 原分类 | 原结果 | 新结果 | 新状态 | 官方答案处置 | Judge | 错题状态 |
|---|---:|---|---|---|---|---|---|---|
| 高一-化学-十月化学统练 | 15 | student_answer_as_key | incorrect | incorrect | graded | unverified_stem_inline | llm_solution 0.95 | active |
| 高一-化学-物质分类 | 6 | student_answer_as_key |  |  | needs_review | unverified_stem_inline | integrity_remediation_02  |  |
| 高一-数学-1211周末练习 | 1 | verified_official | correct | correct | graded | provided | answer_key 0.98 |  |
| 高一-数学-1211周末练习 | 2 | verified_official | correct | correct | graded | provided | answer_key 0.98 |  |
| 高一-数学-1211周末练习 | 3 | verified_official | correct | correct | graded | provided | answer_key 0.98 |  |
| 高一-数学-1211周末练习 | 4 | verified_official | correct | correct | graded | provided | answer_key 0.98 |  |
| 高一-数学-1211周末练习 | 5 | verified_official | correct | correct | graded | provided | answer_key 0.98 |  |
| 高一-数学-25高一期中数学 | 19 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.97 |  |
| 高一-数学-25高一期中数学 | 20 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.99 |  |
| 高一-数学-25高一期中数学 | 25 | student_answer_as_key | correct | incorrect | graded | unverified_stem_inline | llm_solution 0.9 | active |
| 高一-数学-十一月数学统练 | 12 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.98 |  |
| 高一-数学-十一月数学统练 | 13 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.95 |  |
| 高一-数学-十一月数学统练 | 14 | student_answer_as_key | correct | incorrect | graded | unverified_stem_inline | llm_solution 0.97 | active |
| 高一-数学-十月数学统练 | 11 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.98 |  |
| 高一-数学-十月数学统练 | 14 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | llm_solution 0.9 |  |
| 高一-数学-国庆练习一 | 11 | verified_official | correct | correct | graded | provided | answer_key 0.95 |  |
| 高一-数学-国庆练习一 | 15 | verified_official |  |  | needs_review | provided | answer_key 0.6 |  |
| 高一-数学-强基摸底考试 | 1 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.99 |  |
| 高一-数学-强基摸底考试 | 5 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.99 |  |
| 高一-数学-强基摸底考试 | 7 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.88 |  |
| 高一-数学-强基摸底考试 | 10 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.98 |  |
| 高一-物理-1124传送带专题 | 1 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.95 |  |
| 高一-物理-1124传送带专题 | 2 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | llm_solution 0.9 |  |
| 高一-物理-1124传送带专题 | 3 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | llm_solution 0.9 |  |
| 高一-物理-1124传送带专题 | 4 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | llm_solution 0.8 |  |
| 高一-物理-1124传送带专题 | 5 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.95 |  |
| 高一-物理-1124传送带专题 | 6 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.9 |  |
| 高一-物理-1124传送带专题 | 7 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | llm_solution 0.78 |  |
| 高一-物理-1124传送带专题 | 8 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | llm_solution 0.75 |  |
| 高一-物理-1124传送带专题 | 9 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | llm_solution 0.8 |  |
| 高一-物理-1124传送带专题 | 14 | verified_official | correct | correct | graded | provided | answer_key 1.0 |  |
| 高一-物理-实验-小车 | 6 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.95 |  |
| 高一-物理-实验-小车 | 7 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.9 |  |
| 高一-物理-实验-探究两个互成角度力的合成规律 | 1 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | integrity_remediation_02  |  |
| 高一-物理-实验-探究弹簧弹力与形变量的关系 | 1 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.9 |  |
| 高一-物理-实验-探究弹簧弹力与形变量的关系 | 2 | uncertain_source | incorrect |  | needs_review | unverified_source | integrity_remediation_02  | review |
| 高一-物理-实验-探究弹簧弹力与形变量的关系 | 3 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | llm_solution 0.55 |  |
| 高一-物理-曲线运动基础补充练习 | 4 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | llm_solution 0.7 |  |
| 高一-物理-曲线运动基础补充练习 | 5 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.8 |  |
| 高一-物理-曲线运动基础补充练习 | 6 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.9 |  |
| 高一-物理-曲线运动基础补充练习 | 13 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | llm_solution 0.9 |  |
| 高一-物理-期中复习练习一 | 17 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | llm_solution 0.55 |  |
| 高一-物理-期中复习练习一 | 18 | student_answer_as_key |  |  | needs_review | unverified_stem_inline | integrity_remediation_02  |  |
| 高一-物理-牛顿定律周末练习 | 7 | student_answer_as_key | incorrect |  | needs_review | unverified_stem_inline | llm_solution 0.78 | review |
| 高一-物理-牛顿定律周末练习 | 8 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.97 |  |
| 高一-物理-牛顿定律周末练习 | 9 | student_answer_as_key | correct |  | needs_review | unverified_stem_inline | llm_solution 0.5 |  |
| 高一-物理-牛顿定律周末练习 | 10 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.97 |  |
| 高一-物理-牛顿定律周末练习 | 11 | student_answer_as_key | correct | correct | graded | unverified_stem_inline | llm_solution 0.96 |  |
| 高一-物理-运动基本概念补充练习 | 14 | student_answer_as_key |  |  | needs_review | unverified_stem_inline | integrity_remediation_02  |  |


---

## C. 待复核作答处理（P1）

### C.1 范围

P1 读取并复核 42 条新增 needs_review：41 条独立答题纸 OCR + 1 条视觉识别（离子方程式 q3）。另有上一轮已拒绝的 26期中化学 q27（ungradable，红笔污染，已保留 rejected 证据）不计入 41 条。

### C.2 最终分类

| 处理 | 数量 | 明细 |
|---|---:|---|
| 可靠判分（promote_to_judge） | **23** | 17 correct / 6 incorrect |
| 保持 needs_review | **19** | 18 答题纸 + 1 视觉 |

18 条答题纸继续复核：

- 长答案/过程/OCR 不完整 15 条：26期中数学 q16、q17、q18、q25；26期中物理 q17、q19、q20；26期中生物 q31、q32、q33、q35；十一月数学 q16、q17；十月数学 q16、q18。
- 其他不确定 3 条：26期中数学 q12（官方答案 `2,1 (答案不唯一)` 与学生 `a=-1,b=-2` 的教师核对存在冲突）、q15（学生标记疑似 ①②，OCR 仅见 ②，官方 ②④）、q23（官方只记录第 (2) 问，第 (1) 问缺失）。
- 视觉 q3：学生离子方程式缺 Cu(OH)₂ 的沉淀符号，证据不完整，保持 needs_review。

### C.3 可靠判分中的新错题（6 条）

| 记录 | 学生答案 | 官方答案/依据 | 说明 |
|---|---|---|---|
| 26期中数学 q14 | `1,(0,1)` | `1,(0,1/4)` | 第 (2) 问错；answer_key |
| 26期中数学 q21 | C | D | 学生 C，红笔/官方 D；answer_key |
| 26期中数学 q22 | `(-3,0]` | `{0}∪(1,2)` | OCR 版式错误，DSH 从原答题纸图像人工纠正学生答案后判分 |
| 26期中数学 q24 | `①` | `②③` | 序号不一致；answer_key |
| 十月数学统练 q15 | `②①④` | ①②③④ | 缺结论③；answer_key（Manifest 原值 4,3,2,1 由 Judge 读取为四结论；教师红笔扣 -3 亦支持） |
| 26期中生物 q29 | B | C | 学生 B，教师红笔/官方 C；answer_key |

- 26期中数学 q7、q9、q19、q20、q11、q13 共 6 条、26期中物理 6 条、26期中生物 q30 1 条、十一月 q7/q11/q15 3 条、十月 q6 1 条，合计 17 条判为 correct。
- 2 条 OCR 答案在复核中被修正（26期中数学 q22 的 `x∈(-3,0]`、q23 的 `(-∞,1]; a∈[2,+∞)`）；旧 user_answer 保存在 `p1_review_history`，未无痕覆盖。q22 进入判分；q23 保持复核。
- 26期中物理 6 条、26期中数学 5 条等选择/填涂通过原答题纸图像逐项核对才进入 Judge；选择题的缺标签推断与红笔抑制均保留了来源页。
- 26期中数学 q12/q15/q23 未强行判分；未降低置信度门槛。

### C.4 q9 专项复核

`强基摸底考试:q9` 保持 **incorrect**。DSH 直接读原图确认学生只写 `7/3`；方程 `3[x]-1={x}+2x` 设 `x=n+f` 得 `f=(n-1)/3`，n=1,2,3，完整解为 `1、7/3、11/3`；原 official_answer `7/3` 已确认为学生题干手写并在上一任务撤回。题目要求方程的解，学生只给一个解，Judge 的 incomplete/incorrect 判断成立。该复核结论写入 `visual_context.q9_review`。

### C.5 P1 42 条逐条表

# P1 41 条答题纸 needs_review + 1 条视觉 needs_review 处理结果

| paper | q | 类型 | 决定 | 分类 | 旧作答 | 新作答 | 结果/状态 | Judge |
|---|---:|---|---|---|---|---|---|---|
| 高一-化学-离子方程式练习 | 3 | visual | keep_needs_review | ambiguous_or_incomplete | Cu^{2+}+SO_{4}^{2-}+Ba^{2+}+2OH^{-}=BaSO_{4}↓+Cu(OH)_{2} | Cu^{2+}+SO_{4}^{2-}+Ba^{2+}+2OH^{-}=BaSO_{4}↓+Cu(OH)_{2} |  / needs_review | llm_solution 0.6 |
| 高一-数学-26高一期中数学 | 7 | answer_sheet | promote_to_judge | clear_complete | B | B | correct / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 9 | answer_sheet | promote_to_judge | clear_complete | A | A | correct / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 11 | answer_sheet | promote_to_judge | clear_complete | $ (0,+\infty) $ | $ (0,+\infty) $ | correct / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 12 | answer_sheet | keep_needs_review | ambiguous_or_incomplete | $ a=-1,b=-2 $ | $ a=-1,b=-2 $ |  / needs_review |   |
| 高一-数学-26高一期中数学 | 13 | answer_sheet | promote_to_judge | clear_complete | $ 7 $ | $ 7 $ | correct / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 14 | answer_sheet | promote_to_judge | clear_complete | $ 1 $ , $ (0,1) $ | $ 1 $ , $ (0,1) $ | incorrect / graded | answer_key 0.95 |
| 高一-数学-26高一期中数学 | 15 | answer_sheet | keep_needs_review | ambiguous_or_incomplete | ② | ② |  / needs_review |   |
| 高一-数学-26高一期中数学 | 16 | answer_sheet | keep_needs_review | long_incomplete | 解：（Ⅰ） $ A=\{x+1)(x-2)>0\} =\{x\vert x>2或x<-1\} C\mathbb{R}A=\{x\vert1\leq x\leq2\} $ $$ \because C R A\cap B=\varnothing. $$ ①若 $ B=\phi, m-2\geq m+2 $.矛盾.若. ②若 $ B \neq \phi $:  $ m-2 \geq -1, m+2 \leq 2 $.  $ m+2 \leq  | 解：（Ⅰ） $ A=\{x+1)(x-2)>0\} =\{x\vert x>2或x<-1\} C\mathbb{R}A=\{x\vert1\leq x\leq2\} $ $$ \because C R A\cap B=\varnothing. $$ ①若 $ B=\phi, m-2\geq m+2 $.矛盾.若. ②若 $ B \neq \phi $:  $ m-2 \geq -1, m+2 \leq 2 $.  $ m+2 \leq  |  / needs_review |   |
| 高一-数学-26高一期中数学 | 17 | answer_sheet | keep_needs_review | long_incomplete | 解：（I） $ f(x) = x^2 - x - 1 $ （II） $ f(x) $ 与  $ g(x) $ 在四象限交于  $ A(x_1, y_1) $、 $ B(x_2, y_2) $ 两点。 $ \therefore ax^2 - ax - 1 = ax + 2 $。 $ ax^2 - 2ax - 3 = 0 $。 $ \Delta = 4a^2 - 4 \times ax (-3) $ $ = 4a + 12a $ $ = 4 | 解：（I） $ f(x) = x^2 - x - 1 $ （II） $ f(x) $ 与  $ g(x) $ 在四象限交于  $ A(x_1, y_1) $、 $ B(x_2, y_2) $ 两点。 $ \therefore ax^2 - ax - 1 = ax + 2 $。 $ ax^2 - 2ax - 3 = 0 $。 $ \Delta = 4a^2 - 4 \times ax (-3) $ $ = 4a + 12a $ $ = 4 |  / needs_review |   |
| 高一-数学-26高一期中数学 | 18 | answer_sheet | keep_needs_review | long_incomplete | (I) 证明: $ \left\{\begin{array}{l} f(x)=\frac{20x}{x^{2}+4} \\ f(-x)=\frac{-20x}{x^{2}+4} \end{array}\right. \therefore f(x)=-f(-x) $ | (I) 证明: $ \left\{\begin{array}{l} f(x)=\frac{20x}{x^{2}+4} \\ f(-x)=\frac{-20x}{x^{2}+4} \end{array}\right. \therefore f(x)=-f(-x) $ |  / needs_review |   |
| 高一-数学-26高一期中数学 | 19 | answer_sheet | promote_to_judge | clear_complete | B | B | correct / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 20 | answer_sheet | promote_to_judge | clear_complete | C | C | correct / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 21 | answer_sheet | promote_to_judge | clear_complete | C | C | incorrect / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 22 | answer_sheet | promote_to_judge | clear_complete | $ \frac{x\pi}{22.(-3,0]} $ | x∈(-3,0] | incorrect / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 23 | answer_sheet | keep_needs_review | ambiguous_or_incomplete | $ \frac{(-\infty,1]}{23.} $ $$ a\in[2,+\infty) $$ | (-∞,1]; a∈[2,+∞) |  / needs_review |   |
| 高一-数学-26高一期中数学 | 24 | answer_sheet | promote_to_judge | clear_complete | ① | ① | incorrect / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 25 | answer_sheet | keep_needs_review | long_incomplete | (Ⅰ) （Ⅱ）解： $ A $总数总和 $ (1+2n)\times2n\times\frac{1}{2}=n(1+2n) $. 每组和为 $ 1+2n $. 1~2n共2n个数.将(1,2n)(2,2n-1)...(n>,n+1)分为n组. 将每组前一个数放入A_{1}后个数放入A_{2}. 若$n$为偶，则将$\frac{n}{2}$组放入$A_{1}$，$\frac{n}{2}$组放入$A_{2}$，此时$\|S_{0}-S_{2 | (Ⅰ) （Ⅱ）解： $ A $总数总和 $ (1+2n)\times2n\times\frac{1}{2}=n(1+2n) $. 每组和为 $ 1+2n $. 1~2n共2n个数.将(1,2n)(2,2n-1)...(n>,n+1)分为n组. 将每组前一个数放入A_{1}后个数放入A_{2}. 若$n$为偶，则将$\frac{n}{2}$组放入$A_{1}$，$\frac{n}{2}$组放入$A_{2}$，此时$\|S_{0}-S_{2 |  / needs_review |   |
| 高一-数学-十一月数学统练 | 7 | answer_sheet | promote_to_judge | clear_complete | A | A | correct / graded | llm_solution 0.98 |
| 高一-数学-十一月数学统练 | 11 | answer_sheet | promote_to_judge | clear_complete | $ -5 $ | $ -5 $ | correct / graded | answer_key 1.0 |
| 高一-数学-十一月数学统练 | 15 | answer_sheet | promote_to_judge | clear_complete | ①②④ | ①②④ | correct / graded | llm_solution 0.95 |
| 高一-数学-十一月数学统练 | 16 | answer_sheet | keep_needs_review | long_incomplete | (12分) (1)  $ \frac{2}{x-1} \leq 1 $ $ \therefore B=\{x\vert x\geq3 \text{或} x<1\} $ ①若 $ x\rightarrow70 $ ∴2^{x}在上R上单调 $ \therefore C_{RB} = \{x \vert 1 \leq x < 3\} $ $$ \therefore0<x<2 $$ $$ 2\leq x-1.x\geq3 $$ 即 $ P A | (12分) (1)  $ \frac{2}{x-1} \leq 1 $ $ \therefore B=\{x\vert x\geq3 \text{或} x<1\} $ ①若 $ x\rightarrow70 $ ∴2^{x}在上R上单调 $ \therefore C_{RB} = \{x \vert 1 \leq x < 3\} $ $$ \therefore0<x<2 $$ $$ 2\leq x-1.x\geq3 $$ 即 $ P A |  / needs_review |   |
| 高一-数学-十一月数学统练 | 17 | answer_sheet | keep_needs_review | long_incomplete | (13分) (1)  $ \because f(x) $ 为定义在  $ \mathbb{R} $ 上的奇函数. $$ \therefore f(0)=\frac{3^{0}+a}{3^{0}+1}=\frac{a+1}{2}=0\therefore a=-1 $$ (Ⅱ) 由(1)知  $ a = -1 $.  $ \therefore f(x) = \frac{3^{x} - 1}{3^{x} + 1} $ $$ \therefor | (13分) (1)  $ \because f(x) $ 为定义在  $ \mathbb{R} $ 上的奇函数. $$ \therefore f(0)=\frac{3^{0}+a}{3^{0}+1}=\frac{a+1}{2}=0\therefore a=-1 $$ (Ⅱ) 由(1)知  $ a = -1 $.  $ \therefore f(x) = \frac{3^{x} - 1}{3^{x} + 1} $ $$ \therefor |  / needs_review |   |
| 高一-数学-十月数学统练 | 6 | answer_sheet | promote_to_judge | clear_complete | D | D | correct / graded | llm_solution 0.97 |
| 高一-数学-十月数学统练 | 15 | answer_sheet | promote_to_judge | clear_complete | ②①④ | ②①④ | incorrect / graded | answer_key 0.95 |
| 高一-数学-十月数学统练 | 16 | answer_sheet | keep_needs_review | long_incomplete | (本小题满分 12 分) 解: (1)  $ P: \forall x \in \mathbb{R}, ax^2 - ax + 3 \neq 0 $. ① 若  $ a = 0 $ 成立. ② 若  $ a \neq 0 $,  $ \Delta = a^2 - 12a < 0 $. $ \therefore a(a - 12) < 0 $,  $ 0 < a < 12 $. $ \therefore $ 综上,  $ a \in [0 | (本小题满分 12 分) 解: (1)  $ P: \forall x \in \mathbb{R}, ax^2 - ax + 3 \neq 0 $. ① 若  $ a = 0 $ 成立. ② 若  $ a \neq 0 $,  $ \Delta = a^2 - 12a < 0 $. $ \therefore a(a - 12) < 0 $,  $ 0 < a < 12 $. $ \therefore $ 综上,  $ a \in [0 |  / needs_review |   |
| 高一-数学-十月数学统练 | 18 | answer_sheet | keep_needs_review | long_incomplete | （本小题10分） 设 $ n(n \geq 2) $为正整数，若 $ \alpha = (x_1, x_2, \cdots, x_n) $满足：① $ x_i \in \{0, 1, \cdots, n-1\} $， $ i=1, 2, \ldots, n $； ②对于 $ 1\leq i<j\leq n $，均有 $ x_{i}\neq x_{j} $。则称 $ \alpha=(x_{1},x_{2},\cdots,x_{n}) $具 | （本小题10分） 设 $ n(n \geq 2) $为正整数，若 $ \alpha = (x_1, x_2, \cdots, x_n) $满足：① $ x_i \in \{0, 1, \cdots, n-1\} $， $ i=1, 2, \ldots, n $； ②对于 $ 1\leq i<j\leq n $，均有 $ x_{i}\neq x_{j} $。则称 $ \alpha=(x_{1},x_{2},\cdots,x_{n}) $具 |  / needs_review |   |
| 高一-物理-26高一期中物理 | 1 | answer_sheet | promote_to_judge | clear_complete | D | D | correct / graded | answer_key 0.98 |
| 高一-物理-26高一期中物理 | 3 | answer_sheet | promote_to_judge | clear_complete | D | D | correct / graded | answer_key 0.98 |
| 高一-物理-26高一期中物理 | 4 | answer_sheet | promote_to_judge | clear_complete | A | A | correct / graded | answer_key 0.98 |
| 高一-物理-26高一期中物理 | 5 | answer_sheet | promote_to_judge | clear_complete | B | B | correct / graded | answer_key 0.98 |
| 高一-物理-26高一期中物理 | 8 | answer_sheet | promote_to_judge | clear_complete | C | C | correct / graded | answer_key 0.98 |
| 高一-物理-26高一期中物理 | 9 | answer_sheet | promote_to_judge | clear_complete | C | C | correct / graded | answer_key 0.98 |
| 高一-物理-26高一期中物理 | 17 | answer_sheet | keep_needs_review | long_incomplete | $$ T\sin\theta=G_{2}求=m g=15N=T\times0. $$ $$ x=\frac{F弹}{K}=\frac{20N}{200N/m}=0.1m. $$ $$ \therefore T=\frac{15}{0.6}=25N. $$ ∴弹簧伸长  $ 0.1 \, m $. $$ F_{弹}=T\cos\theta=25\times0.8=20N $$ (2)  $ F_{正}=F_{支}=G+T\sin\thet | $$ T\sin\theta=G_{2}求=m g=15N=T\times0. $$ $$ x=\frac{F弹}{K}=\frac{20N}{200N/m}=0.1m. $$ $$ \therefore T=\frac{15}{0.6}=25N. $$ ∴弹簧伸长  $ 0.1 \, m $. $$ F_{弹}=T\cos\theta=25\times0.8=20N $$ (2)  $ F_{正}=F_{支}=G+T\sin\thet |  / needs_review |   |
| 高一-物理-26高一期中物理 | 19 | answer_sheet | keep_needs_review | long_incomplete | (1) a.  $ H=1280=\frac{1}{2}gt^{2}=\frac{1}{2}\times10\times t^{2}\cdot t^{2}=256.t=16s $ $$ V_{0}=g t=10\times16=160m/s $$ b.  $ F_{合}=G-f=G-\beta r^{2}v^{2}=G-\beta(r_{0}-kt)^{2}\times v^{2} $ 假设有一段时间匀速运动，则此时水滴受力为 0. $ | (1) a.  $ H=1280=\frac{1}{2}gt^{2}=\frac{1}{2}\times10\times t^{2}\cdot t^{2}=256.t=16s $ $$ V_{0}=g t=10\times16=160m/s $$ b.  $ F_{合}=G-f=G-\beta r^{2}v^{2}=G-\beta(r_{0}-kt)^{2}\times v^{2} $ 假设有一段时间匀速运动，则此时水滴受力为 0. $ |  / needs_review |   |
| 高一-物理-26高一期中物理 | 20 | answer_sheet | keep_needs_review | long_incomplete | (1) $$ F a=T\sin\theta=\frac{m g}{\cos\theta}\cdot\sin\theta=m g\tan\theta=m g\times\frac{r}{h} $$ $$ T\cos\theta=m g $$ 受力图作图区 (2) a. 6m/s b.16m/s C. 西南风 (3) 不正确 | (1) $$ F a=T\sin\theta=\frac{m g}{\cos\theta}\cdot\sin\theta=m g\tan\theta=m g\times\frac{r}{h} $$ $$ T\cos\theta=m g $$ 受力图作图区 (2) a. 6m/s b.16m/s C. 西南风 (3) 不正确 |  / needs_review |   |
| 高一-生物-26高一期中生物 | 29 | answer_sheet | promote_to_judge | clear_complete | B | B | incorrect / graded | answer_key 0.98 |
| 高一-生物-26高一期中生物 | 30 | answer_sheet | promote_to_judge | clear_complete | B | B | correct / graded | answer_key 0.98 |
| 高一-生物-26高一期中生物 | 31 | answer_sheet | keep_needs_review | long_incomplete | （9分） （1）减小 增强 (2) 叶绿素 (3) ① B组正常生长，而C组组表现出白菌病 B组，A组均正常生长 对比A_{3}B幼苗生长发育状况发育状况相同且适宜条件下培育相同的一段时间，缺锌、镁培养液情况下幼苗生长A组幼苗正常生长，B组幼苗表现出白苗病。 | （9分） （1）减小 增强 (2) 叶绿素 (3) ① B组正常生长，而C组组表现出白菌病 B组，A组均正常生长 对比A_{3}B幼苗生长发育状况发育状况相同且适宜条件下培育相同的一段时间，缺锌、镁培养液情况下幼苗生长A组幼苗正常生长，B组幼苗表现出白苗病。 |  / needs_review |   |
| 高一-生物-26高一期中生物 | 32 | answer_sheet | keep_needs_review | long_incomplete | （15分） (1) C. ☑ N ___ (2) 果糖 糖原 蔗糖 淀粉 葡萄糖 (3) 核苷酸. (4) 细胞质蛋白质. (5) 蓝 C a 振荡均匀 紫色砖红色沉淀 颜色较深沉淀较多 (6) 蛋白质 糖类 | （15分） (1) C. ☑ N ___ (2) 果糖 糖原 蔗糖 淀粉 葡萄糖 (3) 核苷酸. (4) 细胞质蛋白质. (5) 蓝 C a 振荡均匀 紫色砖红色沉淀 颜色较深沉淀较多 (6) 蛋白质 糖类 |  / needs_review |   |
| 高一-生物-26高一期中生物 | 33 | answer_sheet | keep_needs_review | long_incomplete | （8分） (1) 脱水缩合 (2) (3) Ac (4) 蛋白质的结构是由氨基酸序列精确编码的 | （8分） (1) 脱水缩合 (2) (3) Ac (4) 蛋白质的结构是由氨基酸序列精确编码的 |  / needs_review |   |
| 高一-生物-26高一期中生物 | 35 | answer_sheet | keep_needs_review | long_incomplete | （8分） (1) 纤维素和果胶 保护和支持 (2) 叶绿体.液泡.细胞壁 细胞质 胞间连 (3) [⑤] 线粒体 ✓ 有氧呼吸主要场所 ☐ ☐ ☐ | （8分） (1) 纤维素和果胶 保护和支持 (2) 叶绿体.液泡.细胞壁 细胞质 胞间连 (3) [⑤] 线粒体 ✓ 有氧呼吸主要场所 ☐ ☐ ☐ |  / needs_review |   |


---

## D. 剩余 missing 定向恢复（P2）

### D.1 199 → 157

| 类别 | 开始 | 结束 | 恢复 | 未恢复原因 |
|---|---:|---:|---:|---|
| `ocr_or_alignment_failure` | 36 | 3 | 33 | 强基 q2 旧 OCR `\frac{3}{2}70` 不可靠；氧化还原 q11/q12 OCR 不可靠 |
| `choice_marking` | 19 | 13 | 6 | 强基 q12/q15 标记不完整；曲线运动 q9/q11/q17/q18 有重复/偏移题号；牛顿 q28–q30/q33/q35/q36 未见唯一标记；十月物理 q2 源题号偏移 |
| `uncertain` | 77 | 75 | 2 | 1124 q11（Judge 失败，转 needs_review）、实验-弹簧 q4（长/任务答案，转 needs_review）；其余无可恢复可靠证据 |
| `short_answer_writing` | 1 | 0 | 1 | 九月数学 q15 已恢复（判 incorrect：仅答①，漏②④） |
| `handwritten_working` | 5 | 5 | 0 | 25期中 q17/q18、1130 q13/q14、十月物理 q16；长过程，需进一步过程评分/图像复核 |
| `separate_answer_sheet` | 4 | 4 | 0 | 26期中化学 q27 红笔污染拒绝；十月化学 q18/十一月数学 q18 长答案未解析；26期中物理 q2 跨印刷 2/3 题号 |
| `blank_or_unanswered` | 42 | 42 | 0 | 已有图像证据支持空白/未作答；不伪造 |
| `image_unavailable` | 15 | 15 | 0 | 25期中数学答题纸未扫描；无图像证据 |
| **合计** | **199** | **157** | **42** | |

### D.2 42 条实际恢复

| 来源 | 数量 | 说明 |
|---|---:|---|
| 上一轮撤回 official 的历史 OCR 值 | 26 | 离子方程式 q5–q24（20）、25期中 q23/q24（2）、1124 q11（1）、1130 q31（1）、匀变速 q1（1）、实验-弹簧 q4（1） |
| 氧化还原打印题面 OCR 系数行 | 9 | q1/q5/q6/q7/q10/q13/q14 判分；q8/q9 因官方表列缺系数，保持 needs_review |
| 原图清晰选择/短填 | 7 | 25期中 q21；九月 q9/q10/q15；牛顿 q18/q24/q34 |

- **视觉 API 调用：0 次**；**OCR API 调用：0 次**。P2 全部使用既有 OCR 文本、上一轮官方答案历史、本地原始 JPG 和现有 Judge；没有整页外发、没有新 Provider、没有新视觉平台。
- 最终结果：P2 42 条中 27 correct、8 incorrect、7 needs_review。
- P2 新增错题 8 条：离子方程式 q16（漏 2H₂O）、q19（写了化学方程式而非离子方程式）、q22/q23/q24（第二式不完整）；25期中 q21（学生 C，独立解 A）、q23（闭区间写成 [1,√2]，应为 (1,√2]）；九月 q15（只答①，漏②④）。
- P2 7 条 needs_review：1124 q11（Judge 返回 invalid source-selection response，重试 1 次仍失败，合计 2 次尝试；转 needs_review）；25期中 q24（学生仅答第(1)问）；氧化还原 q8/q9（官方表格缺系数）；1130 q31、匀变速 q1、实验-弹簧 q4（长过程/不确定来源）。
- 强基 q2 未恢复：旧 OCR 值不可靠，不猜。氧化还原 q11/q12 未恢复：OCR 不可靠。强基 q12/q15、曲线运动 q9/q11/q17/q18、牛顿 q28–q30/q33/q35/q36、十月物理 q2 均未强行恢复。
- 未达到 ≤10% missing（83 条）。即使恢复所有 36 OCR + 19 choice + 5 handwritten + 1 short + 4 answer-sheet，理论剩余仍至少 134 条；要低于 83 必须从 77 条 uncertain 中额外恢复 51 条。本轮不把 uncertain 当作空白，也不为了数字降低识别/判分标准；需要后续逐页人工/局部视觉复核，或新增真实来源。

### D.3 P2 42 条逐条表

# P2 新增恢复的 42 条 missing 作答

| paper | q | 来源 | 恢复答案 | 结果/状态 | Judge | 错题状态 |
|---|---:|---|---|---|---|---|
| 高一-化学-氧化还原反应方程式书写 | 1 | redox_stem_coefficients | 1,14,2,2,7,3 | correct / graded | answer_key |  |
| 高一-化学-氧化还原反应方程式书写 | 5 | redox_stem_coefficients | 1,4,1,4,2 | correct / graded | answer_key |  |
| 高一-化学-氧化还原反应方程式书写 | 6 | redox_stem_coefficients | 3,6,2,1,3 | correct / graded | answer_key |  |
| 高一-化学-氧化还原反应方程式书写 | 7 | redox_stem_coefficients | 5,1,3,3,3,3 | correct / graded | answer_key |  |
| 高一-化学-氧化还原反应方程式书写 | 8 | redox_stem_coefficients | 2,5,3,1,5,2,8 |  / needs_review |  |  |
| 高一-化学-氧化还原反应方程式书写 | 9 | redox_stem_coefficients | 5,2,3,5,1,2,8 |  / needs_review |  |  |
| 高一-化学-氧化还原反应方程式书写 | 10 | redox_stem_coefficients | 3,22,6,10,3,8 | correct / graded | answer_key |  |
| 高一-化学-氧化还原反应方程式书写 | 13 | redox_stem_coefficients | 4,10,2,4,1,5 | correct / graded | answer_key |  |
| 高一-化学-氧化还原反应方程式书写 | 14 | redox_stem_coefficients | 1,4,1,1,1,2 | correct / graded | answer_key |  |
| 高一-化学-离子方程式练习 | 5 | withdrawn_official_ocr | $ \mathrm{Cu(OH)_{2} + 2H^{+} = Cu^{2+} + 2H_{2}O} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 6 | withdrawn_official_ocr | $ \mathrm{Fe}_{2}\mathrm{O}_{3} + 6\mathrm{H}^{+} = 2\mathrm{Fe}^{3+} + 3\mathrm{H}_{2}\mathrm{O} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 7 | withdrawn_official_ocr | $ Ca^{2+} + 2OH^{-} + CO_{2} = CaCO_{3}\downarrow + H_{2}O $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 8 | withdrawn_official_ocr | $ \mathrm{CH}_{3}\mathrm{COO}^{-}+\mathrm{H}^{+}=\mathrm{CH}_{3}\mathrm{COOH} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 9 | withdrawn_official_ocr | $ \mathrm{Mg} + 2\mathrm{H}^{+} = \mathrm{Mg}^{2+} + \mathrm{H}_{2}\uparrow $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 10 | withdrawn_official_ocr | $ Cu + 2Ag^{+} = Cu^{2+} + 2Ag $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 11 | withdrawn_official_ocr | $ \mathrm{HCO}_{3}^{-}+\mathrm{H}^{+}=\mathrm{H}_{2}\mathrm{O}+\mathrm{CO}_{2}\uparrow $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 12 | withdrawn_official_ocr | $ \mathrm{Mg(OH)}_{2} + 2\mathrm{H}^{+} = \mathrm{Mg}^{2+} + 2\mathrm{H}_{2}\mathrm{O} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 13 | withdrawn_official_ocr | $ \mathrm{OH}^{-} + \mathrm{CO}_{2} = \mathrm{HCO}_{3}^{-} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 14 | withdrawn_official_ocr | $ \mathrm{HCO}_{3}^{-} + \mathrm{H}^{+} = \mathrm{CO}_{2}\uparrow + \mathrm{H}_{2}\mathrm{O} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 15 | withdrawn_official_ocr | $ \mathrm{SO}_{4}^{2-} + \mathrm{Ba}^{2+} = \mathrm{BaSO}_{4} \downarrow $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 16 | withdrawn_official_ocr | $ 2HCO_{3}^{-} + Ca^{2+} + 2OH^{-} = CaCO_{3}\downarrow + CO_{3}^{2-} $ | incorrect / graded | llm_solution | active |
| 高一-化学-离子方程式练习 | 17 | withdrawn_official_ocr | ans#1. $ \mathrm{Fe} + \mathrm{Cu}^{2+} = \mathrm{Fe}^{2+} + \mathrm{Cu} $ ans#2. $ \mathrm{Fe} + \mathrm{CuSO}_{4} = \mathrm{FeSO}_{4} + \mathrm{Cu} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 18 | withdrawn_official_ocr | ans#1. $ 2H^{+} + SO_{4}^{2-} + Ba^{2+} + 2OH^{-} = BaSO_{4}\downarrow + 2H_{2}O $ ans#2. $ H_{2}SO_{4} + Ba(OH)_{2} = BaSO_{4} + 2H_{2}O $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 19 | withdrawn_official_ocr | $ \mathrm{CH}_{3}\mathrm{COOH}+\mathrm{NaOH}\xlongequal\ \mathrm{CH}_{3}\mathrm{COONa}+\mathrm{H}_{2}\mathrm{O} $ | incorrect / graded | llm_solution | active |
| 高一-化学-离子方程式练习 | 20 | withdrawn_official_ocr | ans#1. $ Fe^{3+}+3OH^{-}=Fe(OH)_{3}\downarrow $ ans#2. $$ F e C l_{3}+3K O H=F e(O H)_{3}\downarrow+3K C l $$ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 21 | withdrawn_official_ocr | ans#1. $ \mathrm{CaCO}_{3} + 2\mathrm{H}^{+} = \mathrm{Ca}^{2+} + \mathrm{CO}_{2}\uparrow + \mathrm{H}_{2}\mathrm{O} $ ans#2. $ \mathrm{CaCO}_{3} + 2\mathrm{HCl} = \mathrm{CaCl}_{2} + \mathrm{CO}_{2} + \mathrm{H}_{2}\mat | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 22 | withdrawn_official_ocr | ans#1. $ NH_{3}\cdot H_{2}O + H^{+} = NH_{4}^{+} + H_{2}O $ ans#2. $ NH_{3}\cdot H_{2}O + H_{2}SO_{4} \rightleftharpoons NH_{4}^{+} $ | incorrect / graded | llm_solution | active |
| 高一-化学-离子方程式练习 | 23 | withdrawn_official_ocr | ans#1. $ HCO_{3}^{-} + OH^{-} = H_{2}O + CO_{3}^{2-} $ ans#2. $ NaHCO_{3} + NaOH $ | incorrect / graded | llm_solution | active |
| 高一-化学-离子方程式练习 | 24 | withdrawn_official_ocr | ans#1. $ Ba^{2+} + OH^{-} + HCO_{3}^{-} = BaCO_{3}\downarrow + H_{2}O $ ans#2. $ Na_{2}CO_{3} + Ba(OH)_{2} = NaOH + BaCO_{3} $ | incorrect / graded | llm_solution | active |
| 高一-数学-25高一期中数学 | 21 | clear_choice_or_short_mark | C | incorrect / graded | llm_solution | active |
| 高一-数学-25高一期中数学 | 23 | withdrawn_official_ocr | \left[1, \sqrt{2}\right] | incorrect / graded | llm_solution | active |
| 高一-数学-25高一期中数学 | 24 | withdrawn_official_ocr | （1）. \left[\frac{1-\sqrt{5}}{2},\frac{1+\sqrt{5}}{2}\right] |  / needs_review | llm_solution |  |
| 高一-数学-九月数学统练 | 9 | clear_choice_or_short_mark | B | correct / graded | llm_solution |  |
| 高一-数学-九月数学统练 | 10 | clear_choice_or_short_mark | C | correct / graded | llm_solution |  |
| 高一-数学-九月数学统练 | 15 | clear_choice_or_short_mark | ① | incorrect / graded | llm_solution | active |
| 高一-物理-1124传送带专题 | 11 | withdrawn_official_ocr | D |  / needs_review | integrity_remediation_02_p2 |  |
| 高一-物理-1130周末作业连接体与临界 | 31 | withdrawn_official_ocr | (1). \therefore y_{1}=\frac{a_{1}}{9}=0.1\therefore y_{2}=0.2 (2). t_{总}=t+t^{\prime}=8.25s (3). 18 |  / needs_review |  |  |
| 高一-物理-匀变速补充例题 | 1 | withdrawn_official_ocr | （1）. h=10\times15+\frac{1}{2}\times10\times15=1275m （2）. h_{0}=\frac{1}{2}g t_{0}^{2}=\frac{1}{2}\times10\times1=5m （2）. t=15 （3）. V_{0.5}=10-10\times0.5=5m/s=V_{1.5} （3）. x_{0.5}=10\times0.5-\frac{1}{2}\times0.5^{2}\tim |  / needs_review |  |  |
| 高一-物理-实验-探究弹簧弹力与形变量的关系 | 4 | withdrawn_official_ocr | 任务1. [图片答案] 任务2. F(x)=2.5x 任务3. 斜率k：弹簧劲度系数。横截距、理想情表示弹簧产生单位伸长。若不为0则表示弹簧所需的弹力。达到定值弹簧纵截距：理想情况为0。伸长。若不为0则表示弹力为0时弹簧已有伸长。 |  / needs_review |  |  |
| 高一-物理-牛顿定律周末练习 | 18 | clear_choice_or_short_mark | C | correct / graded | answer_key |  |
| 高一-物理-牛顿定律周末练习 | 24 | clear_choice_or_short_mark | D | correct / graded | llm_solution |  |
| 高一-物理-牛顿定律周末练习 | 34 | clear_choice_or_short_mark | BC | correct / graded | llm_solution |  |


---

## E. 数据完整性

### E.1 不变量

| 检查 | 结果 |
|---|---|
| 49 个 paper_id | 49，保留 |
| 834 个 attempt ID | 834，保留（`attempt_ids_preserved=true`） |
| 旧 attempt | 987，保留 |
| 旧错题 | 101，保留 |
| 原有 576 条作答 | 576/576 文本相同 |
| 原有 48 条 needs_review | 48/48 仍 needs_review、result null |
| 上一轮 59 条新增作答 | 57 条文本相同；2 条 P1 复核修正（26期中数学 q22/q23），旧值保存在 `p1_review_history`，全部可追溯 |
| 原 66 条 error_record | 66/66 存在 |
| 新错题 | +16（P0 2 + P1 6 + P2 8），无重复 |
| 新错题明细 | P0: 25期中 q25、十一月 q14；P1: 26期中数学 q14/q21/q22/q24、十月数学 q15、26期中生物 q29；P2: 离子 q16/q19/q22/q23/q24、25期中 q21/q23、九月 q15 |
| error_records 总数/状态 | 82（active 80 / review 2） |
| notebook_entries | 834；508 correct / 80 incorrect / 246 ungraded |
| practice_review_state | 82 行；80 个 active mistake；2 个 ungraded/needs_review 行已置 is_mistake=0（不删除） |
| `active non-incorrect` | 0 |
| `incorrect not active` | 0 |
| pending | 0 |
| 所有 72 条 unverified_stem_inline 的 history | 72/72 有 `official_answer_history` |
| P0 49 条 provenance | 49/49 有 `official_answer_provenance` |
| P1 42 条 review | 42/42 有 `p1_review` |
| P2 42 条 recovery | 42/42 有 `p2_recovery` |
| q9 专项 | 1 条 `q9_review` |

### E.2 判分历史与回滚材料

- P0 41 条撤回记录全部在 `grading_history` 中保存原 result、原 is_correct、原 assessment_status、原 judge、原 error_record、原 official_answer 与 source_ranges；新 judge 独立写入。
- P0 的 `official_answer_history` 保存旧值/旧状态、来源范围、撤回原因、manifest 路径、时间；8 条 verified_official 也记录原题干来源与印刷键来源。
- P1 的 `p1_review_history` 保存旧 user_answer、修正后 user_answer、旧状态、决定、原因、来源页。
- P2 的 `p2_recovery_history` 保存恢复来源、恢复答案、原状态、决定、Judge 结果。
- 原 66 条 error_record 均未删除；2 条原 incorrect 转 review；新增 16 条 active；没有重复 error id。

### E.3 备份（本轮新建，未覆盖上一任务备份）

| 备份 | SHA256 |
|---|---|
| `backups/mastery-pre-p0-20261216-003012.db` | `1539e0c0956b117780f72478b194cad7ddeb93d0b4d0e784ed69ce12099e0389` |
| `backups/chat_history-pre-p0-20261216-003012.db` | `7d8c15a96ae63d1a13357aa480ca0e911ee93a7d644ce76642f1f48ba9822ecd` |
| `backups/mastery-pre-p1-20261216-003828.db` | `4f352c5298e98c4462f89cd78e855f86367fedd66b08b97d4c0976539ba7b43f` |
| `backups/chat_history-pre-p1-20261216-003828.db` | `a7a28afb13dfe671ab8ad505a6dce3d957f9ebcec3d4787b58547fa68f22e075` |
| `backups/mastery-pre-p2-20261216-004334.db` | `7daf254669ae8979643caf5253bf04dbcf5720f20e8f5e4d073081f8a778a719` |
| `backups/chat_history-pre-p2-20261216-004334.db` | `5011ebed44af4b2a3df408cd2198a18594e167d38e770f6addb6965853feac0a` |
| `backups/mastery-final-20261216-005043.db` | `9583bbb8b872fbef1459c5c2561ef877c149094aa49b8ef6db691ab34c1d543a` |
| `backups/chat_history-final-20261216-005043.db` | `06ae7d0e9c5e5021282ba6e2ff65fd5461b702425125b7764cb04769d27ec7c9` |

- pre-p0 源库大小：mastery 26,804,224 bytes，chat_history 55,529,472 bytes；源主文件 SHA256：`aa26d390c1c5426f4e8fc9641719afe2315c9e092adaf80724c0135431fb2d6d` / `4004d7e1aeab07b13eb52f5f1b7e4822cc26ac80e5fba0a8d97569e9368d280b`；SQLite integrity_check 均为 `ok`。
- 备份目录：`Question Core/runs/jojo_learning_evidence_and_grading_integrity_remediation_02/backups/`。旧备份目录因 ACL 不可写，未使用；未覆盖任何历史备份。

### E.4 数据外发 / QCore / LML / Preprocessing

- 本轮 **0 次视觉 API 调用、0 次 OCR API 调用**；没有发送任何整页图像，没有发送姓名/学号，没有新的 Provider。
- 现有 Judge 的 32 次文本 LLM 调用（deepseek-flash）：prompt 52,593 + completion 95,997 = 148,590 tokens；累计时长 447.2 s；本地无单价，未计算货币成本。Judge 只使用题目文本、学生答案和官方答案/LLM 求解；不发送图片。
- 未执行 QCore 正式数据写入；未改 LML；未改 Preprocessing 源码或正式产物；未重建 Preprocessing；未对 49 套题目页重新 OCR。
- 未新建表/列/服务/视觉平台；`visual_context` 只增加 JSON 审计字段。

---

## F. 工程交付

### F.1 文件与结构

- 生产代码：**本轮未修改 DeepTutor 生产代码**（现有 `student_paper` / `LearningStore` / `grade_pending` / notebook 同步机制即可完成任务）。
- 本轮运行脚本与数据（均位于 `Question Core/runs/jojo_learning_evidence_and_grading_integrity_remediation_02/`）：
  - `build_p0_ledger.py`、`map_official_pages.py`、`classify_p0.py`、`apply_p0_official_actions.py`、`reconcile_p0.py`
  - `build_p1_ledger.py`、`classify_p1.py`、`apply_p1.py`、`reconcile_p1.py`
  - `build_p2_ledger.py`、`apply_p2_simple.py`、`reconcile_p2.py`、`sync_p0_practice_review.py`
  - `verify_original_baseline.py`、`verify_final.py`、`final_view.py`
  - `backup_and_snapshot.py`、`backup_extra.py`、`collect_usage.py`、`collect_final_stats_02.py`、`generate_final_tables.py`
  - 报告/表：`docs/reports/jojo_learning_evidence_and_grading_integrity_remediation_02/REPORT.md`、`P0_RECORDS.md`、`P1_RECORDS.md`、`P2_RECOVERED.md`、`final_stats.json`、`MIMO_REVIEW_PACKET.md`
- 没有新增数据库表/列/独立视觉系统/第二个数据库/Judge API/异步队列服务。

### F.2 测试

```
190 passed in 18.07s
```

覆盖：student paper pipeline、answer sheet parser、visual evidence、red marks、Manifest Bridge、LearningStore、practice API、qc learning、notebook service/API、SQLite runtime/health/backup rotation。日志：`pytest_full.log`。无环境性测试失败。
一次 Judge 模型输出失败（1124 q11：`The model returned an invalid source-selection response. Please retry.`）已重试 1 次仍失败（合计 2 次尝试），按规则转为 needs_review，未伪造判分。

### F.3 Git

- Root: branch `main`, HEAD `abe9fbc2fe852f8297da693511ee8bff938a9989`
- DeepTutor: branch `aitutor/deeptutor-integration`, HEAD `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654`
- Preprocessing: branch `main`, HEAD `5c3f4d388b01b38b9a06eafef7ae4cde1dd925f0`
- 未 commit、未 push；未 reset/clean/stash；原有 dirty state 保留。根仓库/子模块 pre-existing 修改与未跟踪文件保留；本轮新增主要是 `Question Core/runs/...` 运行产物与 `docs/reports/...` 报告。

---

## G. MIMO 独立复核

**MIMO REVIEW: PENDING**。本轮尚未收到独立 MIMO 复核结论，因此不声明当前任务 MIMO PASS；上一任务 MIMO 结论为 `ACCEPTED WITH DOCUMENTED LIMITATIONS`，本任务不能沿用为结论。

复核材料：`docs/reports/jojo_learning_evidence_and_grading_integrity_remediation_02/MIMO_REVIEW_PACKET.md`，以及本报告附表、`Question Core/runs/jojo_learning_evidence_and_grading_integrity_remediation_02/` 下的备份、逐条表、验证文件。复核重点：

1. 49 条是否逐条分类，8 条印刷键、40 条学生、1 条不确定是否成立；
2. 原 official_answer、原 verdict、原 judge reason、原 error_record 是否在 history 中完整保留；
3. 新 verdict 是否基于真实证据，是否出现错误撤回/重复错题；
4. 41 条答题纸 needs_review 的 23/19 分类是否合理，q9 数学复核是否成立；
5. P2 42 条恢复是否都有来源，是否错误题号匹配/红笔污染；
6. 157 条剩余 missing 的分类与原因；
7. 834/49/987/101/576/48 是否保留；
8. 是否有新增第三方视觉/OCR 外发（本轮为 0）；
9. QCore/LML/Preprocessing 边界是否保持不变。

---

## 附录：逐条表

# P1 41 条答题纸 needs_review + 1 条视觉 needs_review 处理结果

| paper | q | 类型 | 决定 | 分类 | 旧作答 | 新作答 | 结果/状态 | Judge |
|---|---:|---|---|---|---|---|---|---|
| 高一-化学-离子方程式练习 | 3 | visual | keep_needs_review | ambiguous_or_incomplete | Cu^{2+}+SO_{4}^{2-}+Ba^{2+}+2OH^{-}=BaSO_{4}↓+Cu(OH)_{2} | Cu^{2+}+SO_{4}^{2-}+Ba^{2+}+2OH^{-}=BaSO_{4}↓+Cu(OH)_{2} |  / needs_review | llm_solution 0.6 |
| 高一-数学-26高一期中数学 | 7 | answer_sheet | promote_to_judge | clear_complete | B | B | correct / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 9 | answer_sheet | promote_to_judge | clear_complete | A | A | correct / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 11 | answer_sheet | promote_to_judge | clear_complete | $ (0,+\infty) $ | $ (0,+\infty) $ | correct / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 12 | answer_sheet | keep_needs_review | ambiguous_or_incomplete | $ a=-1,b=-2 $ | $ a=-1,b=-2 $ |  / needs_review |   |
| 高一-数学-26高一期中数学 | 13 | answer_sheet | promote_to_judge | clear_complete | $ 7 $ | $ 7 $ | correct / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 14 | answer_sheet | promote_to_judge | clear_complete | $ 1 $ , $ (0,1) $ | $ 1 $ , $ (0,1) $ | incorrect / graded | answer_key 0.95 |
| 高一-数学-26高一期中数学 | 15 | answer_sheet | keep_needs_review | ambiguous_or_incomplete | ② | ② |  / needs_review |   |
| 高一-数学-26高一期中数学 | 16 | answer_sheet | keep_needs_review | long_incomplete | 解：（Ⅰ） $ A=\{x+1)(x-2)>0\} =\{x\vert x>2或x<-1\} C\mathbb{R}A=\{x\vert1\leq x\leq2\} $ $$ \because C R A\cap B=\varnothing. $$ ①若 $ B=\phi, m-2\geq m+2 $.矛盾.若. ②若 $ B \neq \phi $:  $ m-2 \geq -1, m+2 \leq 2 $.  $ m+2 \leq  | 解：（Ⅰ） $ A=\{x+1)(x-2)>0\} =\{x\vert x>2或x<-1\} C\mathbb{R}A=\{x\vert1\leq x\leq2\} $ $$ \because C R A\cap B=\varnothing. $$ ①若 $ B=\phi, m-2\geq m+2 $.矛盾.若. ②若 $ B \neq \phi $:  $ m-2 \geq -1, m+2 \leq 2 $.  $ m+2 \leq  |  / needs_review |   |
| 高一-数学-26高一期中数学 | 17 | answer_sheet | keep_needs_review | long_incomplete | 解：（I） $ f(x) = x^2 - x - 1 $ （II） $ f(x) $ 与  $ g(x) $ 在四象限交于  $ A(x_1, y_1) $、 $ B(x_2, y_2) $ 两点。 $ \therefore ax^2 - ax - 1 = ax + 2 $。 $ ax^2 - 2ax - 3 = 0 $。 $ \Delta = 4a^2 - 4 \times ax (-3) $ $ = 4a + 12a $ $ = 4 | 解：（I） $ f(x) = x^2 - x - 1 $ （II） $ f(x) $ 与  $ g(x) $ 在四象限交于  $ A(x_1, y_1) $、 $ B(x_2, y_2) $ 两点。 $ \therefore ax^2 - ax - 1 = ax + 2 $。 $ ax^2 - 2ax - 3 = 0 $。 $ \Delta = 4a^2 - 4 \times ax (-3) $ $ = 4a + 12a $ $ = 4 |  / needs_review |   |
| 高一-数学-26高一期中数学 | 18 | answer_sheet | keep_needs_review | long_incomplete | (I) 证明: $ \left\{\begin{array}{l} f(x)=\frac{20x}{x^{2}+4} \\ f(-x)=\frac{-20x}{x^{2}+4} \end{array}\right. \therefore f(x)=-f(-x) $ | (I) 证明: $ \left\{\begin{array}{l} f(x)=\frac{20x}{x^{2}+4} \\ f(-x)=\frac{-20x}{x^{2}+4} \end{array}\right. \therefore f(x)=-f(-x) $ |  / needs_review |   |
| 高一-数学-26高一期中数学 | 19 | answer_sheet | promote_to_judge | clear_complete | B | B | correct / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 20 | answer_sheet | promote_to_judge | clear_complete | C | C | correct / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 21 | answer_sheet | promote_to_judge | clear_complete | C | C | incorrect / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 22 | answer_sheet | promote_to_judge | clear_complete | $ \frac{x\pi}{22.(-3,0]} $ | x∈(-3,0] | incorrect / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 23 | answer_sheet | keep_needs_review | ambiguous_or_incomplete | $ \frac{(-\infty,1]}{23.} $ $$ a\in[2,+\infty) $$ | (-∞,1]; a∈[2,+∞) |  / needs_review |   |
| 高一-数学-26高一期中数学 | 24 | answer_sheet | promote_to_judge | clear_complete | ① | ① | incorrect / graded | answer_key 0.99 |
| 高一-数学-26高一期中数学 | 25 | answer_sheet | keep_needs_review | long_incomplete | (Ⅰ) （Ⅱ）解： $ A $总数总和 $ (1+2n)\times2n\times\frac{1}{2}=n(1+2n) $. 每组和为 $ 1+2n $. 1~2n共2n个数.将(1,2n)(2,2n-1)...(n>,n+1)分为n组. 将每组前一个数放入A_{1}后个数放入A_{2}. 若$n$为偶，则将$\frac{n}{2}$组放入$A_{1}$，$\frac{n}{2}$组放入$A_{2}$，此时$\|S_{0}-S_{2 | (Ⅰ) （Ⅱ）解： $ A $总数总和 $ (1+2n)\times2n\times\frac{1}{2}=n(1+2n) $. 每组和为 $ 1+2n $. 1~2n共2n个数.将(1,2n)(2,2n-1)...(n>,n+1)分为n组. 将每组前一个数放入A_{1}后个数放入A_{2}. 若$n$为偶，则将$\frac{n}{2}$组放入$A_{1}$，$\frac{n}{2}$组放入$A_{2}$，此时$\|S_{0}-S_{2 |  / needs_review |   |
| 高一-数学-十一月数学统练 | 7 | answer_sheet | promote_to_judge | clear_complete | A | A | correct / graded | llm_solution 0.98 |
| 高一-数学-十一月数学统练 | 11 | answer_sheet | promote_to_judge | clear_complete | $ -5 $ | $ -5 $ | correct / graded | answer_key 1.0 |
| 高一-数学-十一月数学统练 | 15 | answer_sheet | promote_to_judge | clear_complete | ①②④ | ①②④ | correct / graded | llm_solution 0.95 |
| 高一-数学-十一月数学统练 | 16 | answer_sheet | keep_needs_review | long_incomplete | (12分) (1)  $ \frac{2}{x-1} \leq 1 $ $ \therefore B=\{x\vert x\geq3 \text{或} x<1\} $ ①若 $ x\rightarrow70 $ ∴2^{x}在上R上单调 $ \therefore C_{RB} = \{x \vert 1 \leq x < 3\} $ $$ \therefore0<x<2 $$ $$ 2\leq x-1.x\geq3 $$ 即 $ P A | (12分) (1)  $ \frac{2}{x-1} \leq 1 $ $ \therefore B=\{x\vert x\geq3 \text{或} x<1\} $ ①若 $ x\rightarrow70 $ ∴2^{x}在上R上单调 $ \therefore C_{RB} = \{x \vert 1 \leq x < 3\} $ $$ \therefore0<x<2 $$ $$ 2\leq x-1.x\geq3 $$ 即 $ P A |  / needs_review |   |
| 高一-数学-十一月数学统练 | 17 | answer_sheet | keep_needs_review | long_incomplete | (13分) (1)  $ \because f(x) $ 为定义在  $ \mathbb{R} $ 上的奇函数. $$ \therefore f(0)=\frac{3^{0}+a}{3^{0}+1}=\frac{a+1}{2}=0\therefore a=-1 $$ (Ⅱ) 由(1)知  $ a = -1 $.  $ \therefore f(x) = \frac{3^{x} - 1}{3^{x} + 1} $ $$ \therefor | (13分) (1)  $ \because f(x) $ 为定义在  $ \mathbb{R} $ 上的奇函数. $$ \therefore f(0)=\frac{3^{0}+a}{3^{0}+1}=\frac{a+1}{2}=0\therefore a=-1 $$ (Ⅱ) 由(1)知  $ a = -1 $.  $ \therefore f(x) = \frac{3^{x} - 1}{3^{x} + 1} $ $$ \therefor |  / needs_review |   |
| 高一-数学-十月数学统练 | 6 | answer_sheet | promote_to_judge | clear_complete | D | D | correct / graded | llm_solution 0.97 |
| 高一-数学-十月数学统练 | 15 | answer_sheet | promote_to_judge | clear_complete | ②①④ | ②①④ | incorrect / graded | answer_key 0.95 |
| 高一-数学-十月数学统练 | 16 | answer_sheet | keep_needs_review | long_incomplete | (本小题满分 12 分) 解: (1)  $ P: \forall x \in \mathbb{R}, ax^2 - ax + 3 \neq 0 $. ① 若  $ a = 0 $ 成立. ② 若  $ a \neq 0 $,  $ \Delta = a^2 - 12a < 0 $. $ \therefore a(a - 12) < 0 $,  $ 0 < a < 12 $. $ \therefore $ 综上,  $ a \in [0 | (本小题满分 12 分) 解: (1)  $ P: \forall x \in \mathbb{R}, ax^2 - ax + 3 \neq 0 $. ① 若  $ a = 0 $ 成立. ② 若  $ a \neq 0 $,  $ \Delta = a^2 - 12a < 0 $. $ \therefore a(a - 12) < 0 $,  $ 0 < a < 12 $. $ \therefore $ 综上,  $ a \in [0 |  / needs_review |   |
| 高一-数学-十月数学统练 | 18 | answer_sheet | keep_needs_review | long_incomplete | （本小题10分） 设 $ n(n \geq 2) $为正整数，若 $ \alpha = (x_1, x_2, \cdots, x_n) $满足：① $ x_i \in \{0, 1, \cdots, n-1\} $， $ i=1, 2, \ldots, n $； ②对于 $ 1\leq i<j\leq n $，均有 $ x_{i}\neq x_{j} $。则称 $ \alpha=(x_{1},x_{2},\cdots,x_{n}) $具 | （本小题10分） 设 $ n(n \geq 2) $为正整数，若 $ \alpha = (x_1, x_2, \cdots, x_n) $满足：① $ x_i \in \{0, 1, \cdots, n-1\} $， $ i=1, 2, \ldots, n $； ②对于 $ 1\leq i<j\leq n $，均有 $ x_{i}\neq x_{j} $。则称 $ \alpha=(x_{1},x_{2},\cdots,x_{n}) $具 |  / needs_review |   |
| 高一-物理-26高一期中物理 | 1 | answer_sheet | promote_to_judge | clear_complete | D | D | correct / graded | answer_key 0.98 |
| 高一-物理-26高一期中物理 | 3 | answer_sheet | promote_to_judge | clear_complete | D | D | correct / graded | answer_key 0.98 |
| 高一-物理-26高一期中物理 | 4 | answer_sheet | promote_to_judge | clear_complete | A | A | correct / graded | answer_key 0.98 |
| 高一-物理-26高一期中物理 | 5 | answer_sheet | promote_to_judge | clear_complete | B | B | correct / graded | answer_key 0.98 |
| 高一-物理-26高一期中物理 | 8 | answer_sheet | promote_to_judge | clear_complete | C | C | correct / graded | answer_key 0.98 |
| 高一-物理-26高一期中物理 | 9 | answer_sheet | promote_to_judge | clear_complete | C | C | correct / graded | answer_key 0.98 |
| 高一-物理-26高一期中物理 | 17 | answer_sheet | keep_needs_review | long_incomplete | $$ T\sin\theta=G_{2}求=m g=15N=T\times0. $$ $$ x=\frac{F弹}{K}=\frac{20N}{200N/m}=0.1m. $$ $$ \therefore T=\frac{15}{0.6}=25N. $$ ∴弹簧伸长  $ 0.1 \, m $. $$ F_{弹}=T\cos\theta=25\times0.8=20N $$ (2)  $ F_{正}=F_{支}=G+T\sin\thet | $$ T\sin\theta=G_{2}求=m g=15N=T\times0. $$ $$ x=\frac{F弹}{K}=\frac{20N}{200N/m}=0.1m. $$ $$ \therefore T=\frac{15}{0.6}=25N. $$ ∴弹簧伸长  $ 0.1 \, m $. $$ F_{弹}=T\cos\theta=25\times0.8=20N $$ (2)  $ F_{正}=F_{支}=G+T\sin\thet |  / needs_review |   |
| 高一-物理-26高一期中物理 | 19 | answer_sheet | keep_needs_review | long_incomplete | (1) a.  $ H=1280=\frac{1}{2}gt^{2}=\frac{1}{2}\times10\times t^{2}\cdot t^{2}=256.t=16s $ $$ V_{0}=g t=10\times16=160m/s $$ b.  $ F_{合}=G-f=G-\beta r^{2}v^{2}=G-\beta(r_{0}-kt)^{2}\times v^{2} $ 假设有一段时间匀速运动，则此时水滴受力为 0. $ | (1) a.  $ H=1280=\frac{1}{2}gt^{2}=\frac{1}{2}\times10\times t^{2}\cdot t^{2}=256.t=16s $ $$ V_{0}=g t=10\times16=160m/s $$ b.  $ F_{合}=G-f=G-\beta r^{2}v^{2}=G-\beta(r_{0}-kt)^{2}\times v^{2} $ 假设有一段时间匀速运动，则此时水滴受力为 0. $ |  / needs_review |   |
| 高一-物理-26高一期中物理 | 20 | answer_sheet | keep_needs_review | long_incomplete | (1) $$ F a=T\sin\theta=\frac{m g}{\cos\theta}\cdot\sin\theta=m g\tan\theta=m g\times\frac{r}{h} $$ $$ T\cos\theta=m g $$ 受力图作图区 (2) a. 6m/s b.16m/s C. 西南风 (3) 不正确 | (1) $$ F a=T\sin\theta=\frac{m g}{\cos\theta}\cdot\sin\theta=m g\tan\theta=m g\times\frac{r}{h} $$ $$ T\cos\theta=m g $$ 受力图作图区 (2) a. 6m/s b.16m/s C. 西南风 (3) 不正确 |  / needs_review |   |
| 高一-生物-26高一期中生物 | 29 | answer_sheet | promote_to_judge | clear_complete | B | B | incorrect / graded | answer_key 0.98 |
| 高一-生物-26高一期中生物 | 30 | answer_sheet | promote_to_judge | clear_complete | B | B | correct / graded | answer_key 0.98 |
| 高一-生物-26高一期中生物 | 31 | answer_sheet | keep_needs_review | long_incomplete | （9分） （1）减小 增强 (2) 叶绿素 (3) ① B组正常生长，而C组组表现出白菌病 B组，A组均正常生长 对比A_{3}B幼苗生长发育状况发育状况相同且适宜条件下培育相同的一段时间，缺锌、镁培养液情况下幼苗生长A组幼苗正常生长，B组幼苗表现出白苗病。 | （9分） （1）减小 增强 (2) 叶绿素 (3) ① B组正常生长，而C组组表现出白菌病 B组，A组均正常生长 对比A_{3}B幼苗生长发育状况发育状况相同且适宜条件下培育相同的一段时间，缺锌、镁培养液情况下幼苗生长A组幼苗正常生长，B组幼苗表现出白苗病。 |  / needs_review |   |
| 高一-生物-26高一期中生物 | 32 | answer_sheet | keep_needs_review | long_incomplete | （15分） (1) C. ☑ N ___ (2) 果糖 糖原 蔗糖 淀粉 葡萄糖 (3) 核苷酸. (4) 细胞质蛋白质. (5) 蓝 C a 振荡均匀 紫色砖红色沉淀 颜色较深沉淀较多 (6) 蛋白质 糖类 | （15分） (1) C. ☑ N ___ (2) 果糖 糖原 蔗糖 淀粉 葡萄糖 (3) 核苷酸. (4) 细胞质蛋白质. (5) 蓝 C a 振荡均匀 紫色砖红色沉淀 颜色较深沉淀较多 (6) 蛋白质 糖类 |  / needs_review |   |
| 高一-生物-26高一期中生物 | 33 | answer_sheet | keep_needs_review | long_incomplete | （8分） (1) 脱水缩合 (2) (3) Ac (4) 蛋白质的结构是由氨基酸序列精确编码的 | （8分） (1) 脱水缩合 (2) (3) Ac (4) 蛋白质的结构是由氨基酸序列精确编码的 |  / needs_review |   |
| 高一-生物-26高一期中生物 | 35 | answer_sheet | keep_needs_review | long_incomplete | （8分） (1) 纤维素和果胶 保护和支持 (2) 叶绿体.液泡.细胞壁 细胞质 胞间连 (3) [⑤] 线粒体 ✓ 有氧呼吸主要场所 ☐ ☐ ☐ | （8分） (1) 纤维素和果胶 保护和支持 (2) 叶绿体.液泡.细胞壁 细胞质 胞间连 (3) [⑤] 线粒体 ✓ 有氧呼吸主要场所 ☐ ☐ ☐ |  / needs_review |   |


# P2 新增恢复的 42 条 missing 作答

| paper | q | 来源 | 恢复答案 | 结果/状态 | Judge | 错题状态 |
|---|---:|---|---|---|---|---|
| 高一-化学-氧化还原反应方程式书写 | 1 | redox_stem_coefficients | 1,14,2,2,7,3 | correct / graded | answer_key |  |
| 高一-化学-氧化还原反应方程式书写 | 5 | redox_stem_coefficients | 1,4,1,4,2 | correct / graded | answer_key |  |
| 高一-化学-氧化还原反应方程式书写 | 6 | redox_stem_coefficients | 3,6,2,1,3 | correct / graded | answer_key |  |
| 高一-化学-氧化还原反应方程式书写 | 7 | redox_stem_coefficients | 5,1,3,3,3,3 | correct / graded | answer_key |  |
| 高一-化学-氧化还原反应方程式书写 | 8 | redox_stem_coefficients | 2,5,3,1,5,2,8 |  / needs_review |  |  |
| 高一-化学-氧化还原反应方程式书写 | 9 | redox_stem_coefficients | 5,2,3,5,1,2,8 |  / needs_review |  |  |
| 高一-化学-氧化还原反应方程式书写 | 10 | redox_stem_coefficients | 3,22,6,10,3,8 | correct / graded | answer_key |  |
| 高一-化学-氧化还原反应方程式书写 | 13 | redox_stem_coefficients | 4,10,2,4,1,5 | correct / graded | answer_key |  |
| 高一-化学-氧化还原反应方程式书写 | 14 | redox_stem_coefficients | 1,4,1,1,1,2 | correct / graded | answer_key |  |
| 高一-化学-离子方程式练习 | 5 | withdrawn_official_ocr | $ \mathrm{Cu(OH)_{2} + 2H^{+} = Cu^{2+} + 2H_{2}O} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 6 | withdrawn_official_ocr | $ \mathrm{Fe}_{2}\mathrm{O}_{3} + 6\mathrm{H}^{+} = 2\mathrm{Fe}^{3+} + 3\mathrm{H}_{2}\mathrm{O} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 7 | withdrawn_official_ocr | $ Ca^{2+} + 2OH^{-} + CO_{2} = CaCO_{3}\downarrow + H_{2}O $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 8 | withdrawn_official_ocr | $ \mathrm{CH}_{3}\mathrm{COO}^{-}+\mathrm{H}^{+}=\mathrm{CH}_{3}\mathrm{COOH} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 9 | withdrawn_official_ocr | $ \mathrm{Mg} + 2\mathrm{H}^{+} = \mathrm{Mg}^{2+} + \mathrm{H}_{2}\uparrow $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 10 | withdrawn_official_ocr | $ Cu + 2Ag^{+} = Cu^{2+} + 2Ag $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 11 | withdrawn_official_ocr | $ \mathrm{HCO}_{3}^{-}+\mathrm{H}^{+}=\mathrm{H}_{2}\mathrm{O}+\mathrm{CO}_{2}\uparrow $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 12 | withdrawn_official_ocr | $ \mathrm{Mg(OH)}_{2} + 2\mathrm{H}^{+} = \mathrm{Mg}^{2+} + 2\mathrm{H}_{2}\mathrm{O} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 13 | withdrawn_official_ocr | $ \mathrm{OH}^{-} + \mathrm{CO}_{2} = \mathrm{HCO}_{3}^{-} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 14 | withdrawn_official_ocr | $ \mathrm{HCO}_{3}^{-} + \mathrm{H}^{+} = \mathrm{CO}_{2}\uparrow + \mathrm{H}_{2}\mathrm{O} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 15 | withdrawn_official_ocr | $ \mathrm{SO}_{4}^{2-} + \mathrm{Ba}^{2+} = \mathrm{BaSO}_{4} \downarrow $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 16 | withdrawn_official_ocr | $ 2HCO_{3}^{-} + Ca^{2+} + 2OH^{-} = CaCO_{3}\downarrow + CO_{3}^{2-} $ | incorrect / graded | llm_solution | active |
| 高一-化学-离子方程式练习 | 17 | withdrawn_official_ocr | ans#1. $ \mathrm{Fe} + \mathrm{Cu}^{2+} = \mathrm{Fe}^{2+} + \mathrm{Cu} $ ans#2. $ \mathrm{Fe} + \mathrm{CuSO}_{4} = \mathrm{FeSO}_{4} + \mathrm{Cu} $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 18 | withdrawn_official_ocr | ans#1. $ 2H^{+} + SO_{4}^{2-} + Ba^{2+} + 2OH^{-} = BaSO_{4}\downarrow + 2H_{2}O $ ans#2. $ H_{2}SO_{4} + Ba(OH)_{2} = BaSO_{4} + 2H_{2}O $ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 19 | withdrawn_official_ocr | $ \mathrm{CH}_{3}\mathrm{COOH}+\mathrm{NaOH}\xlongequal\ \mathrm{CH}_{3}\mathrm{COONa}+\mathrm{H}_{2}\mathrm{O} $ | incorrect / graded | llm_solution | active |
| 高一-化学-离子方程式练习 | 20 | withdrawn_official_ocr | ans#1. $ Fe^{3+}+3OH^{-}=Fe(OH)_{3}\downarrow $ ans#2. $$ F e C l_{3}+3K O H=F e(O H)_{3}\downarrow+3K C l $$ | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 21 | withdrawn_official_ocr | ans#1. $ \mathrm{CaCO}_{3} + 2\mathrm{H}^{+} = \mathrm{Ca}^{2+} + \mathrm{CO}_{2}\uparrow + \mathrm{H}_{2}\mathrm{O} $ ans#2. $ \mathrm{CaCO}_{3} + 2\mathrm{HCl} = \mathrm{CaCl}_{2} + \mathrm{CO}_{2} + \mathrm{H}_{2}\mat | correct / graded | llm_solution |  |
| 高一-化学-离子方程式练习 | 22 | withdrawn_official_ocr | ans#1. $ NH_{3}\cdot H_{2}O + H^{+} = NH_{4}^{+} + H_{2}O $ ans#2. $ NH_{3}\cdot H_{2}O + H_{2}SO_{4} \rightleftharpoons NH_{4}^{+} $ | incorrect / graded | llm_solution | active |
| 高一-化学-离子方程式练习 | 23 | withdrawn_official_ocr | ans#1. $ HCO_{3}^{-} + OH^{-} = H_{2}O + CO_{3}^{2-} $ ans#2. $ NaHCO_{3} + NaOH $ | incorrect / graded | llm_solution | active |
| 高一-化学-离子方程式练习 | 24 | withdrawn_official_ocr | ans#1. $ Ba^{2+} + OH^{-} + HCO_{3}^{-} = BaCO_{3}\downarrow + H_{2}O $ ans#2. $ Na_{2}CO_{3} + Ba(OH)_{2} = NaOH + BaCO_{3} $ | incorrect / graded | llm_solution | active |
| 高一-数学-25高一期中数学 | 21 | clear_choice_or_short_mark | C | incorrect / graded | llm_solution | active |
| 高一-数学-25高一期中数学 | 23 | withdrawn_official_ocr | \left[1, \sqrt{2}\right] | incorrect / graded | llm_solution | active |
| 高一-数学-25高一期中数学 | 24 | withdrawn_official_ocr | （1）. \left[\frac{1-\sqrt{5}}{2},\frac{1+\sqrt{5}}{2}\right] |  / needs_review | llm_solution |  |
| 高一-数学-九月数学统练 | 9 | clear_choice_or_short_mark | B | correct / graded | llm_solution |  |
| 高一-数学-九月数学统练 | 10 | clear_choice_or_short_mark | C | correct / graded | llm_solution |  |
| 高一-数学-九月数学统练 | 15 | clear_choice_or_short_mark | ① | incorrect / graded | llm_solution | active |
| 高一-物理-1124传送带专题 | 11 | withdrawn_official_ocr | D |  / needs_review | integrity_remediation_02_p2 |  |
| 高一-物理-1130周末作业连接体与临界 | 31 | withdrawn_official_ocr | (1). \therefore y_{1}=\frac{a_{1}}{9}=0.1\therefore y_{2}=0.2 (2). t_{总}=t+t^{\prime}=8.25s (3). 18 |  / needs_review |  |  |
| 高一-物理-匀变速补充例题 | 1 | withdrawn_official_ocr | （1）. h=10\times15+\frac{1}{2}\times10\times15=1275m （2）. h_{0}=\frac{1}{2}g t_{0}^{2}=\frac{1}{2}\times10\times1=5m （2）. t=15 （3）. V_{0.5}=10-10\times0.5=5m/s=V_{1.5} （3）. x_{0.5}=10\times0.5-\frac{1}{2}\times0.5^{2}\tim |  / needs_review |  |  |
| 高一-物理-实验-探究弹簧弹力与形变量的关系 | 4 | withdrawn_official_ocr | 任务1. [图片答案] 任务2. F(x)=2.5x 任务3. 斜率k：弹簧劲度系数。横截距、理想情表示弹簧产生单位伸长。若不为0则表示弹簧所需的弹力。达到定值弹簧纵截距：理想情况为0。伸长。若不为0则表示弹力为0时弹簧已有伸长。 |  / needs_review |  |  |
| 高一-物理-牛顿定律周末练习 | 18 | clear_choice_or_short_mark | C | correct / graded | answer_key |  |
| 高一-物理-牛顿定律周末练习 | 24 | clear_choice_or_short_mark | D | correct / graded | llm_solution |  |
| 高一-物理-牛顿定律周末练习 | 34 | clear_choice_or_short_mark | BC | correct / graded | llm_solution |  |

