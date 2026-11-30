# AITUTORS-END-TO-END-BUSINESS-FLOW-ACCEPTANCE-01

> 后续实现状态：本报告保留盘点时（实现前）的真实缺口。已落地的答案教学通道、Question→Knowledge 候选映射、纸笔 PDF 组卷见 `AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01.md`；未完成的纸笔照片评分/Mastery 等仍以该报告为准。

- 类型：只读业务盘点 + 真实链路验证
- 日期：2026-11-30
- 范围：Question Core、Preprocessing/知识基线、DeepTutor、TSC、Interactive Lesson、现有运行数据
- 未修改：生产数据库、正式知识基线、DeepTutor/TSC 代码
- 结论：**题目生产与“QCore → Student API → DeepTutor 列表/详情”已成立；但“题目→知识→作答→判分→错题→掌握度→推荐”尚未形成闭环，当前学习数据还停留在旧题目 ID 上。**

## 1. 当前真实架构

```
原始 PDF（12 份）
  → OCR / 生产 run（runs/qcore_six_subject_accept_01）
  → Manifest → Strict Adapter
  → QCore PostgreSQL（175 题 / 193 revision / 169 published / 6 not_ready）
  → QCore Student API（:8811，GET-only）
  → DeepTutor 后端（:8002）同源代理
  → DeepTutor 前端（:3782，当前未运行）
  → 练习 / 学习记录（chat_history.db、mastery.sqlite3）
  → TSC（:8820）读取 QCore 快照 → Teaching Bundle
  → Interactive Lesson（:8821）
```

知识基线 `Preprocessing/knowledge_foundation/v0.1_usable` 已存在（7,230 nodes / 12,744 contents / 5,056 relations / 9 subjects），但**尚未被 QCore 或 DeepTutor 消费**。

## 2. 业务状态地图

| # | 业务环节 | 状态 | 真实证据 | 缺口 | 优先级 |
|---|---|---|---|---|---|
| 1 | PDF → OCR → Manifest | **PASS（证据存在，未全量重跑）** | 生产 run 存在 12 份输入 PDF；796 条 QCore evidence 记录；抽查 `2023山东高考真题生物` evidence 的 source hash 与磁盘 Markdown 一致 | 本轮未从 PDF 重新跑 OCR/Manifest；属于只读验证 | — |
| 2 | Manifest → Candidate → QCore | **PASS（当前数据）** | 193 candidates / 193 revisions / 585 state_history；169 published + 6 incomplete not_ready；revision 创建自 sealed manifest | 6 题 incomplete 不进入学生面，属正确保留 | — |
| 3 | QCore → Student API → DeepTutor 题目列表 | **PASS（数量与内容）** | 临时启动只读 Student API：169 条；DeepTutor 代理返回 169 条；抽查题目详情 4 bodies / 2 assets | 依赖临时 8811；当前 3782 前端未运行 | — |
| 4 | 题目身份 / 元数据映射 | **BLOCKED（P0）** | `qid-map-g4.json` 仅 9 条，且 9 条 question_id 全部不在当前 QCore；当前 169 道 published 题命中 **0** | 练习页 subject/paper 显示“未映射”；旧 qid map 未重建 | **P0** |
| 5 | 题目图片 / 资产 | **PARTIAL（P1）** | published 题 distinct assets 185；`asset-map-175.json` 命中 93，**92 未命中**；样例 2 个 asset 可正常从 :8812 返回 200 | 未入白名单的图片在 DeepTutor 显示 unresolved | **P1** |
| 6 | Question → Knowledge Node / Structure | **NOT_IMPLEMENTED（P0）** | QCore 11 张表无知识映射表；`AITUTORS-QCORE-DEEPTUTOR-KNOWLEDGE-CONTRACT-V1.json` 状态 `design_only`；`KNOWLEDGE-CORE-V1.json` 状态 `core_only_no_schema_implementation` | 没有 QuestionNodeMapping、primary/secondary/supporting 角色、mapping_version | **P0** |
| 7 | 知识基线被业务消费 | **BLOCKED（P0）** | `v0.1_usable` 7,230/12,744/5,056 存在；QCore/DeepTutor Python 代码中无 `v0.1_usable`、`kfch:` 引用；DeepTutor mastery 路径只有 1 个手工 KP “氧化还原反应”，`source_grounded:false` | 知识体系目前是离线资产，不是业务运行时事实源 | **P0** |
| 8 | Practice → Attempt / Submission | **PARTIAL（P0/P1）** | `qc_quiz_attempts` 10 条、`qc_learning_evidence` 10 条、`qc_repetition_state` 6 条 | 10 条 attempt 的 6 个 question_id **全部不在当前 QCore**；当前 169 题没有一条真实学生 attempt | **P0** |
| 9 | Attempt → 判分 / 错题 | **BLOCKED（P0）** | 10 条 evidence 全部 `result=ungraded`、`grade_reason=review_only_no_reference`；`qc_error_records=0`；`assessment_attempts=0` | 没有官方判分、错题、正确率；QCore 193 revisions 的 answer/explanation visibility 全部 `review_only` | **P0** |
| 10 | 错题 → SRS | **PARTIAL（P1）** | `qc_repetition_state` 6 条，含 due_at/interval/ease | 仅自评调度；引用旧题 ID；`practice/summary` 对 QCore 返回 0，SRS 未进入统一练习摘要 | **P1** |
| 11 | Learning Evidence → Mastery | **BLOCKED（P0）** | `mastery_paths=1`（qcore-practice）；`mastery_learning_evidence=0`；`mastery_events` 有 14 条但 mastery 0；路径 `source_grounded:false`、仅 1 KP | 证据未投影为掌握度；无 question→KP 映射；路径是测试/手工种子 | **P0** |
| 12 | Mastery → Recommendation / 学习路径 | **BLOCKED（P0）** | `/api/mastery-paths/progress` 返回 1 个 path、1 KP、avg_mastery 0、next action `probe` | 没有基于真实掌握度的推荐；仅占位路径 | **P0** |
| 13 | Book / 课程内容消费 | **MISSING（P1）** | `/api/books` 返回 `{"books":[]}`；`library_files=0`；`notebooks statistics=0` | QCore 题目没有进入 Book/课程内容层 | **P1** |
| 14 | QCore 练习聚合 / 分析 | **BROKEN（P1）** | `/api/question-notebook/practice/summary` 返回 0；`analytics` 30 天全 0；但 `qc_*` 有 10 条记录 | QCore 学习记录未纳入 notebook practice 聚合/分析 | **P1** |
| 15 | TSC / Teaching Lesson | **PARTIAL（P1）** | TSC catalog 169；bundle 单题 200；lesson 页 200；仅支持 single_choice/multi_choice/fill_blank（70+22+13=105/169） | 64 题（reading 11、essay 4、cloze 2、grammar_fill 2、seven_to_five 2、short_answer 43）无教学脚本；TSC 进程启动于 11-26，当前代码 11-30 | **P1** |
| 16 | 拍照搜题 → 题目 / 用户错题 | **PARTIAL（P2）** | TSC 40 个 job：32 succeeded、6 OCR failed、2 search failed；32 个结果中 14 high_confidence、14 low_confidence、4 ambiguous | 结果只到 TSC/QCore teach 页面，未写入 practice/notebook/attempt；拍照题不进入后续学习闭环 | **P2** |
| 17 | 学生端浏览器体验 | **NOT_RUNNING（P1 验证缺口）** | 3782 未监听；DeepTutor 后端/ TSC 进程启动时间早于当前代码 | 无法在本轮做真实浏览器点击；API 级验证不等同 UI 验收 | **P1** |
| 18 | 运行版本一致性 | **PARTIAL（P1）** | 8002 启动 2026-11-25；TSC 8820 启动 2026-11-26；当前工作区代码 2026-11-30；TSC `/health` 仍返回旧字段 | 线上进程未加载当前代码；业务验证结果不能直接代表最新代码 | **P1** |

## 3. 已成立的部分

1. **题目生产链有真实证据**：193 candidates/revisions、796 evidence、169 published；抽查 source Markdown hash 与 evidence 记录一致。
2. **QCore → DeepTutor 读取链成立**：Student API 169 条，DeepTutor 代理 169 条，详情结构完整（4 bodies + 2 assets）。
3. **TSC 对当前 QCore 快照覆盖完整**：catalog 169 与当前 published revision 逐一匹配，0 missing/0 stale；单题 bundle 与 Interactive Lesson 可返回 200。
4. **拍照 OCR 本身有历史成功样本**：32/40 job succeeded，14 个 high_confidence。
5. **QCore 发布边界正确**：169 published / 6 incomplete not_ready；未发布题未进入 Student API。
6. **知识基线本身完整**：9 科、7,230/12,744/5,056，manifest 哈希稳定。

## 4. 核心断点（P0 汇总）

### P0-1 当前题目没有知识映射
QCore 没有 QuestionNodeMapping 表/字段；知识契约仍是 `design_only`。因此系统无法回答“这道题考什么、对应哪一章、关联哪些知识”。

### P0-2 当前题目没有真实练习/判分闭环
QCore 全部 answer/explanation 是 `review_only`。DeepTutor 的 QCore practice 明确“无参考答案下发”，提交只写 `ungraded` evidence；`qc_error_records=0`，没有错题、正确率、掌握度。

### P0-3 现有学习数据是旧题 ID
10 条 attempt 的 6 个 question_id 全部不在当前 QCore；qid-map 9 条也全部不在当前 QCore。当前 169 题没有任何真实 attempt。这不是“数据少”，而是**身份链断裂**。

### P0-4 Mastery/推荐是占位
`qcore-practice` 只有 1 个手工 KP，`mastery_learning_evidence=0`，`avg_mastery=0`，next action 是 probe。没有基于真实题目的掌握度或推荐。

## 5. P1 / P2 / P3 缺口

### P1
- qid-map 重建：169 题 → subject/paper/printed_number/revision。
- asset-map 补齐：92/185 published assets 未映射。
- QCore 学习记录纳入 `practice/summary`、`analytics`、notebook/SRS 聚合。
- Book/课程内容层接入 QCore。
- TSC 支持 reading/essay/cloze/grammar_fill/seven_to_five/short_answer（当前 64/169 无教学脚本）。
- 重启 8002/TSC 到当前代码，再做一次真实 UI/接口验收。
- 六科题目 vs 九科知识：history/geography/politics 无 QCore 题目，知识体系覆盖不完整。

### P2
- 拍照搜题结果写入 practice/attempt/notebook，而不是只停留在 teach 页面。
- QCore teach 与 practice 统一入口；Teaching Lesson 完成后写学习证据。
- 12 份输入 PDF 中 `2023全国II卷语文` 未进入当前 QCore（11 source docs）；补齐或明确排除。
- 启动 3782 前端，做浏览器级 E2E。

### P3
- 性能、UI、推荐解释性、错题本体验。

## 6. 建议的下一阶段顺序

1. **P0-3 先修身份链**：用当前 169 题重建 qid-map，清理/隔离旧 attempt（不覆盖历史，标 legacy），让新练习写到当前题 ID。
2. **P0-2 判分策略**：确定 QCore 哪些题可 `student_after_submit` 或由 DeepTutor 做官方判分；没有答案释放就没有错题/正确率。
3. **P0-1 知识映射**：按已设计的 QuestionNodeMapping 契约落最小表/接口，先做化学/数学单科 pilot，不一次性九科全量。
4. **P0-4 Mastery**：在 question→node→evidence 三元组成立后，再把 evidence 投影到 mastery；不要用 LLM 泛评替代。
5. **P1 体验/覆盖**：asset-map、Book、TSC 题型、QCore 六科补齐。
6. **P2 拍照闭环**：匹配结果写入用户题目/练习。
7. **最后**：启动 3782 + 当前代码，做一次真实浏览器 E2E。

## 7. 本轮未做

- 未修改 QCore/DeepTutor/TSC 代码；未重新生成 qid-map/asset-map。
- 未写入任何生产数据库；未创建用户 attempt。
- 未启动 3782 前端；未做浏览器点击。
- 未重跑 PDF→OCR→Manifest 全链（只核验现有证据 hash）。
- 未修改 V0.1-usable。
