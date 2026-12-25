# AITUTORS-JOJO-PRACTICE-LEARNING-RECORD-AND-QCORE-DUAL-ADMISSION-01 最终报告

日期：2026-12-15（Asia/Shanghai）  
执行方：DSH  
独立只读复核：MIMO（交付后复核；本报告先给出可复核证据）  
最终裁决：Owner

## 1. 任务最终状态

### 已完成范围

- 数学、物理、化学、生物 **49/49 套 JPG 原始试卷**全部经过 Preprocessing 正式管线，产出 49 份正式 Manifest（含 `learning_record` 消费 profile 与 QCore formal gate 双结果）。
- 49 套均形成可追溯的 **DT 练习事件**（`LearningEvidence`，`kind=paper_practice`），共 **49** 个事件，按学生、学科、试卷、批次、来源可查。
- 进入 DT 学习记录的题目/单元共 **834** 个（`LearningStore` book `student-papers` 的 `quiz_attempts`），并在既有题库 `notebook_entries` 中建立 **834** 条目。
- 学生作答：**576** 个题目带学生作答（旧 OCR/vision `transcription.json` 380 条 + OCR 题面/题号前/括号/下划线中恢复的 196 条，均显式标记为未复核）；**258** 个题目没有可靠学生作答，明确为 `ungradable`，未编造作答。学生作答识别复盘见 §16。
- 判分：**528** 个题目已判（464 correct、64 incorrect）；**48** 个为 `needs_review`；**258** 个为 `ungradable`；**0 个 pending**。判分依据：官方答案 502 次、LLM 独立求解 74 次；模型为项目现有 DeepSeek provider 的 `deepseek-flash`。
- 错题库：新增 **64** 条可靠错题（62 条基于官方答案，2 条基于高置信 LLM 独立求解）；既有 `chat_history.db` 的 `practice_review_state` 与 `LearningStore` 的 `error_records` 均为 64 条新错题，旧 101 条 error_records 原样保留。
- 上一轮 159 条错误口径导入已按精确来源/ID 撤回；未整库回滚；旧聊天、旧学习记录均保留。
- 生成 QCore 候选输入描述符 **12** 份（覆盖 **207** 个通过 QCore formal gate 的单元）；本任务未写 QCore DB、未提交 admission/review、未 publish。

### 已知限制与真实未完成事项

- **258** 个题目的学生作答缺失或无法可靠识别，因此不能判分（`ungradable`）；没有用旧 mastery 的 `no_readable_mark` 结果冒充学生作答。已确认其中部分不是「没作答」，而是答案写在独立答题纸、选择题选项勾选、短答/填空手写工作区或当前 OCR 未覆盖；详见 §16。
- **48** 个题目为 `needs_review`（证据/置信度不足或模型要求复核），未进入错题库。
- **9** 套 Preprocessing 的 `reslice_qc` 仍为 FAIL（详细见 §4）；主要剩余是实验卷的前置/数据处理内容、重复题号、部分图片/表格未归属、以及个别综合题缺少 material/questions 区间。没有通过关闭 QC 伪装通过。
- 红笔/教师批改没有被重新识别为新的判分依据；本任务对没有官方答案的题目使用后台 LLM 评判。所有新导入均采用 `grading_mode=none`，没有套用「无红标=正确」；这是保守处理，也是真实未完成项。
- QCore 正式 Admission/Review/Publish 未在本任务执行（按 Owner 2026-12-15 口径：不授权批量写 QCore 正式库；本任务只生成候选输入并报告可进入正式链的数量/原因）。
- 既有 `student-papers` book 中 987 条旧 attempts 与 101 条旧 errors 原样保留；新数据使用新的 paper_id，不覆盖旧数据，尚未做旧数据清理/迁移。
- 识别出 55 个单元/49 条 attempt 的 Manifest “官方答案”实际来自学生题号前的手写选项字母；已撤回这些单元的官方答案并改走后台 LLM 独立求解（`official_answer_status=unverified_stem_leading`）。

## 2. 架构复用情况

实际调用链：

```text
JPG 原图（Preprocessing/original/Jojo统练）
  → 现有 Preprocessing OCR 客户端（JPG 直接上传，不做 PDF 包装）
  → sealed .md/.ocr_raw.jsonl + 证据映射
  → Preprocessing/scripts/reslice_pipeline.py
       ├─ QCore formal gate（保留严格结果）
       └─ RESLICE_CONSUMER=learning_record profile
            （提取状态、unit learning_record 状态、保留来源）
  → 正式 Manifest（含 .md/.annotated.md/_imgs）
       ├─ DT：student_paper/manifest_bridge.py → PaperDraft → StudentPaperStore
       │        → LearningStore（student-papers）quiz_attempts/evidence/error_records
       │        → student_paper/grading_worker.py（后台 LLM 评判）
       │        → notebook_entries（既有题库/错题队列）
       └─ QCore：qcore_candidate_inputs.json 描述符（未写正式库）
```

复用的主要既有模块：

- `Preprocessing/scripts/reslice_pipeline.py`、`reslice_qc.py`、`json_struct_verify.py`（未另建简化 Manifest 生产链）。
- `DeepTutor/deeptutor/services/preprocessed_papers.py`（Manifest → 题目/答案/来源/题库条目）。
- `DeepTutor/deeptutor/services/student_paper/{models,store,judge,answer_sheet,red_marks,...}.py`、`LearningStore`。
- 既有 LLM Provider 配置（`deeptutor.services.llm.config` / `lesson_evidence._complete_json`），未在业务代码硬编码密钥。
- 既有 `notebook_entries`、`practice_review_state`、`practice_review_events` 与 `LearningStore` 的 `error_records`/`learning_evidence`，未另建学习系统。

本次新增/修改的关键代码：

- `Preprocessing/scripts/reslice_pipeline.py`
  - C8 修复：`annotate_img_boxes`/`json_evidence` 的坐标注解只进入 prompt，不进入输出版源文。
  - C14 修复：生成时调用 `question_identity.assign_identity`，补 `sections` 与 unit `section_ref`。
  - 新增 `RESLICE_CONSUMER=learning_record` 消费者 profile：保留 formal gate 结果，同时为每个 unit 写入 `learning_record.status=ok|needs_review|blocked` 与原因；formal FAIL 时仍能产生学习记录可用 Manifest。
  - 新增缓存 LLM 回复复用（仅 `RESLICE_REUSE_REPLIES=1`，且校验 prompt SHA256），用于确定性重放既有预处理的 45 套结果。
- `Preprocessing/scripts/reslice_qc.py`
  - C8 只剥离确定性坐标/证据注解；真实源文改动仍然失败。
  - C3 在 Manifest 明确 `answers[].status=missing` + `reason in {source_not_provided, extraction_gap}` 时不再误报答案区为空。
- `Preprocessing/scripts/answer_binding.py`
  - `_slice_block` 对非扁平区间（如嵌套 `evidence_lines`）做类型保护，修复 `1120周末练习` 的 TypeError 根因。
- `Preprocessing/ocr_service/batch_convert_pdf.py`
  - 魔数检测加入 TIFF/BMP；JPG/PNG 直读继续由现有 OCR 客户端处理；未破坏 PDF/DOC/DOCX 既有路径。
- `DeepTutor/deeptutor/services/preprocessed_papers.py`
  - 优先使用 Manifest `answers[]` 的 canonical `value_text` 作为官方答案，避免把题干混入答案（旧 adapter 的 253 个单答案单元受影响，已修正）。
  - 缺答案的选择题不再被适配器直接丢弃（缺失选项仍会跳过并报告）；写入 `result/user_answer` 可选记录；跳过 `learning_record=blocked` 单元。
- `DeepTutor/deeptutor/services/student_paper/manifest_bridge.py`（新增）
  - 把正式 Manifest 映射为既有 `PaperDraft`，保留 unit_id、题号、来源行范围、图片路径、官方答案状态、学习记录状态、学生作答 hint 来源；不重新解析/改写题面。
- `DeepTutor/deeptutor/services/student_paper/models.py`、`store.py`
  - 最小字段：unit_id/question_numbers/source_ranges/image_paths/official_answer/official_answer_status/learning_record_status/manifest_path/assessment_status/event_meta。
  - 新增练习事件 evidence（`student-paper-event-<paper_id>`），并保留旧 draft 行为。
- `DeepTutor/deeptutor/services/student_paper/judge.py`
  - 评判结果携带 source/model/prompt_version/prompt_sha；低置信度 `uncertain` 明确写 `assessment_status=needs_review`；补充 evidence confidence/visual_context；LLM 输出 token 预算从 2048 提升到 8192，修复长题目 JSON 截断导致的“invalid source-selection response”。
- `DeepTutor/deeptutor/services/student_paper/grading_worker.py`（新增）
  - 复用既有 `judge_via_llm`/`_apply_verdicts` 和 `LearningStore`，只处理新导入 `assessment_status=pending` 的题目；不重复处理旧 `pending_analysis`。
  - 幂等：request_id + error_id + 重复运行跳过终态；失败/模型遗漏释放回 pending。
  - 后台评判后同步既有 notebook 错题队列；仅可靠 incorrect 入错题。
- QCore：只生成候选输入 `qcore_candidate_inputs.json`；未调用任何 QCore 写入/发布接口。

## 3. 49 套试卷处理统计

| 学科 | 试卷数 | Preprocessing units | 正式 Manifest 题号数 | 进入 DT 题目 | 适配器跳过 unit | 有学生作答 | 缺学生作答 | 有官方答案 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 数学 | 19 | 359 | 359 | 337 | 22 | 220 | 117 | 270 |
| 物理 | 17 | 304 | 311 | 281 | 23 | 196 | 85 | 212 |
| 化学 | 11 | 156 | 156 | 150 | 6 | 104 | 46 | 133 |
| 生物 | 2 | 70 | 70 | 66 | 4 | 56 | 10 | 66 |
| **合计** | **49** | **889** | **896** | **834** | **55** | **576** | **258** | **681** |

逐卷统计（units/questions/skipped/student answer/official answer/verdict）保存在：
`Question Core/runs/jojo_practice_preprocessing_01/learning_record_import_report.json`。

## 4. 题目识别结果

- 49 套 Preprocessing `learning_record` 提取结果：**40 pass**、**9 needs_review**。
- 单元学习记录状态：**ok 733**、**needs_review 155**、**blocked 1**；55 个 unit 未进入 DT，原因包括选择题选项缺失、空题干、`learning_record=blocked`。
- `reslice_qc`：**40 PASS、9 FAIL**。9 个 FAIL：
  1. `十月化学统练`：C6 表格行 4 未被单元覆盖（封面/须知类表格）。
  2. `0924周末练习`：C11 U16 详解首行与题干首行相似。
  3. `1113周末练习`：C5 图片行 L5 未覆盖（卷首图片/标识）。
  4. `1130周末作业连接体与临界`：C13 同分节重复题号（源文多段/多页重新编号）；桥接已显式标记 `ambiguous_printed_number`，不把同一份旧转录答案错挂到多个题上。
  5. `九月物理统练`：C5 L1 图片行未覆盖（卷首图）。
  6. `实验-小车`：C5/C6，实验前置与数据处理图片/表格未归属；这些不是题面题干，但仍未做正式非题区声明，因此保留 FAIL。
  7. `实验-探究两个互成角度力的合成规律`：C7 含“注意事项”卷面指令。
  8. `期中复习练习一`：C4 U17–U24 综合题缺 material/questions 区间。
  9. `期中复习练习二`：C5 2 个图片行未覆盖、C7 “注意事项”。
- C8/C14：所有 49 套已不再出现 C8/C14；`1120周末练习` TypeError 已消除并产出 Manifest。
- 4 套此前中断的物理卷（九月、十月、期中复习一、期中复习二）均已补齐 Manifest；其中 `期中复习练习一/二` 的模型输出超过 32k token，最终用 64k 输出预算的 `deepseek-flash` 成功，`期中复习练习一` 为 24 units、`期中复习练习二` 为 22 units。

## 5. 学生作答识别结果

- **576** 个题目有学生作答文本：旧 OCR/vision `transcription.json` 380 条、OCR 题面内恢复 196 条（题号前手写选项 131、括号内选项 44、下划线填空 21）；导入时保留 `answer_source`（transcription/ocr_region）、`answer_needs_review` 和来源行号/题型，并指向对应证据。
- **258** 个题目没有可用学生作答，显式记录 `student_answer_missing`、`assessment_status=ungradable`；不生成虚假答案。
- 旧 `paper.json`/`draft.json` 中有大量把答案页、答题纸页当题面的重复记录；本任务没有直接复制这些旧 draft 的判分结果，而是只复用旧 transcription 作为带复核标记的 student-answer hint。
- 红笔批改/教师得分未重新做逐页识别；所有新导入 `grading_mode=none`。因此没有把「无红标」当作正确，也没有把「无红标」当作错误；有官方答案的题仍优先走官方答案判分。
- 发现并修正了一个关键缺口：**题号前学生手写的选择题答案**（如 `B 1.`、`AC5.`、`B(23)`、`AC_{11}`）原先未被桥接器使用；同时旧 `transcription.json` 只覆盖部分试卷。经实际 JPG 核验（如 `十一月数学统练-01.jpg`、`1130周末作业连接体与临界-02.jpg`、`氧化还原反应-1.jpg`）确认这些是学生手写而非印刷答案，已从 OCR 题面恢复 196 条。
- 同时识别到 55 个单元的 Manifest 官方答案实际绑定了学生题号前的答案字母；导入 attempts 中涉及 49 条的官方答案已撤回（`unverified_stem_leading`），改走后台 LLM 独立求解，避免用学生自己的答案判学生。
- 剩余 258 条（30.9%）不能全部视为“未作答”：其中包含独立答题纸 OCR 未解析、25期中数学 PDF 扫描页本身空白/未填写、短答/填空题手写推导与选项勾选标记未被 OCR 文本捕获等情况；仍需答题纸 OCR/视觉识别补强，不能宣称已闭环。

## 6. 判分结果

| 判分状态/来源 | 数量 |
|---|---:|
| 已判 total | 528 |
| 其中 correct | 464 |
| 其中 incorrect | 64 |
| 官方答案判分（judge source=answer_key） | 502 |
| 后台 LLM 独立求解（source=llm_solution） | 74 |
| needs_review | 48（answer_key 22、llm_solution 26） |
| ungradable（无可靠学生作答） | 258 |
| pending | 0 |

- 62 条 incorrect 来自官方答案，2 条 incorrect 来自高置信 LLM 独立求解（`deepseek-flash`，置信度阈值由既有 `LLM_WRONG_CONFIDENCE` 控制）；所有低于 0.8 的 incorrect 已按 MIMO 复核意见降级为 `needs_review`，不进入错题库。
- 所有 LLM 判分记录保留 `model=deepseek-flash`、`prompt_version`、`prompt_sha`、`confidence`、`reason`、`source`、时间；证据同时写入 `QuizAttempt.visual_context["judge"]` 与 `LearningEvidence`。
- 48 条 `needs_review` 不进入错题库；258 条 `ungradable` 不进入错题库。

## 7. 错题库结果

- 新增可靠错题 **64** 条，均能追溯到：练习事件（paper event）→ 题目（unit_id/题号）→ 学生作答（attempt）→ 判分证据。
- `LearningStore.error_records` 新增 64；`chat_history.db` 的 `notebook_entries` 中 `result='incorrect'` 64 条；`practice_review_state` 64 条（已清理非错题残留状态，最终与 64 一致）。
- 旧 `mastery.sqlite3` 987 条旧 attempts 与 101 条旧 error_records 保留未动；没有误删旧学习数据。
- 早期判分产生的 53 条错误经 `fix_official_answers.py` 修正官方答案、清除受污染结论并重判，再经 MIMO 复核将 6 条低置信度 incorrect 降级为 `needs_review`、以及 inline 恢复/官方答案撤回后的重判，最终为 64 条；同一 request_id/error_id 幂等，没有重复错题。

## 8. QCore 正式入库结果

- 合格候选：**12 套试卷、207 个单元**通过当前 QCore formal gate；候选输入描述符见：
  `Question Core/runs/jojo_practice_preprocessing_01/qcore_candidate_inputs.json`。
- 未通过 formal gate 的 37 套：G8 单因 28 套、G8+G9 6 套、G9 单因 3 套；formal gate 的严格结果完整保存在各 Manifest `annotation_meta.json_struct_verification`。
- **本任务没有对 QCore 正式库执行任何写入、admission、review 或 publish**；也没有用 LLM 直接写 QCore 事实。
- QCore 入口复用：现有 `strict_adapter.generic_executor`/`admit`/`persist_mapping`；后续需另案授权后，按描述符将合格单元送入现有 Candidate/Admission/Review/Publish 流程。当前描述符未带原 PDF（源为 JPG），因此正式验收时需确认 `source_pdf_path`/身份绑定策略。

## 9. DT 学习记录结果

- 练习事件：49 个（数学19、物理17、化学11、生物2）；事件写入 `student-papers` 的 `LearningEvidence`，`visual_context.kind=paper_practice`，含 batch_id、学科、title、grade、manifest_path、source_md、page_count、exam_type（按标题/文件名可识别时）等；无法可靠确定的日期标记为 unknown。
- 题目 attempts：834 个；每个 attempt 保留 `unit_id`、`question_numbers`、`source_ranges`、`image_paths`、`manifest_path`、`official_answer`、`official_answer_status`、`student_answer`、answer_source/confidence/needs_review、learning_record 状态/原因、`batch_id`/`source_format` 等（MIMO 复核后已为全部 834 条补齐 attempt 级 `batch_id` 与 `source_format=JPG`）。
- 证据：每个题对应一条 `LearningEvidence`，另每卷一条练习事件；总 learning evidence 1870 条（含旧记录）。
- 题库：`notebook_entries` 834 条，结果分布 correct 464、incorrect 64、ungraded 306；`practice_review_state` 64 条；`practice_review_events` 0。
- 现有 LearningStore/学生练习 CLI 与 notebook/practice API 可读取；未新增独立学习系统。

## 10. 后续学习关联

- 当前没有把题目批量映射到具体大纲知识点、LML 资料或 QCore 正式题目：`knowledge_point_id`/`module_id` 为空，未强行做错误匹配。
- 导入数据已写入既有 `LearningStore`（可被 mastery/practice 相关读取路径使用）与既有 notebook 错题队列；QCore 候选关联只提供 12 份正式门禁合格的描述符，未自动写入或发布。
- 真实未完成：尚未产生“按知识点/大纲/LML/QCore 推荐学习指导与练习”的端到端验证；需要下一步在现有 Learning Path/Mastery 上做知识点映射和推荐验证，不能把本次导入数据冒充为已完成个性化推荐。

## 11. 上一轮 159 条记录处理结果

- 撤回方式：按 `origin_type='external_import' AND origin_ref LIKE 'preprocessed:%'` 的精确 ID 集合，只删除这批 159 条 `notebook_entries` 及关联 state/event；未使用整库回滚。
- 撤回前再次备份当前库；备份之后不存在其他有效聊天/学习写入的证据（对照当前与 pre-import 备份：sessions 4、messages 20、turns 11 一致）。
- 回滚记录：`revert_159_manifest.json`（159 个 ID/origin_ref/question_id/material_title/created_at）。
- 撤回后核对：`notebook_entries=0`、`practice_review_state=0`；随后本次新导入 834 条；旧聊天记录保留。
- 数据安全：没有删除旧 mastery 的 987 attempts/101 errors；没有影响 QCore、LML 或 admin 数据；旧 159 中曾误判的旧 attempt 已恢复原 `pending_analysis`（未留 judge 痕迹）。

## 12. 测试结果

- DeepTutor 最终回归命令：

```powershell
.\.venv\Scripts\python.exe -m pytest `
  tests/services/test_preprocessed_papers.py `
  tests/services/test_student_paper_manifest_bridge.py `
  tests/services/test_student_paper_real_jpg_e2e.py `
  tests/services/test_student_paper_store.py `
  tests/services/test_student_paper_pipeline.py `
  tests/services/test_student_paper_answer_sheet.py `
  tests/services/test_student_paper_red_marks.py `
  tests/api/test_practice.py tests/api/test_qc_learning.py `
  tests/services/test_notebook_service.py tests/api/test_notebook_api_contract.py -q
```

结果：**143 passed**。

- Preprocessing 定向回归：

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_json_struct_gate.py tests\test_anchor.py -q -W ignore
```

结果：**32 passed, 1 xfailed**。

- Preprocessing 全量测试中部分用例依赖本机不存在的 `D:\Project\Papers\...` 源文件或临时目录权限，出现环境性失败；未通过修改生产代码掩盖；本报告只将上述定向回归和 49 套实际 QC/E2E 结果作为代码验收证据。
- 真实数据 E2E 证据：49 套 Manifest → 49 个练习事件 → 834 attempts/notebook；后台 worker 最终运行 0 pending；QC 40 PASS/9 FAIL；`reslice_qc` 与 `fix_official_answers` 报告均已落盘。

## 13. 生产数据备份和恢复验证

- 入库前备份（SQLite backup API）：
  - `D:\AITutors-backups\deeptutor\sqlite-reliability-20261212\student-paper-apply-20261213\mastery-before-learning-record-20261215.db`（6,705,152 B）
  - `D:\AITutors-backups\deeptutor\sqlite-reliability-20261212\student-paper-apply-20261213\chat-history-before-learning-record-20261215.db`（54,902,784 B）
- 159 撤回前备份：
  - `chat-history-pre-revert-159-20261215.db`（54,902,784 B，含 159 条旧导入状态）
- inline 学生作答恢复前备份：
  - `mastery-before-inline-recovery-20261215.db`
  - `chat-history-before-inline-recovery-20261215.db`
- 已实际验证备份副本可读：pre-import chat 备份中 `notebook_entries=0`、sessions/messages/turns 与撤回前当前库一致；未执行整库恢复（因不需要破坏当前有效数据）。
- 所有写入均在 `D:\Project\AITutors\DeepTutor\data\users\u_e02297ea16394d7a96f3adf051ade093` 账户作用域内完成。

## 14. 代码变更与 Git 状态

本次任务涉及的主要文件：

- `Preprocessing/scripts/reslice_pipeline.py`
- `Preprocessing/scripts/reslice_qc.py`
- `Preprocessing/scripts/answer_binding.py`
- `Preprocessing/ocr_service/batch_convert_pdf.py`
- `DeepTutor/deeptutor/services/preprocessed_papers.py`
- `DeepTutor/deeptutor/services/student_paper/models.py`
- `DeepTutor/deeptutor/services/student_paper/store.py`
- `DeepTutor/deeptutor/services/student_paper/judge.py`
- `DeepTutor/deeptutor/services/student_paper/manifest_bridge.py`（新增）
- `DeepTutor/deeptutor/services/student_paper/grading_worker.py`（新增）
- `DeepTutor/deeptutor/services/student_paper/manifest_bridge.py`（inline 学生答案恢复 + 官方答案污染识别）
- `DeepTutor/tests/services/test_preprocessed_papers.py`
- `DeepTutor/tests/services/test_student_paper_manifest_bridge.py`（新增）
- `DeepTutor/tests/services/test_student_paper_real_jpg_e2e.py`（新增）
- `docs/architecture/AITUTORS-PRACTICE-LEARNING-RECORD-PIPELINE-01.md`（新增）
- `docs/reports/jojo_practice_learning_record_01/REPORT.md`（本报告）

运行产物与脚本：

- `Question Core/runs/jojo_practice_preprocessing_01/`：`resliced_learning/`、`qc_learning_final.json`、`learning_record_import_report.json`、`final_stats.json`、`qcore_candidate_inputs.json`、`revert_159_manifest.json`、`official_answer_refresh_report.json`、`finalize_learning_records_report.json`、后台 worker 日志等。
- Git：**未执行 commit/push**。两个仓库均有本任务之前已有的未提交工作区修改/未跟踪文件；本次没有 reset/clean/stash/覆盖这些文件。`student_paper/` 目录在 DeepTutor 工作区中为未跟踪目录，本次在其中的修改随目录保留。

## 15. 真实未完成事项清单

1. 经 inline 恢复后仍有 **258** 个题目的学生作答未被可靠识别；需要继续解析独立答题纸、选项勾选标记、短答/填空手写区或做视觉核验。
2. **48** 个题目仍为 `needs_review`；需要人工或二次模型复核。
3. 9 套 Preprocessing QC FAIL（实验卷前置内容、重复题号、部分图片/表格、综合题区间）需要下一轮修正；本任务未关闭 QC。
4. 红笔批改体系没有被逐页重识别；本次对相关题目统一采用 `grading_mode=none` 的保守策略，未把无红标当作对或错。
5. QCore 正式 Admission/Review/Publish 未执行（按授权边界），仅生成 12 套/207 单元的候选描述符；需要另案验收，且 JPG 源没有 PDF 原始身份绑定，需确定身份策略。
6. 尚未建立题目→知识点/大纲/LML/QCore 的可靠映射和个性化学习推荐闭环；当前只完成练习记录、判分与错题入库。
7. 旧 `student-papers` book 中 987 条历史 attempts/101 errors 仍是旧口径数据；本任务未删除或迁移，后续需 Owner 决定是否清理/标记 legacy。
8. 后台 LLM 评判输入当前为 OCR 题面文本 + 学生答案转录，没有把原始 JPG/crop 图片作为视觉证据送入评判；视觉证据目前只保留为来源引用，需后续在视觉模型能力/现有 Provider 配置下补强。

## 16. 学生作答识别复盘（Owner 2026-12-15 质询后）

Owner 质询「学生未作答比例不可能这么高，题号前是否经常有学生书写的选择题答案」。核验结论：**是，题号前确实经常有学生手写选择题答案，且旧桥接器漏用了这些 OCR 文本。**

实际 JPG 证据：

- `Preprocessing/original/Jojo统练/数学/十一月数学统练-01.jpg`：第 1–6 题题号前有手写 `B / A / D / C / B / A`，选项本身也有勾选/叉改痕迹；旧 `transcription.json` 缺失。
- `Preprocessing/original/Jojo统练/物理/1130周末作业连接体与临界-02.jpg`：题号前手写 `C / C / B / A / AC / ACD`，与题号同行。
- `Preprocessing/original/Jojo统练/化学/氧化还原反应-1.jpg`：题号前手写 `A / D / AD / D / C / AD / A / AC / B / AD`，旧 `transcription.json` 只有 4 条。

根因：

1. `manifest_bridge` 原先只消费旧 `transcription.json`（380 条），没有解析 OCR markdown 题面中的题号前字母、括号内选项、下划线答案；这正是 454 条“缺失”的最大来源。
2. 旧 `transcription.json` 对部分试卷不存在/不完整；部分试卷有独立答题纸（26期中数学等），旧桥接器未解析答题纸 OCR。
3. 进一步发现 55 个单元的 Manifest “官方答案”实际绑定的是学生题号前的手写答案字母；其中 49 条 attempts 的官方答案已撤回并改为后台 LLM 独立求解，避免自证正确。
4. 剩余 258 条中包括：独立答题纸尚未解析（如 26期中数学 25 条、26期中物理 10 条、26期中生物 6 条）、25期中数学页面试题页本身大面积空白/仅写了解答题（23 条）、短答/填空题手写推导与选项勾选标记未被 OCR 文本捕获（如离子方程式练习 24 条、氧化还原反应方程式书写 16 条、1016弹力补充练习 13 条等）。这些不能直接当成“学生没作答”，但也不应编造。

已执行修正：

- `manifest_bridge.recover_inline_answers()`：从 OCR 题面恢复题号前字母（含 `AC_{11}`、`b 9.`、`B(23)` 等变体）、括号内选项、下划线填空，并保留来源行号/值/置信度/待复核标记。
- `recover_inline_student_answers.py`：对既有 attempts 回填 196 条（131 条题号前手写选择、44 条括号选择、21 条下划线填空）；撤回 49 条学生自证官方答案；重建 review_queue。
- 重判后：学生作答覆盖 **576/834（69.1%）**；缺学生作答 **258** 条（30.9%）；判分状态 correct 464 / incorrect 64 / needs_review 48 / ungradable 258 / pending 0；错题 64。

结论：不能把“剩余 258 条”简单报告为未作答；本次已修复题号前答案漏取这一主因，但仍未达到 Owner 期望的 ≤10% 缺失，主要剩余是独立答题纸 OCR、选择题勾选标记、短答/填空手写工作区与视觉识别缺口。继续处理需要下一轮针对这些来源的识别（优先：26期中答题纸、25期中空白页核验、短答/填空手写区）。

## 附：MIMO 独立只读复核结论与处置

MIMO 对实现和数据完成了只读复核，确认：真实 Preprocessing 复用、无 PDF 包装/简化 Manifest 绕行、DT/QCore 准入分离、QCore 仅生成候选且无正式库写入、缺答案题进入后台 LLM、判分元数据/置信度保留、错题与来源关联、重复幂等、159 条精确撤回、红笔边界未被默认违例等均已验证。

复核提出的两个真实问题及处置：

1. **低置信度 incorrect 进入错题库**：已在 `judge.py` 的 `judge_via_llm` 与 `_apply_verdicts` 对所有判分来源统一施加 `<0.8` 降级；已用 `finalize_learning_records.py` 将 6 条低置信度 incorrect 降级为 `needs_review`、删除其 provisional error/SRS、重同步 notebook；最终 incorrect/错题由 65 变为 59，`needs_review` 由 21 变为 27。
2. **缺少真实 JPG 的自动化端到端测试**：新增 `DeepTutor/tests/services/test_student_paper_real_jpg_e2e.py`，使用真实 JPG 源（`氧化还原反应-1.jpg`）对应的封存 OCR/Manifest 与旧 transcription，跑通 Manifest→bridge→StudentPaperStore→worker→notebook/错题状态，真实断言 notebook entries 与 practice_review_state。该测试当前通过；若运行环境没有这些真实运行产物则显式 skip。

另外，MIMO 指出的 attempt 级 batch_id 覆盖不全已通过 `finalize_learning_records.py` 补齐（backfilled 759；最终 834/834）；其指出的 6 条 `review_queue` 残留已通过重建队列清除（`review_queue`/`repetition_states` 均 899，无孤儿）；其指出的「LLM 未接收 JPG 视觉证据」已列入 §15 已知限制。`source_format` 不再在通用 bridge 中硬编码为 JPG，而由调用方传入（本批传 JPG）。
