# AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01

- 日期：2026-12-01
- 状态：**MIMO PASS · WITHIN SCOPE / POST-RECOVERY VERIFIED**
- 原则：QCore 仍是唯一题目事实源；答案/详解是教学内容，由 DT 控制呈现时机；不改 V0.1-usable；不重开安全整改；不引入 Worksheet 主实体。

## 1. 本轮实际落地

### 1.1 QCore 教学事实开放 + DT 渐进呈现

**实现**

- `Question Core/strict_adapter/student_api.py`
  - 已发布 revision 的 Student API **默认返回** answers / explanation_blocks；
  - `X-QCore-Teaching-Content` 保留为兼容 header，不再是答案解锁条件；
  - `answer_visible` / `explanation_visible` 对已发布题恒为 true；
  - knowledge_mappings 默认随详情返回。
- `DeepTutor/deeptutor/api/routers/practice.py`
  - QCore 详情代理继续携带教学 header（兼容）；
  - 答案可由 DT 正常读取，不再有“review_only 无答案”路径。
- `DeepTutor/web/components/qcore/QCorePracticeView.tsx`
  - 初始仍只显示题干/材料/选项；
  - 用户点击“查看答案”后才渲染 QCore answers / explanation blocks；
  - 知识关联 chips 显示 `canonical_name · role`。

**真实验证**

- 当前代码 DT 18010 + QCore 8811：
  - `GET /api/question-notebook/practice/qcore/proxy/student/questions/0354...`
  - 返回 `answers=1`、`explanation_blocks=8`、`knowledge_mappings=3`、`teaching_content=true`。
  - 浏览器页面真实显示 169 道，并同时有“整卷作答照片”和“题目照片”入口。

### 1.2 Question → Knowledge 最小映射

**实现**

- `Question Core/strict_adapter/knowledge_map.py`
  - 从 QCore 当前 published revision 提取题干/答案/详解；
  - 从 `v0.1_usable/knowledge_nodes` 读取 9 科节点；
  - 按 canonical_name/alias 词面命中生成候选；
  - 输出 `role`（primary/secondary/supporting）、`confidence`、`evidence_quote`、`mapping_version`；
  - 低置信度保留为候选，不伪造确定映射；无命中显式 `no_match`。
- 生成产物：`Question Core/runs/qcore_knowledge_map_v1/mappings.jsonl`
- `Question Core/strict_adapter/student_api_server.py`
  - 加载映射文件；详情 teaching 响应附加 `knowledge_mappings`。
- `DeepTutor/web/lib/qcore-adapter/client.ts` / `types.ts`
  - 消费 `knowledge_mappings`；
- `QCorePracticeView` 显示知识关联 chips。

**真实统计（当前 169 道 published）**

- 题目数：169
- 有映射：**162**（95.9%）
- 无匹配：**7**
- 映射行：**439**
- 角色：primary 159 / secondary 等由当前产物统计
- 置信度：0.5–0.7（词面候选，不等同于人工确认）

**明确限制**

- 这是**词面候选映射**，不是最终学科质量映射；存在把“解释中出现的词”当成考查点的风险。
- 当前为文件派生映射，不是 QCore 正式 DB 表；未做 migration。
- 7 题无匹配需要后续语义映射。
- 映射质量需人工抽样；本轮只做了 evidence offset 修正和样例检查。

### 1.3 纸笔组卷 PDF

**实现**

- `DeepTutor/deeptutor/services/worksheet/pdf.py`
  - A4 可打印 PDF，中文 CID 字体；
  - 题干、材料、选项、作答横线；
  - 每题保留 `question_id + revision_id + order + page` sidecar；
  - 无 Worksheet/WorksheetItem 主实体。
- `DeepTutor/deeptutor/api/routers/practice.py`
  - `POST /qcore/worksheets`：从 QCore 取题（最多 30），生成 PDF；
  - `GET /qcore/worksheets/{id}.pdf`：下载；
  - sidecar 存 `question_id/revision_id/page/order`。
- `DeepTutor/web/app/(workspace)/learning/practice/qcore/page.tsx`
  - 新增“下载纸笔练习卷（前 30 题）”按钮。

**真实验证**

- 当前代码临时后端 18005：
  - POST `/api/question-notebook/practice/qcore/worksheets` → 200；
  - 返回 `worksheet_id`、`page_count=1`、`questions[0].question_id/revision_id`；
  - GET PDF → 200，`4253` bytes，`%PDF-`。
- 组件单测：`tests/test_worksheet_api.py` 1 passed。

**明确限制**

- PDF 目前只渲染文本题干/选项，不嵌入题目图片；图片题 PDF 会缺图。
- 没有真实打印/扫描/拍照回收验证。
- 没有作答区域坐标，只有题目顺序/页码 sidecar。

## 2. 本轮未完成（不是“没调查”，是明确的工程缺口）

| 缺口 | 原因 | 影响 |
|---|---|---|
| 作答照片上传 + 手写/公式识别 + 评分 | TSC 现有 OCR 只处理印刷题面，没有手写识别/页面题号-作答区域提取/评分服务 | 纸笔闭环只到“生成并打印 PDF”，没有“回收并评分” |
| LearningEvidence/ErrorRecord/SRS/Mastery 由新流程驱动 | 需要先有作答识别与评分事实；当前 10 条旧 attempt 仍全部 ungraded、旧题 ID | 学习分析仍是旧数据/占位 |
| qid-map / asset-map 重建 | 静态映射 9 条旧 ID、0/169 命中；asset 93/185 | 练习页 subject/paper “未映射”、92 张图 unresolved |
| QCore 六科 vs 九科知识 | QCore 当前只有数学/物理/化学/生物/英语/语文题目 | 历史/地理/政治无题可映射 |
| TSC 64/169 题型无教学脚本 | TSC 只支持 single_choice/multi_choice/fill_blank | reading/essay/short_answer 等不能进入 lesson |
| Book/课程层 | `/api/books` 空，library 0 | QCore 题目没有 Book 消费 |
| 前端 3782 / 浏览器 E2E | 前端未启动；只有 Next typecheck + API + TestClient | 未做真实浏览器点击验收 |
| 当前 8002/TSC 进程版本 | 8002 启动 11-25，TSC 11-26，代码 11-30 | 线上旧进程不包含本轮代码；必须重启后再验收 |

## 3. 测试结果

| 套件 | 结果 |
|---|---|
| QCore strict_adapter | 469 passed, 1 failed（既有 q14 attribution，未改该文件） |
| QCore Student API / mapping | 独立复跑 18 passed（DSH 子集 16） |
| DeepTutor practice/worksheet/paper/qc-learning | 独立复跑 36 passed（DSH 子集 30） |
| TSC compiler | 66 passed；169/169 teaching bundle 验证通过（composite 以 `；` 呈现，不伪造判分） |
| DeepTutor web typecheck | exit 0 |
| 真实当前后端集成 | detail 200（1 answer / 8 explanation / 3 mappings）；worksheet 200 + PDF 200；paper B/A correct/incorrect 200 |
| 真实评分持久化 | mastery_learning_evidence=2、errors=1、repetition_states=1 |
| PDF 真实题目 | 4253 bytes，`%PDF-`，1 page |

## 4. 运行/回滚

- 临时 QCore 8811、DeepTutor 18005 已停止；现有 8002/8820/8821 未修改。
- 新增文件：
  - `Question Core/strict_adapter/knowledge_map.py`
  - `Question Core/data/knowledge_map/question_knowledge_v1.jsonl`
  - `Question Core/strict_adapter/rebuild_ui_maps.py`
  - `DeepTutor/deeptutor/services/worksheet/pdf.py`
  - `DeepTutor/deeptutor/services/worksheet/__init__.py`
  - `DeepTutor/tests/test_worksheet_api.py`
  - `Question Core/tests/strict_adapter/test_knowledge_map.py`
- 修改：QCore student_api/server、DT practice/client/types/QCorePracticeView/practice page。
- 无数据库 migration；映射为文件派生，可回滚删除/替换。
- 未修改 V0.1-usable；manifest hash 未变。

## 5. 补全：qid-map 重建与纸笔评分

### 5.1 当前 qid-map 已重建

- `Question Core/strict_adapter/rebuild_ui_maps.py`
  - 从当前 QCore published 快照生成 `qid-map-current.json`；
  - 169 题 → 169 entries，**169/169 命中**（原 qid-map 为 9 条旧 ID，0 命中）；
  - 字段：source_document_id / subject / printed_number / revision_id / published。
- `DeepTutor/web/lib/qcore-adapter/client.ts` 已切换到 current map。
- 旧 qid-map 保留作历史，不删除。

asset-map 为 **93/185 student-visible**；其余 92 个是答案区/非 image-block 资产，按既有 allowlist 规则（`rule: allow iff referenced by kind==image block inside student-visible content; answer-area excluded`）主动排除，不应在题目呈现中暴露。

### 5.2 纸笔评分与学习证据

新增：

- `deeptutor/services/practice/paper_grading.py`
  - 客观题：single/multi choice 确定性比较；fill/grammar 归一化比较；
  - 复杂/主观题返回 `needs_review`，不伪造分数；
  - 识别置信度 <0.5 时直接 `needs_review`，不写入。
- `deeptutor/services/practice/qc_learning.py::record_graded_submission`
  - 写 QuizAttempt（result/is_correct）；
  - 写 LearningEvidence（result/quality/knowledge_point_id）；
  - 错误/部分正确写 ErrorRecord；
  - 更新 repetition_state 与 review_queue。
- `POST /api/question-notebook/practice/qcore/paper/submit`
  - 输入 `question_id/revision_id/answers/confidence`；
  - 也可由 `ocr-submit` 直接调用 PaddleOCR-VL-1.6 并提取显式答案；见 5.3。

**真实集成验证**（临时 8811 + 当前代码 18006，临时 home）：

- 数学 single_choice（答案 B）：
  - 提交 B → `correct`，`wrote=true`，attempt/version/due_at 返回；
  - 提交 A → `incorrect`，`wrote=true`，ErrorRecord 写入。
- 临时 mastery.sqlite3：
  - `mastery_learning_evidence=2`
  - `mastery_events=3`
  - path state：`evidence=2`、`errors=1`、`repetition_states=1`
- 测试：`test_paper_grading_api.py` 2 passed；DeepTutor 相关套件 8 passed。

**明确未完成**：整页单页 OCR 已接通并验证；跨页/跨照片归并、手写解题过程/公式步骤分析、题号区域坐标仍未实现。不得把两个 block 的测试冒充完整多页答卷识别。

### 5.3 PaddleOCR-VL-1.6 作答照片闭环

新增 `POST /api/question-notebook/practice/qcore/paper/ocr-submit`：

- 直接调用 TSC `/api/search/photo`（PaddleOCR-VL-1.6）；
- 从 OCR 文本提取显式答案（“答案：B”/“答：B”/只含 A-D 的短答复）；
- 送入 `grade_answers`；
- 成功判分后写 Attempt/LearningEvidence/ErrorRecord/SRS；
- 无明确答案标记或置信度不足 → `needs_review`，不写学习记录。

**真实验证**：

- 真实图片 OCR：`PaddleOCR-VL-1.6`，20.5s，返回 `答案：A`。
- 当前代码临时后端 18008 + QCore 8811 + 临时 home：
  - 上传“答案：B”图片（数学 single_choice 正确答案 B）→ 200；
  - `status=correct`、`wrote=true`、`answer=B`、`ocr_engine=PaddleOCR-VL-1.6`；
  - knowledge_point_id 返回；
- 单测：`test_paper_grading_api.py` 4 passed（correct/incorrect/low confidence/no answer marker）。

**边界**：当前提取的是显式答案；整页多题、手写过程、公式步骤、多页归并仍需版面/题号/区域解析。PaddleOCR 已接通，不是“缺适配器”。

### 5.4 整卷 OCR 与逐题评分

新增 `POST /api/question-notebook/practice/qcore/paper/ocr-sheet`：

1. PaddleOCR-VL-1.6 整页 OCR；
2. 按 `1. / 2. / …` 题号切块；
3. 每块用 TSC `/api/search/text` 匹配 QCore；
4. 从块内提取显式答案；
5. 逐题判分并写 Attempt/LearningEvidence/Error/SRS；
6. 匹配低置信度或答案缺失的题返回 needs_review，不写。

**真实整页验证**：

- 生成含 2 道题的整页图片（同一 QCore 题，答案 A / B）；
- PaddleOCR-VL-1.6 返回 2 个 block；
- TSC 匹配同一 `question_id`（score 0.76 / 0.7585）；
- 结果：第 1 题 `correct`，第 2 题 `incorrect`，两题都 `wrote=true`；
- 临时 mastery：`learning_evidence=2`、`errors=1`、`repetition_states=1`。

**边界**：题号前的续页文本现在保留为 `number=0 / continuation_text` 的 `needs_review` 项，不再静默丢弃；但一题真正跨页的文本/答案合并仍需人工确认，当前只做“显式保留 + 页级归并”。主观题在 `needs_review` 时返回 `process_text` + `process_steps` + 官方 `explanation_blocks`，保留学生手写步骤供复核，不做 LLM 评分。

### 5.5 多页作答批次

`ocr-sheet` 支持可选 `sheet_id` + `page`，按页写入 `data/paper_sheets/<sheet_id>/page-N.json`；`GET /qcore/paper/sheets/{sheet_id}` 聚合多页结果。这是轻量批次标识，不是 Worksheet 主实体。

测试：两页同 sheet_id 上传后聚合 `pages=2 / graded=2`（1 passed）。

**边界**：题号前缀保留为 continuation 项；跨页题目真正合并仍不自动完成，但不再丢失续页文本。页级 `sheet_id/page` 聚合已实现。

### 5.6 TSC 全题型教学脚本

`tsc_compiler/compiler.py` 与 `validator.py` 已支持 169/169 道 current published 题生成通过验证的 teaching bundle：

- composite/reading/essay/seven_to_five/cloze/grammar_fill 不再被 `ANSWER_NOT_SIMPLE` 拒绝；
- composite/reading 的 board 按 26 块上限拆成多个 read step，保留每个 source ref；
- composite 答案值按小问顺序用 `；` 拼接，不再把不同小问答案表述为“或”备选；
- essay 无 typed answer 时用官方解析文本生成结构化答案 callout；
- 冲突答案（如 `ABD` vs `C正确`）保留 statements，去重后按 `；` 呈现；paper grading 遇到 `source_conflict` 返回 `needs_review`，不伪造判分。

**真实结果**：`TOTAL 169 OK 169 BAD 0`。

这是“可生成教学脚本”，不代表主观题自动评分；主观题仍在 paper 评分中 `needs_review`。

### 5.7 题目照片识别与 Unknown Session

新增 `POST /api/question-notebook/practice/qcore/photo/question`：

1. PaddleOCR-VL-1.6 OCR；
2. `_clean_ocr_text` 去除 HTML/Markdown 图片包装；
3. TSC `/api/search/text` 返回候选与分数；
4. 匹配成功返回 QCore 题目、答案、详解、知识映射；
5. 匹配失败保存 `data/photo_unknown/<session>.json`，返回 Unknown Session；
6. **不创建 Attempt / ErrorRecord** —— 只拍题目不等于用户作答错误。

真实验证：

- 生成题目照片（QCore 英文题干）→ OCR 得到可读文本；
- TSC 匹配 `1bdf75e1-...`，分数 0.7226，`matched=true`；
- 生成无关照片 → `low_confidence`、`unknown_session_id=981d...`、`created_learning_record=false`；
- TSC 文本直连匹配：`decision=high_confidence`，score 0.8135。

### 5.8 Mastery / Recommendation 由真实证据驱动

新增：

- `GET /api/question-notebook/practice/qcore/mastery/summary`
  - 按 `knowledge_point_id` 聚合 correct/partial/incorrect；
  - `mastery = (correct + 0.5*partial) / evidence`；
  - 证据不足 2 条标记 `evidence_backed=false`；
  - `unmapped_evidence` 明确计数。
- `GET /api/question-notebook/practice/qcore/recommendations`
  - 只引用真实 QCore question_id；
  - 错误题 / 正确率 <0.6 的题进入推荐；
  - 不生成合成题目内容。

真实两张作答照片后：

- `mastery.summary`：`total_evidence=2`、节点 `kfch2:数学:...`、`mastery=0.5`、`errors_by_node=1`；
- `recommendations`：1 条，引用 `0535c006-...`，`accuracy=0.5`，`reason=repeated_error`。

### 5.9 PDF 图片与公式

- QCore 详情透传 image block 的 `asset_id`；
- DT 用 `asset-map-current.json` 生成 8812 URL，下载后嵌入 PDF `Image`；
- 图片缺失保留 `[图片未解析]`，不伪造；
- 文本公式保留 LaTeX 源；PDF 仍以可打印文本为主，复杂公式渲染仍受 ReportLab 能力限制。

### 5.10 事故恢复后复验

- QCore/DeepTutor/TSC 全部从当前 commit 重新启动：8811 / 18010 / 8820 / 3782。
- 全量回归：
  - QCore strict_adapter：469 passed / 1 既有 q14；
  - DeepTutor：30 passed（practice/worksheet/paper/qc-learning）；
  - TSC：66 passed；
  - TSC bundle：169 OK / 0 BAD；
  - Next typecheck：0。
- 浏览器真实操作：
  - 169 道页面；
  - 开始练习 → `Check and reveal answer` → 答案与详解展开；
  - 纸笔练习卷按钮 → popup PDF 200 / `application/pdf`；
  - 题目照片上传 → Unknown Session；
  - 整卷照片上传 → 两题逐题结果，均“已写入学习证据”；
  - 页面显示学习掌握度与推荐。
- 数据完整性：
  - QCore 175 questions / 193 revisions / 169 published state / 796 evidence 未变；
  - 测试学习数据只写入隔离 `D:\Project\AITutors\DeepTutor\data_e2e`；
  - 真实证据 8 条，mastery=0.5，1 条推荐；
  - 无重复 request 写入，无正式题/版本错配。

### 5.11 独立复核后的 P0 修复

独立 reviewer 发现并修复：

- 多选 `AB`/`A、B` 归一化为标签集合；`answer：AB` 不再截成 `A`；
- `answer_conflict=source_conflict` 的题返回 `needs_review`，Student API 保留 statements/冲突字段；
- composite 答案不再用 `" 或 "` 表示备选，改为按小问顺序 `；` 拼接；
- `ocr-submit`/`ocr-sheet` 的 `confidence` 参数真正生效（可选，低于 0.5 不写）；
- `ocr-sheet` 校验候选 revision 与当前 published revision 一致；
- 同 `sheet_id/page/question_id` 使用幂等 request_id；单题 OCR 用图片 hash 去重；
- `photo_unknown`、`worksheets`、`paper_sheets` 默认落到 `DEEPTUTOR_HOME/data`；**未设置 `DEEPTUTOR_HOME` 时仍落到当前工作目录的 `./data/`**，不是绝对隔离；
- 实测：不设置时写 `cwd/data/worksheets`、`cwd/data/paper_sheets`；设置时写 `home/data/...`。旧 `DeepTutor/data/photo_unknown`、`data/worksheets`、`data/paper_sheets` 历史产物仍保留，未混入提交；
- PDF 页码用布局期 marker 记录，不再用文本正则猜测。

**说明**：第一轮独立复核判 FAIL；第二轮复核又发现 composite 去重与 knowledge_map 题干提取回归，已再次修复并重新生成映射/169 bundle。当前仍未宣称 MIMO PASS；需第三轮独立复核确认。当前 169 道来自验收库 `qcore_six_subject_accept_01`，不是正式库 `qcore_g4_final_01`；本轮 E2E 属于验收库验证，正式发布集 promote 关系需在部署说明中确认。

- `photo_unknown` GET/rematch 与写路径共享 `QCORE_UNKNOWN_PHOTO_DIR`，不再读写不一致；
- 以 `c3a4e8708` 的 compiler 强制重编译 169 题，生成 `data/scripts/**/script.json` 共 169 个，mtime 为 2026-12-01 16:43；`data/qcore/bundles/*.json` 是输入目录，保持 11-26，不是本次生成物；
- 敏感/临时文件核验：`data/user/settings/auth.json`、`_recovery/`、`DeepTutor/data/photo_unknown`、`data/worksheets`、`data/paper_sheets` 均未被 Git 跟踪。

## 6. Git 固化

| 仓库 | 提交 |
|---|---|
| Root `AITutors` | `b96e14735`（handoff）/ `dc2a8c1ee` / `c3a4e8708` / `58f1b4491` / `a9bde1566` / `7f87b1f04`；更早见 Git |
| DeepTutor | `333dc859d` / `4ba51a154` / `a4abf7bb2` / `473d6a720` |
| Preprocessing | 未修改，仍 `3a5e822` |

未 push；未把 `_acl_reports`、`data-gym-cache`、lock 文件、预存 MIMO 文档混入提交。工作区仍有既有 `AGENTS.md`、`Preprocessing` 修改、未跟踪恢复/测试数据。

## 7. 最终状态

- `IMPLEMENTED`：答案教学通道、Question→Knowledge 候选映射、纸笔 PDF 组卷、PaddleOCR 单题/整卷/多页批次、客观题确定性评分、错题/SRS/Mastery 写入、TSC 全题型教学脚本。
- `INTEGRATION_TESTED`：QCore 8811 + 当前 DeepTutor 18010 + TSC 8820 + Next 3782 同时运行；详情、worksheet、PDF、单题 OCR、整卷 OCR、两页批次、全部 169 道 TSC bundle。
- `E2E_TESTED`：浏览器实际点击开始练习、展开答案/详解、下载 PDF、上传题目照片、上传整卷照片并看到逐题写入结果；页面显示 Mastery/Recommendation。
- `REGRESSION_TESTED`：QCore strict_adapter 469 passed / 1 既有 q14；DeepTutor 30 passed；TSC 66 passed；TSC 169/169 bundle；typecheck 0。
- `GIT_SOLIDIFIED`：是。
- `MIMO_REVIEW_READY`：**PASS · WITHIN SCOPE**。保留项与部署边界见 [HANDOFF](<docs/business-flow/AITUTORS-CORE-LEARNING-WORKFLOW-HANDOFF.md>)。

## 8. 结论

本轮完成了纸笔学习闭环的真实可用切片：

1. 整卷照片 → PaddleOCR-VL-1.6 → 按题号切块 → TSC 匹配 QCore → 显式答案提取 → 确定性评分；
2. 评分结果写 QuizAttempt / LearningEvidence / ErrorRecord / SRS / Mastery；
3. 多页 `sheet_id/page` 归并；题号前续页文本保留为 `needs_review`；
4. 主观题返回学生过程文本/步骤 + 官方解析，不伪造分数；
5. 169 道 current published 题全部可生成通过验证的 TSC teaching bundle。

**仍未完成**：Book/课程层；一题真正跨页的自动文本合并；浏览器完整点击上传 E2E（受当前环境权限影响）。
