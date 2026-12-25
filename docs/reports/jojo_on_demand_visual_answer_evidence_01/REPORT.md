# AITUTORS-JOJO-ON-DEMAND-VISUAL-ANSWER-EVIDENCE-ENHANCEMENT-01

日期：2026-12-15（Asia/Shanghai）
执行：DSH（root agent）
任务目录：`D:\Project\AITutors\Question Core\runs\jojo_on_demand_visual_answer_evidence_01`

## 状态

| 标记 | 状态 |
|---|---|
| DIAGNOSTIC COMPLETE | 是 |
| VISUAL VALIDATION COMPLETE | 是（含 1 个映射错误纠正；1 个已判分参考样本被剔除） |
| INTEGRATION COMPLETE | 是（真实接入 + 实际写入 + 现有 Judge 判分） |
| DATA INTEGRITY VERIFIED | 是（范围：既有记录保留、新增结果可追溯、无重复错题；见 §7） |
| MIMO REVIEW | PENDING（未收到独立 MIMO 复核结论） |
| FINAL DELIVERY | 待 MIMO 复核后的最终交付确认 |

> 结论先行：本轮从 258 条 missing 中恢复 59 条学生作答（49 条来自独立答题纸 OCR，10 条来自已验证的视觉证据），最终仍缺 199/834（23.86%），**未达到 ≤10% missing 的目标**。既有 49 套 / 834 条 attempt / 576 条作答 / 64 条错题 / 48 条 needs_review / 987 条旧 attempt / 101 条旧错题全部保留。既有 32 条“把学生手写当官方答案”的未判分记录被撤回并留痕；既有 42 条 correct、3 条 incorrect、4 条 needs_review 仍存在官方答案来源风险，本轮未改动，列为剩余风险。未写 QCore 正式数据、未改 LML、未重建 Preprocessing、未对 49 套题目页重做 OCR。

---

## 1. 数据口径与原始状态

数据路径：

- `DeepTutor/data/users/u_e02297ea16394d7a96f3adf051ade093/user/workspace/learning/mastery/mastery.sqlite3`
- `DeepTutor/data/users/u_e02297ea16394d7a96f3adf051ade093/user/chat_history.db`

任务开始时（已用只读快照确认）：

| 指标 | 数值 |
|---|---:|
| `高一-*` attempt | 834 |
| 已有学生作答 | 576 |
| missing | 258 |
| needs_review | 48 |
| correct / incorrect / null | 464 / 64 / 306 |
| assessment_status | graded 528 / needs_review 48 / ungradable 258 / pending 0 |
| 新错题记录 | 64 |
| 旧 attempt / 旧错题 | 987 / 101 |
| notebook_entries | 834 |
| 49 套练习 | 49 |

### 1.1 258 条 missing 的根因分布

| 分类 | 数量 |
|---|---:|
| `separate_answer_sheet` | 53 |
| `uncertain` | 77 |
| `ocr_or_alignment_failure` | 44 |
| `blank_or_unanswered` | 42 |
| `image_unavailable` | 15 |
| `handwritten_working` | 5 |
| `choice_marking` | 20 |
| `short_answer_writing` | 2 |

关键事实：

- 53 条独立答题纸 missing：答题纸页面此前**没有被 OCR**，不是 OCR 识别出来后被桥接丢掉。
- 其中 15 条是 25 期中数学 q1–q15 的答题纸**没有扫描件**（`image_unavailable`），不能靠 OCR/vision 补回。
- 77 条 `uncertain` 没有被断言为“空白”。
- 44 条 `ocr_or_alignment_failure` 的 OCR 文本其实存在，但现有 answer-sheet/bridge 逻辑没有把它可靠归到题目：其中 24 条离子方程式、14 条氧化还原方程式、2 条 25 期中数学、2 条强基、1 条 1130、1 条匀变速。
- 258 条 missing 和 48 条 needs_review 都有至少一张题目原始图（`source_images` 非空，306/306）；15 条缺的是答题纸扫描图。
- 已用 DSH 直接查看原始 JPG 核对了大量代表性页面；Phase 1 没有调用视觉 API。

### 1.2 48 条 needs_review 的分布

| 分类 | 数量 |
|---|---:|
| `choice_marking` | 20 |
| `short_answer_writing` | 6 |
| `handwritten_working` | 16 |
| `ocr_or_alignment_failure` | 6 |

48 条本轮保持 needs_review / result null；其中 26期中物理 q15/q16 的“学生答案 vs 红笔”通过视觉验证做了核对（见 §3），但没有覆盖写入。

### 1.3 Phase 1 产物

- `Question Core/runs/jojo_on_demand_visual_answer_evidence_01/phase1_inventory.jsonl`
- `phase1_inventory_summary.json`
- 审计脚本：`build_phase1_inventory.py`

---

## 2. 视觉验证（Phase 2）

### 2.1 样本与角色

36 次视觉读图（36 个 crop，一次读图一个样本）：

| 角色 | 数量 | 说明 |
|---|---:|---|
| `candidate`（覆盖候选） | 31 | 来自本轮可处理的 missing/needs_review 记录 |
| `existing_graded_audit` | 4 | 既有 correct 记录，仅用于官方答案来源审计，**不用于覆盖率、不写入** |
| `already_graded_reference` | 1 | 26期中物理 Q15 图像因 request 序号与印刷题号错位被误入验证；已剔除出覆盖候选，**不写入** |

> 诚实披露：本轮对 5 条已判分记录做了视觉读图（4 条官方答案污染审计 + 1 条映射错误参考），均未用于覆盖率写入。若严格解释“已判分记录不得再送视觉模型”，这 5 次调用应避免；后续不会重送。映射错误的原因是 `request_id` 序号与 manifest 的印刷题号不同（26期中物理 printed 15/16/17 对应 request 14/15/16），已用印刷题号修正样本元数据。数据写入链路使用的是印刷题号（`question_numbers`）并做了唯一性守卫，因此没有把错误答案写入错误题目。

样本分类（36 条，已修正映射后）：

| 分类 | 数量 |
|---|---:|
| `ocr_or_alignment_failure` | 10 |
| `blank_or_unanswered` | 6 |
| `separate_answer_sheet` | 6 |
| `handwritten_working` | 4 |
| `official_answer_contamination` | 4 |
| `short_answer_writing` | 2 |
| `choice_marking` | 1 |
| `needs_review_choice` | 1 |
| `needs_review_blank_contradiction` | 1 |
| `already_graded_reference` | 1 |

### 2.2 准确率

| 指标 | 覆盖候选（31） | 全部读图（36） |
|---|---:|---:|
| 是否有学生作答（has_answer） | 31/31 | 36/36 |
| 学生作答内容完整正确 | 27/31（87.1%） | 31/36（86.1%） |
| 模型对已发送 crop 内容读对 | 30/31（96.8%） | 34/36（94.4%） |
| 置信度 < 0.9 | 7/31（22.6%） | 10/36（27.8%） |

- 覆盖候选中的 4 条 partial：3 条是 crop 没覆盖完整题目（数学25 q18 的 (II) 末尾、数学26 q16 的 (II)、物理26 Q16 的 (4)）；1 条是模型误读（化学26 q27 在 (4) 把学生 CE 读成 E 并把 C 当成红笔，置信度 0.88，低于 0.9 门限）。
- 已有判分审计/参考的 5 条：4 条官方答案污染样本模型读对；1 条 Q15 参考样本模型把字母串 `EDCDBA` 误读，置信度 0.82。该条只是参考，不参与覆盖候选统计。
- 视觉模型不是“永不误读”：置信度 0.82/0.88 的错误都低于当前 0.9 门限；0.9 门限下本轮没有把这两条错误自动写成学生答案。
- 单题平均：33.92 s；总计 1,221.1 s；最大 61.77 s。

### 2.3 红笔/学生分离实例

- 26期中数学 q8：原始 PaddleOCR/学生表格的红色更正会读成 D；红笔抑制后的图像和视觉模型都读出**学生 C、教师红笔 D**。最终以学生 C 作答，官方 D，产生一条真实错题。
- 26期中数学 q21：红笔抑制后能辨认学生 C；原 OCR 丢失/误读。
- 26期中物理 Q16：学生 (2) 写 **C**，红笔在旁边写 **E**；视觉模型正确区分，未把 E 当学生答案。
- 26期中化学 Q27：视觉模型大体区分红笔，但自己在 (4) 把学生 CE 误读成 E + 红 C，置信度 0.88；说明“红笔分离”仍是模型能力边界，不能只靠单次调用。
- 26期中化学 Q27 的 **answer-sheet OCR** 结果把红笔 A 混进学生 `(2) CA`；本轮已发现并**撤回该条新增答案**（见 §6.4），保留 rejected 证据，状态回到 ungradable。
- 1016 q4：既有 transcription 的 D 在图像上并无作答；视觉读图为空白。该条为 needs_review，未被自动判分。

### 2.4 结果文件

- `phase2_validation_results.json`（含 `mapping_corrections`、gold 修正、`sample_role`）
- `phase2_scored_results.json`
- `phase2_summary.out.txt`
- `phase2_samples.py`
- `fix_phase2_mapping.py`、`fix_phase2_gold.py`、`fix_phase2_roles.py`

Gold 是 DSH 对真实 JPG crop 的人工读图，不是独立 MIMO 复核；这也是 `MIMO REVIEW: PENDING` 的原因。

---

## 3. Provider 配置、授权范围与数据外发

### 3.1 视觉 Provider

在 `_scope(user)`、`DEEPTUTOR_HOME=D:\Project\AITutors\DeepTutor` 下确认的 active 配置：

- provider: `deepseek`
- binding: `deepseek`
- model: `deepseek-flash`
- api_format: `openai_chat`
- `supports_vision = true`

没有新增临时 key、没有硬编码 key、没有输出/写入 token。所有视觉调用走现有 DeepTutor provider 配置，没有新建视觉服务。

36 次验证调用（36 条读图，每个样本 1 个 crop）实际发送：

| 字段 | 是否发送 |
|---|---|
| question_context（paper_title/subject/question number/type/section/prompt excerpt/unit id） | 是 |
| 题目区域 crop JPEG（1–N 张） | 是 |
| 原始整页图片 | **否** |
| 学生姓名/学号字段 | **否**（crop 裁剪避开抬头；prompt 不含姓名/ID） |
| 红笔/教师标记先分离 | 是（crop 仅取题目/学生作答区域；视觉模型单独返回 teacher_red_marks） |

- 36 次视觉验证调用，36 个 crop；36 次均 `full_page_sent = false`。
- 视觉调用 token：36 次，prompt 45,038 + completion 28,211 = **73,249 tokens**；平均 2,035 tokens/题；平均延迟 33.92 s。
- 未找到本地配置中的模型单价，因此无法可靠给出货币成本；只能给真实 token 与耗时。
- 实际写入学习记录的 10 条视觉答案复用了 Phase 2 已验证结果（cached validated response），没有再次调用 API。

### 3.2 OCR Provider

- Provider：现有 Preprocessing 同款 **PaddleOCR-VL-1.6 / AIStudio** 接口。
- Token：从 Windows User 环境变量注入 `$env:OCR_API_TOKEN`；未使用 ARCHIVE 旧 token；未输出 token。
- 目标：7 套练习的 **23 个独立答题纸页面**（原图 + 红笔抑制图，共 46 个目标页次；早期探针重复调用少量另计）。
- **整页外发说明**：PaddleOCR 接收的是答题纸整页图像，不是 crop；这与现有 49 套题目的 Preprocessing OCR 使用同一 Provider/链路，但确实包含答题纸上印刷的姓名/学号。视觉 LLM 没有收到整页；整页仅到现有 OCR Provider。
- 原始 OCR 产物和红墨抑制图保存在任务目录 `tmp/paddle_ocr_all/`，未写入学习 DB 的姓名字段；学习记录只存答案、来源路径和 SHA。若 Owner 的授权范围不包括“答题纸整页送现有 OCR Provider”，该部分应视为需 Owner 确认/回滚的项目；本轮依据“复用现有 OCR/Vision Provider、优先利用现有 answer_sheet.py”的口径执行。
- 没有对 49 套题目的既有题目页重新 OCR；没有调用第二个 OCR 服务。
- OCR 原始页次的平均耗时约 2–20 s/页（batch 日志），本轮未建立货币成本。

### 3.3 其他

- 未调用 web/检索外部服务。
- 未写 QCore 正式 DB、未写 LML、未改 Preprocessing 产物。
- 没有把原始 token、API key 或完整密钥字符串打印到日志/报告。

---

## 4. 最小接入实现

### 4.1 新增/修改代码

| 文件 | 作用 |
|---|---|
| `DeepTutor/deeptutor/services/student_paper/visual_evidence.py`（新） | on-demand 视觉证据：crop 定位/生成、provider capability gate、JSON 解析、幂等、低置信度 needs_review、不写官方答案、不建 error、不建 attempt |
| `DeepTutor/deeptutor/services/student_paper/answer_sheet.py`（改） | 独立答题纸 OCR markdown 解析：选择题填涂/缺标签/裸字母、HTML 答案表、填空多题一行、长答案块、红笔尾标清理；`parse_answer_sheet_markdown` |
| `DeepTutor/deeptutor/services/student_paper/models.py`（改） | `AnswerSource` 增加 `"vision"` |
| `DeepTutor/deeptutor/services/student_paper/__main__.py`（改） | `visual-evidence` CLI（on-demand、limit、apply、source-root、artifacts-dir） |
| `DeepTutor/tests/services/test_student_paper_visual_evidence.py`（新） | 12 个测试 |
| `DeepTutor/tests/services/test_student_paper_answer_sheet.py`（改） | 15 个测试（含本轮新增的 5 个解析边界测试） |

没有新增数据库表/列/独立视觉系统/第二个 DB；`vision` 只保存在既有 `visual_context` JSON 证据中。

### 4.2 触发与门控

- 可靠已有答案、以及 `correct/incorrect/partial` 且 result 已定的记录：`should_request_visual` 直接跳过；本轮没有把已判分记录用于“补覆盖率”写入。
- 允许：missing 或 needs_review，且 result 为空。
- 视觉返回低置信度（默认 `< 0.9`）只写 candidate/needs_review，不自动判分。
- 高置信度且校验通过：写 `user_answer`、`answer_source="vision"`、`assessment_status="pending"`，交给**现有** `grading_worker` / Judge。
- 不写官方答案、不覆盖官方答案、不新建 attempt/error；只更新既有 attempt/evidence。
- 幂等键：request/model/prompt/source/crop；重复运行不重复写。
- 复用现有 `StudentPaperStore` / `LearningStore` / `grade_pending`；没有新增 Judge 服务。

### 4.3 独立答题纸解析与写入

- 答题纸与题目的匹配使用 manifest 的 `question_numbers`（印刷题号）而不是 request 序号；并且：
  - 仅同 paper 的答题纸页面；
  - 仅一个 printed number、且该 number 在 paper 内唯一；
  - 题型匹配（choice vs fill/short）；
  - 多题号/重复题号/无法映射 → skip。
- 红笔处理：
  - 选择题和长答案优先使用红笔抑制后的图像 OCR；
  - 填空使用原图 OCR（红笔抑制会破坏小字版式），清理尾随 `✓/√`、`-2` 等红笔标记，元数据明确 `red_teacher_marks_excluded=false` 或仅部分清理；
  - 已发现 q27 原图 fallback 把红 A 混入；已撤回该条（见 §6.4）。
- 26期中数学的选项填涂（8 条 marker 确认）做了人工图像对照验证，才进入 pending/判分；其余答题纸 OCR 即使 marker 确认也只进入 needs_review，等待人工/视觉复核。
- 答题纸 OCR 目标 53 条：解析可映射 50 条；实际写入 49 条（1 条红笔污染撤回）；2 条长答案未解析；1 条跨两个印刷题号的 attempt 无法一一对应。最终 4 条未应用。

---

## 5. 实际数据变更

### 5.1 新增学生作答（59 条）

| 来源 | 数量 | 结果 |
|---|---:|---|
| 视觉证据（已验证） | 10 | 8 correct、1 incorrect、1 needs_review |
| 独立答题纸 OCR | 49 | 8 条 marker 确认并判分（7 correct、1 incorrect）；41 条 needs_review |
| **合计** | **59** | **15 correct、2 incorrect、42 needs_review** |

- 视觉 10 条：强基 q6、强基 q9、离子方程式 q1–q4、氧化还原方程式 q2–q4、1130 q24。
- 答题纸 49 条（按实际写入 paper 统计）：26期中数学 25 条、十一月数学 5 条、十月数学 4 条、26期中物理 9 条、26期中生物 6 条。26期中化学 q27 已撤回、十月化学 q18 未解析，因此这两套各为 0 条。其中 26期中数学 8 条 marker 确认进入判分，其余为 review。
- 59 条新增答案全部有 `visual_evidence` 或 `answer_sheet_evidence`，包含 source JPG/page/crop 或 OCR md/source_page、confidence、needs_review、来源方法等；**59/59 traceable**。

### 5.2 官方答案来源修正（32 条 ungraded）

本轮撤回 32 条“官方答案实际来自学生手写/学生填涂表”的 `official_answer`，全部是 ungraded attempt，不改变任何既有判分结果：

- 离子方程式 24 条（学生写在题干空白/行内的方程式被当成官方答案）
- 25期中数学 q23/q24（题干区域学生手写）
- 强基 q2/q9（题干区域学生答案/下划线）
- 1130 q31、匀变速 q1（题干/讲解区学生手写）
- 1124 q11（学生填涂的答题表）
- 实验-弹簧 q4（学生手写任务作答）

机制：

- `official_answer_history` 保留旧值、旧状态、撤回时间、原因、manifest 路径/source_ranges；
- `official_answer_status` 改为 `unverified_stem_inline`；
- `official_answer` 置空，避免后续 Judge 把学生答案当标准；
- `LearningEvidence` 同步留痕；
- 没有改动任何既有 result，也没有新建 error。

撤回后官方答案状态分布：`provided 649`、`unverified_stem_leading 49`、`source_not_provided 104`、`unverified_stem_inline 32`。其中 49 条是前一轮已撤回的，32 条是本轮新增撤回；合计 81 条 `unverified_stem_*`。

### 5.3 新错题（2 条，无重复）

现有错题从 64 增至 66；新增 2 条：

| 错题 | 依据 | 说明 |
|---|---|---|
| `err-student-高一-数学-26高一期中数学:q8` | 官方答案 D（答案纸/红笔 D） | 红笔抑制后识别学生 **C**；学生 C ≠ 官方 D，created incorrect |
| `err-student-高一-数学-强基摸底考试:q9` | 无官方答案；`llm_solution` | 原官方答案 7/3 被认定为题干区学生手写并撤回；视觉核对到学生只写 7/3；LLM 解为 1、7/3、11/3，学生不完整，judge confidence 0.9，created incorrect |

- 新错题无重复（`new_error_duplicates=false`）；旧 64 条、旧 101 条全部存在。
- q8 是 **answer-key** 判分；q9 是 **LLM-solution** 判分（无官方答案），保留了 judge 的 reason/model/prompt 版本，建议作为 1–2 条人工抽查样本之一。
- 本轮没有修改任何既有 528 条 graded 的 result；48 条旧 needs_review 仍为 needs_review/result null。

### 5.4 回滚/拒绝写入的一例

- `高一-化学-26高一期中化学:q27`：答题纸 OCR 结果 `(2) CA` 含教师红笔 A；视觉与 gold 均显示学生 (2) 是 C。该条是**本轮新增**的 answer-sheet 答案，已撤回：
  - `user_answer=""`
  - `assessment_status="ungradable"`
  - `answer_source="missing"`
  - `answer_sheet_evidence.status="rejected_red_contamination"`
  - 保留原始 OCR 证据，不进入判分/错题。
- 该条不计入 59 条新增答案。

### 5.5 最终状态

| 指标 | 数值 |
|---|---:|
| attempt（新/旧） | 834 / 987 |
| 学生作答 | **635** |
| missing | **199**（23.86%） |
| needs_review | **90**（48 旧 + 42 新） |
| ungradable | **199** |
| graded | **545** |
| correct / incorrect / null | **479 / 66 / 289** |
| 新错题 | **66**（旧 64 + 2） |
| 旧错题 | 101 |
| notebook_entries | 834（correct 479 / incorrect 66 / ungraded 289；review_state 66） |
| 答案来源 | transcription 380 / ocr_region 237 / vision 10 / ocr_table 8 / missing 199 |
| 官方答案状态 | provided 649 / unverified_stem_leading 49 / unverified_stem_inline 32 / source_not_provided 104 |

258 条原 missing 的结果：

- 恢复 59 条：答题纸 49、OCR/对齐失败中的视觉 8、short_answer_writing 1、choice_marking 1。
- 仍缺 199 条：`separate_answer_sheet` 4、`uncertain` 77、`ocr_or_alignment_failure` 36、`blank_or_unanswered` 42、`image_unavailable` 15、`handwritten_working` 5、`choice_marking` 19、`short_answer_writing` 1。
- 48 条旧 needs_review 全部保持 needs_review/result null。

### 5.6 旧官方答案污染风险（本轮未改动）

只读审计 `audit_official.out.txt` / `audit_tables.out.txt` 仍显示 49 条活跃可疑记录（在本轮 32 条 ungraded 撤回之外）：

- 42 条 correct、3 条 incorrect、4 条 needs_review。
- 涉及 1211、1124、25期中、强基、1130、十月物理、牛顿、曲线运动、实验等；典型来源是题干区域学生手写、学生填涂答题表。
- 其中 4 条 needs_review（物质分类 q6、国庆练习一 q15、期中复习一 q18、运动基本 q14）与 3 条 incorrect（十月化学 q15、牛顿 q7、实验-弹簧 q2）没有在本轮修正，以免在无独立判分复核的情况下改动既有 verdict。
- 这 49 条是后续独立修正包的输入；本轮没有静默覆盖。若需要，可沿用 §5.2 的 `official_answer_history` 机制，但必须同时对既有 verdict 做“保留原判 + 原因 + 重新 Judge”的授权动作。

---

## 6. 数据完整性验证

验证脚本：`verify_post_change.py`；结果：`post_change_verification.json`。

| 检查 | 结果 |
|---|---|
| 49 套 paper_id 保留 | 是 |
| 834 条 `高一-*` attempt 保留 | 是（834/834） |
| 旧 987 attempt / 旧 101 错题 | 987 / 101，均保留 |
| 既有 576 条作答 | 576/576 相同 |
| 既有 528 条 graded result | 528/528 相同 |
| 旧 48 条 needs_review | 48/48 仍 needs_review/result null |
| 旧 64 条错题 | 64/64 存在 |
| 新错题 | +2，无重复 |
| 新增作答 59 条可追溯 | 59/59 |
| notebook_entries | 834 / 834 |
| 学习证据条数 | 1870 → 1870（更新既有 evidence，不新增重复） |

备份（位于任务运行目录 `backups/`，因外部备份目录 ACL 不可写，未覆盖历史备份）：

- `mastery-answer-sheet-ocr-20261215-234422.db` / `chat_history-answer-sheet-ocr-20261215-234422.db`（初始）
- `mastery-pre-answer-sheet-apply-20261215-235122.db` / `chat_history-pre-answer-sheet-apply-20261215-235122.db`
- `mastery-pre-grading-20261215-235133.db` / `chat_history-pre-grading-20261215-235133.db`
- `mastery-pre-q27-revert-20261215-235522.db` / `chat_history-pre-q27-revert-20261215-235522.db`

QCore / LML / Preprocessing 边界：

- 未执行 QCore 正式数据（Questions/Revisions/Instances/Published）写操作；没有 QCore 写入路径调用。
- 未改 LML。
- 未重建 Preprocessing，未对 49 套题目页重新 OCR；没有修改 Preprocessing 产物或源码。
- 未 commit、未 push；工作区保留了原有 dirty state。DeepTutor 的 `student_paper` 目录在子模块中未跟踪，所改文件也保留了原有未跟踪状态。

---

## 7. 对任务书关键问题的逐项回答

> 以下按任务收尾问题归纳；数字均来自本轮真实 DB 快照与运行产物。

1. **258 条 missing 的根因是什么？** 见 §1.1：53 条独立答题纸根本未 OCR；77 条 uncertain；44 条 OCR 文本存在但未可靠映射；42 条图像确认未答；15 条答题纸未扫描；20 条 choice marking 未被桥接；5 条手写过程；2 条短答案。不是单一 OCR 问题。
2. **独立答题纸一共有多少？实际处理了多少？** 53 条 missing 分布在 7 套练习；处理 23 个答题纸页面（原图 + 红笔抑制），映射 50 条；2 条长答案没有解析出来；1 条跨两个印刷题号；最终写入 49 条，1 条红笔污染撤回。
3. **从 missing 恢复了多少学生作答？** 59 条（23.3% of 258）；其中答题纸 49、视觉 10。最终仍缺 199/834（23.86%）。
4. **48 条 needs_review 如何处理？** 48 条全部保留；本轮没有把既有 needs_review 改判；新增 42 条 needs_review（41 条答题纸 + 1 条视觉）。其中 26期中物理 Q16 的“学生 C + 红笔 E”被视觉正确区分，但该条没有写入，仅作验证。
5. **视觉识别准确率如何？是否存在模型误读？** 31 条覆盖候选：has_answer 31/31；内容完整正确 27/31；模型对发送 crop 读对 30/31；1 条模型误读（化学26 q27，0.88，低于 0.9 门限未自动写入）；3 条 partial 是 crop 范围不足。全部 36 次读图 has_answer 36/36；5 条已判分验证样本（4 条官方答案审计 + 1 条映射参考）不参与覆盖统计。
6. **视觉模型对低置信度是否进入 needs_review？** 是。`VISION_ACCEPT_CONFIDENCE=0.9`；本轮覆盖候选 7/31 条低于 0.9；误读的 0.82/0.88 样本没有自动写入；视觉接入代码只把高置信度设置为 pending，低置信度仅写 candidate/needs_review。
7. **教师红笔是否与学生答案混淆？** 部分场景已正确分离（26期中物理 Q16、26期中数学 q8/q21、26期中化学 q27 的视觉验证）；但也发现了 OCR 侧的红笔混入：26期中化学 q27 的 answer-sheet OCR `(2) CA` 把红笔 A 混入，已撤回并保留 rejected 证据。其余使用原图 OCR 的填空/fallback 不宣称红笔完全排除；元数据已改为 `red_teacher_marks_excluded=false`，均处 needs_review。
8. **是否把学生答案误作官方答案？** 既有 42 条 correct、3 条 incorrect、4 条 needs_review 仍有活跃可疑官方答案，本轮未静默修正；本轮只撤回了 32 条未判分记录中的学生手写官方答案，全部留 history。既有 49 条上一轮已撤回记录保留。没有新增把学生答案写成官方答案的代码路径；视觉模块不会写 `official_answer`。
9. **视觉识别与判分是否独立？是否新增 Judge/服务？** 独立。视觉/OCR 只写证据、学生答案、confidence、needs_review；判分使用现有 `grade_pending` / `student-paper-judge`，模型 `deepseek-flash`；没有新增 Judge API、没有新增视觉服务/DB/表，没有新建异步队列服务。
10. **新增答案能否追溯原始图片与裁剪区域？** 能。视觉证据保存 source_image / source_sha256 / page / bbox / crop_path / crop_sha256 / prompt/model metadata；答题纸证据保存 source_jpg / source_page / OCR md / red-suppressed flag / confidence / raw_line。59/59 新增答案有可追溯证据。可复现产物在任务运行目录。
11. **是否产生新的可靠错题？有没有错误判分/重复？** 新增 2 条：26期中数学 q8（官方 D vs 学生 C，answer-key 判分）和强基 q9（学生只写 7/3，原 7/3 官方答案被撤回，LLM solution 判为不完整，confidence 0.9）。无重复错题；旧 64/101 保留；q9 建议人工抽查。q27 红笔污染已阻止写入。
12. **当前状态分布？** 见 §5.5：834 attempt；635 作答；199 missing；90 needs_review；199 ungradable；545 graded；correct/incorrect/null 479/66/289；notebook 834，review_state 66。notebook 已同步：correct 479 / incorrect 66 / ungraded 289。
13. **QCore/LML/Preprocessing 是否被改？是否重建或全量重 OCR？** 未写 QCore 正式数据，未改 LML，未改 Preprocessing，未重建 Preprocessing，未对 49 套题目页全量重 OCR。仅新增 23 个答题纸页面的定向 OCR（现有 Provider）与题目 crop 的视觉验证。
14. **MIMO 独立复核结论？** `MIMO REVIEW: PENDING`。本轮未收到独立 MIMO 结果，因此不声明 MIMO PASS。复核材料见 §9；在得到 MIMO 结论前不把任务称为最终验收通过。其余状态：DIAGNOSTIC / VISUAL VALIDATION / INTEGRATION 完成，数据完整性在“保留与可追溯”范围内已验证。

---

## 8. 剩余风险与建议

1. **未达覆盖率目标**：missing 仍为 199/834（23.86%），远高于 10% 目标。77 条 uncertain、42 条空白、15 条缺答题纸图、36 条 OCR/对齐失败、19 条 choice marking 是主要剩余。
2. **既有 49 条活跃官方答案污染风险**：42 correct / 3 incorrect / 4 needs_review；未修正。建议另立“官方答案来源修正 + 既有 verdict 重新判定”包，必须保留原 verdict/reason，并逐条过 MIMO/Owner。
3. **答题纸 fill/fallback OCR 存在版式与红笔风险**：26期中数学 q22/q23 有明显 OCR 版式合并（仍为 needs_review）；26期中化学 q27 已撤回；其余原图 OCR fill 的元数据已诚实标注。建议对 41 条新 needs_review 的答题纸记录做二次视觉/人工抽查，再决定是否进入判分。
4. **2 条长答案未解析**：十月化学 q18、十一月数学 q18；1 条 attempt 覆盖两个印刷题号（26期中物理 q2）无法一一匹配；1 条红笔污染撤回（化学 q27）。这些留在 missing，不伪造答案。
5. **15 条答题纸缺图**：无图像证据，不能恢复；需要家长/学生补拍或保持 missing。
6. **5 条已判分记录被用于验证**：4 条官方答案来源审计 + 1 条映射错误参考；均未写入。严格口径下应避免再次对已判分记录调用视觉模型。
7. **Provider egress 授权确认**：视觉只发 crop；但答题纸 OCR 整页送现有 PaddleOCR Provider（含抬头姓名/学号）。若 Owner 不授权此项，需要回滚 answer-sheet OCR 并改用局部 crop；本轮已披露，不将其隐藏为“crop-only”。
8. **MIMO 独立复核缺失**：36 条 gold 是 DSH 人工读图，不是 MIMO 结论；未收到 MIMO 审查结果。
9. **货币成本**：视觉 36 次/73,249 tokens 可量化；OCR 46 页次 + 探针可量化页次，但本地没有单价，无法给可靠货币成本。建议接入统一 usage/计费台账。
10. **48 条旧 needs_review 与新增 42 条 needs_review**：其中部分依赖图缺失、图像答案、OCR 截断；不应自动判分。继续人工/视觉复核。

---

## 9. MIMO 复核材料与待办

未收到独立 MIMO 复核结论。复核建议只读检查：

- 代码：`DeepTutor/deeptutor/services/student_paper/visual_evidence.py`、`answer_sheet.py`、`models.py`、`__main__.py`
- 测试：`DeepTutor/tests/services/test_student_paper_visual_evidence.py`、`test_student_paper_answer_sheet.py`
- 数据证据：`Question Core/runs/jojo_on_demand_visual_answer_evidence_01/`
  - `phase1_inventory.jsonl`
  - `phase2_validation_results.json` / `phase2_scored_results.json`
  - `answer_sheet_ocr_parsed.json`
  - `visual_evidence_applied.json`
  - `post_change_verification.json`
  - `final_stats.json`
  - `backups/`
- 审计：`audit_official.out.txt`、`audit_tables.out.txt`
- 备份（初始）：`backups/mastery-answer-sheet-ocr-20261215-234422.db`、`chat_history-answer-sheet-ocr-20261215-234422.db`

复核重点：

1. 32 条未判分官方答案撤回是否有足够源证据、是否没有改变既有 verdict；
2. 59 条新增答案的来源/裁剪是否可追溯，是否误写入 48 条旧 needs_review；
3. 2 条新错题（q8/q9）是否成立，尤其是 q9 的 LLM-solution 依据；
4. 26期中化学 q27 红笔污染撤回是否彻底；
5. 既有 49 条活跃官方答案污染风险是否需要在下一任务处理；
6. 答题纸 OCR 整页外发是否符合授权。

---

## 10. 测试与运行产物

全量回归（DeepTutor，2026-12-15）：

```
160 passed in 19.55s
```

命令覆盖：

- `tests/services/test_preprocessed_papers.py`
- `tests/services/test_student_paper_manifest_bridge.py`
- `tests/services/test_student_paper_real_jpg_e2e.py`
- `tests/services/test_student_paper_store.py`
- `tests/services/test_student_paper_pipeline.py`
- `tests/services/test_student_paper_answer_sheet.py`（15）
- `tests/services/test_student_paper_red_marks.py`
- `tests/services/test_student_paper_visual_evidence.py`（12）
- `tests/api/test_practice.py`
- `tests/api/test_qc_learning.py`
- `tests/services/test_notebook_service.py`
- `tests/api/test_notebook_api_contract.py`

日志：`Question Core/runs/jojo_on_demand_visual_answer_evidence_01/pytest_full_visual.log`

任务产物（关键）：

- `build_phase1_inventory.py` / `phase1_inventory.jsonl` / `phase1_inventory_summary.json`
- `phase2_samples.py` / `phase2_validation_results.json` / `phase2_scored_results.json` / `phase2_summary.out.txt`
- `run_phase2_validation.py`
- `answer_sheet_ocr_batch_report.json` / `prepare_answer_sheet_ocr.py` / `answer_sheet_ocr_parsed.json`
- `visual_evidence_applied.json`
- `apply_answer_sheet_ocr.py`、`apply_visual_evidence.py`、`withdraw_stem_official_answers.py`
- `revert_red_contaminated_q27.py`、`fix_answer_sheet_evidence_metadata.py`
- `verify_post_change.py` / `post_change_verification.json`
- `collect_final_stats.py` / `final_stats.json`
- `current_breakdown.py` / `current_breakdown.out.txt`
- `grading_worker_visual.log` / `grading_worker_post_revert.log`
- `artifacts` crop/OCR under `tmp/validation_crops/`、`tmp/paddle_ocr_all/`、`tmp/paddle_ocr/`、`tmp/paddle_ocr_redsuppress/`

---

## 11. Git / 边界声明

- 未 commit、未 push。
- 根仓库与子模块保留原有 dirty state；DeepTutor `student_paper` 目录本身在当前工作区为未跟踪目录，因此本任务的修改文件没有 commit diff；这是既有工作区状态，不是本轮删除。
- 未改 QCore 正式数据、未改 LML、未改 Preprocessing；未重建 Preprocessing；未重做 49 套题目页 OCR。
- 未新增独立视觉系统/第二个 DB/Judge API/异步视觉队列服务。
- 未输出/写入任何 API token。
