# AITutors 学生学习记录与 QCore 双准入流程（2026-12-15）

## 定位

这是管理员定期将学生校内练习、统练、阶段测试录入 DeepTutor 学习记录的正式流程。它不是 QCore 批量扩充题库的流程。

## 统一 Preprocessing 与双去向

- Preprocessing 是统一的多格式处理体系：PDF、DOC、DOCX、IMG（JPG/JPEG/PNG/TIFF/BMP 等）均为合法输入；不同格式使用对应提取/OCR/版面方法，但都汇入正式 Manifest、结构化处理、质量检查和来源证据体系。
- 本次 Jojo 任务直接以 JPG 为输入：`JPG → Preprocessing 图片识别 → 正式 Manifest → 结构化题目与证据`。不得把 JPG 合并为 PDF 再伪装 PDF 输入。
- 同一份 Preprocessing 成果可以进入两条独立业务链：
  - **DT 学习记录链**：记录学生练习经历、题目、学生作答、判分、错题和学习分析。准入以学习记录可用性为准，不要求 QCore 正式发布条件。
  - **QCore 正式题库链**：必须走现有 Candidate → Admission → Review → Publish。LLM 不得直接写入 QCore 正式 Question/Revision/Answer/Publication State。
- 题目满足 QCore 条件时可以独立进入 QCore；不因属于 DT 学习记录而受限。QCore 正式状态也不阻断 DT 学习记录。
- 本任务不授权对 QCore 正式库批量写入或 publish；只生成候选输入、报告可进入正式链的数量和原因，另案验收。

## 学习记录准入门槛

- 缺少官方答案、解析、教师批改或完整答案区，不得自动阻断整卷。
- 按题目粒度处理：可正常记录、保留并标记 `needs_review`、或无法可靠识别时不生成虚假内容；不得因个别题失败丢弃整卷。
- 原始 JPG 是事实源；OCR、Markdown、Manifest、切片、LLM 识别/评判及其派生状态都保留至原图/Manifest 的来源定位。
- 学生作答、红笔、得分、扣分、圈画、订正分别保留；无法可靠识别的手写内容保留原图和待复核状态，不得编造。

## 红笔判分边界（Owner 2026-12-15 补充）

- 「无红标 = 正确」仅适用于该卷已建立红笔批改体系（卷上存在红笔判卷惯例）且该题落在已批区域。
- 整卷无红笔体系的卷，仍走「先录练习、后台异步评判」；不得套用「无红标=正确」。
- 不得把「无红标」默认成「全错」；无法读取的红笔标记不得伪装成教师判错。

## 异步 LLM 评判与错题

- 学生作答进入学习记录后，缺判分依据的题进入后台异步评判；不得阻塞整卷导入。
- 判分依据优先级：官方标准答案 → 教师明确批改 → 已确认批改规则及红笔证据 → 可靠匹配的 QCore 正式题 → LML/教辅 → 后台 LLM 基于题面、学生作答和可用资料评判。
- LLM 结果必须含判定、理由、证据/来源、置信程度、模型、提示词/规则版本、时间；低置信度、证据冲突或无法可靠判断保留 `needs_review` 或待判，不强行判对错。
- 只有可靠确认的错误进入错题库；`needs_review`/`ungradable`/pending 不得当作错误；重复任务必须幂等。

## 复用与实现

- Preprocessing：`scripts/reslice_pipeline.py` 保留 QCore formal gate；新增 `RESLICE_CONSUMER=learning_record` 消费 profile，在 manifest 中同时保留 formal gate 与逐题 learning-record 状态；修正 C8（图片坐标只进 prompt，不改输出版源文）、C14（补 `sections`/`section_ref`）、C3（源文缺答案不误报）与 `_slice_block` 非扁平区间 TypeError。
- DeepTutor：`deeptutor/services/preprocessed_papers.py` 保留做题单元来源/答案状态；`student_paper/manifest_bridge.py` 把 manifest 映射为既有 `PaperDraft`；`student_paper/store.py` 复用 `StudentPaperStore`/`LearningStore`（`student-papers` book）记录练习事件、题目、尝试、证据、错题；`student_paper/grading_worker.py` 复用既有 `judge.resolve_paper`/`judge_via_llm` 和 LLM Provider 做后台评判，并同步既有 notebook 错题队列。
- QCore：只生成 `qcore_candidate_inputs.json` 描述符；正式 admission/review/publish 不在本任务写入范围。
