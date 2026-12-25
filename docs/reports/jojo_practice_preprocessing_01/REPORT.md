# Jojo 四科日常练习 Preprocessing 入库报告 01（2026-12-15）

## 范围

- 仅数学、物理、化学、生物；英语、语文暂不处理。
- 仅以 JPG 原始页为源；合并 PDF 不作为输入。
- 49 套 JPG 试卷：
  - 数学 19 套（其中 9 套、55 页原无可用 OCR，本次用 Preprocessing OCR 客户端补做）
  - 物理 17 套
  - 化学 11 套
  - 生物 2 套
- 其余 40 套复用此前由同一 Preprocessing OCR 客户端生成的 sealed OCR（`.md` + `.ocr_raw.jsonl`）。
- 跨页源整理时按页识别学生答题纸/答题卡；一旦出现答题纸/答题卡页，则该页及之后页不送入 Preprocessing 切题（避免学生答案混入题面）。

## 管线与运行

- 正式 Preprocessing 管线：`scripts/reslice_pipeline.py`，含 JSON 证据映射、版面证据、双源门禁和切片。
- 模型：`mimo-v2.6-pro`；按既有推理模型运行方式将 `max_tokens` 覆盖为 128000（Preprocessing 业务代码未改）。
- 运行根目录：`Question Core/runs/jojo_practice_preprocessing_01/`
  - 输入：`Ocr-markdown/高一/<学科>/<卷名>/<卷名>.md` + `.ocr_raw.jsonl` + `imgs/`
  - 切分产物：`resliced/`、`resliced_math_extra/`、`resliced_chem_bio/`
  - 日志：`logs/`
- 生成期门禁结果（49 套）：
  - 通过并产出 manifest：**11 套**
  - 双源门禁阻断：**33 套**
  - 未取得最终结果：**5 套**（`1120周末练习` TypeError；`九月物理统练`、`十月物理统练`、`期中复习练习一`、`期中复习练习二` 批次中断）
- 阻断主因（按 unit flags 统计）：`explicit_uncertainty` 96 处、`C2 sub_question_gap` 39 处；另 4 套存在答案/解析文本落入题面的结构缺陷。大量阻断是练习卷缺少官方答案/答案区导致的 QCore 级 QCore-generation gate 不通过。

## 通过生成门禁的 11 套

| 学科 | 试卷 | units | 入库条目 |
|---|---|---:|---:|
| 数学 | 25高一期中数学 | 26 | 12 |
| 物理 | 1016弹力补充练习 | 14 | 14 |
| 物理 | 26高一期中物理 | 20 | 18 |
| 物理 | 匀变速补充例题 | 7 | 4 |
| 物理 | 国庆统练一 | 19 | 19 |
| 物理 | 实验-小车 | 9 | 8 |
| 物理 | 运动基本概念补充练习 | 14 | 11 |
| 化学 | 26高一期中化学（pilot） | 27 | 26 |
| 化学 | 氧化还原反应 | 12 | 12 |
| 化学 | 离子反应作业一 | 4 | 4 |
| 生物 | 十月生物统练 | 34 | 31 |

## QC 与入库

- `Preprocessing/scripts/reslice_qc.py` 对 11 套现有 manifest：0 PASS、2 PENDING_REVIEW、9 FAIL。
  - 普遍问题 C8：`annotate_img_boxes` 给图片行追加 `〔pN box…〕`，QC 与原始源文比对产生差异（属于注解，不是正文变化）。
  - 普遍问题 C14：单元缺 `section_ref`，是身份索引复核项。
  - 部分 C3：个别 unit 无 answer_lines（如物理 1016 的 U14、匀变速 U3–U7、运动基本 U13、数学 25期中多数单元）。
  - `实验-小车` 额外 C5/C6：部分图片行/表格行未被单元覆盖。
- 使用 DeepTutor 现有 `preprocessed_papers` 适配器，将上述 11 套写入用户的 `chat_history.db` 题库：
  - 写入 `notebook_entries`：**159 条**（全部 `origin_type=external_import`、`source=import`、`result=ungraded`）
  - 错题状态 `practice_review_state`：**0 条**（未作答，正确结果不进入错题集）
  - 适配器丢弃 27 个 unit（选择题无可解析答案/选项不足、空题干等）
  - 159 条中 20 条 `correct_answer` 为空（主要来自缺少题面答案的数学期中及其它个别单元）
- 适配器最小修正：`preprocessed_papers.py` 支持 Preprocessing 答案页常见的 `### N. 【X】` / `### N. X` 标题式答案行；原测试 15 passed。
- 入库前备份：`D:\AITutors-backups\deeptutor\sqlite-reliability-20261212\student-paper-apply-20261213\chat-history-pre-preprocessed-import-20261215.db`

## 现状与待办

- 题库现有 159 条四科题目；错题库为空（尚无学生作答记录）。
- 33 套门禁阻断 + 5 套未完成，尚未进入题库；主要缺口是官方答案/答案页，以及缺少题面说明或图表归属的单元。
- 当前预处理的 C8/C14 为系统性 QC 项，尚未修改 Preprocessing 核心；数学 25期中无答案，是否保留在题库需确认。
- 后续若要四科全量入库，需要对无答案练习卷提供答案来源或为日常练习设定低于 QCore admission 的入库门槛；QCore 正式发布仍须单独走 admission/review/publish。
