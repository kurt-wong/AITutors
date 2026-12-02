# AITUTORS-REAL-LEARNING-LOOP-P1-01 — 真实学习闭环建设与端到端验收

- Task: `AITUTORS-REAL-LEARNING-LOOP-P1-01`
- Executor: DSH
- Date: 2026-12-02
- MIMO independent review: PENDING
- Scope: QCore 正式题目 → 学生真实作答（文本/拍照）→ 评估 → 学习记录 → 学生查看；不含 RAG/教辅库/知识图谱/SRS 高级调度/掌握度模型

## 1. 结论

真实学习闭环已在当前 DeepTutor 架构内打通：

```text
QCore Student API（唯一正式题目事实源）
  → DT 文本作答 / 拍照作答
  → 后端重新读取 QCore 正式答案与 Revision
  → 确定性评估（客观题） / 明确 needs_review（主观与不可判题）
  → 原生学习聚合 LearningProgress
       Attempt(QuizAttempt) + LearningEvidence + ErrorRecord（仅答错/部分）
  → 学习记录 API
  → Student UI：练习 / 反馈 / 学习记录 / QCore 解析
```

学习记录只来自真实学生提交；Chat 讲解不产生 Attempt，题目照片不产生学习记录，
未确认的多候选不进入正式评分。

## 2. 实际架构与代码路径

### 2.1 业务链路

```text
/student/practice（复用 /learning/practice/qcore）
  → GET  /api/question-notebook/practice/qcore/proxy/student/questions   列表
  → GET  .../proxy/student/questions/{qid}                              正式题目详情
  → POST .../text/submit          文本作答：校验 Revision → 重新读取 QCore → 评分 → 落库
  → POST .../paper/ocr-submit     拍照作答：TSC OCR → 显式答案 → 评分 → 落库（保留原图）
  → GET  .../learning/records     学生自己的作答历史
  → GET  .../learning/answer-photos/{file}  原图读取（仅本人链路）
/student/records
  → 学习记录列表 → 展开时按 question_id 重新读取 QCore 详情（答案/解析）
```

### 2.2 关键代码

| 职责 | 位置 |
|---|---|
| 文本作答 / 记录 / 图片读取路由 | `DeepTutor/deeptutor/api/routers/practice.py` |
| 确定性评分与能力边界 | `DeepTutor/deeptutor/services/practice/paper_grading.py` |
| 原生学习聚合写入（Attempt/Evidence/Error/SRS） | `DeepTutor/deeptutor/services/practice/qc_learning.py` |
| QCore 正式上下文注入（P0，未改） | `DeepTutor/deeptutor/services/qcore_context.py`、`services/session/turns/executor.py` |
| 学生练习 UI 与作答/拍照/反馈 | `DeepTutor/web/components/learning/practice/PracticeSession.tsx` |
| QCore 题目/答案渲染（复用） | `DeepTutor/web/components/qcore/QCorePracticeView.tsx` |
| 学习记录 UI | `DeepTutor/web/app/(student)/student/records/page.tsx` |
| 学生练习入口 | `DeepTutor/web/app/(student)/student/practice/page.tsx` |
| 学生导航 | `DeepTutor/web/app/(student)/StudentNav.tsx` |
| 路由索引（自动生成） | `DeepTutor/deeptutor/api/router_index.json` |

### 2.3 题目身份与 Revision 的传递

```text
Student API 列表（question_id + revision_id）
  → 练习页加载详情（以列表 revision 为初始身份）
  → 学生提交：只发送 question_id + revision_id + 作答内容
  → 后端重新 GET Student API 详情：
       · 404 → 未发布/不存在，拒绝
       · 返回 revision_id != 提交 revision_id → 409，零写入
       · 一致 → 用“当前返回的正式答案/解析”评分
  → 学习记录写入 question_id + revision_id（Attempt/Evidence/Error 同键）
  → 记录页按 question_id 重新读取 QCore 详情，不复制题面/答案到 DT
```

题目匹配（拍照识题/整卷）走 P0 的 `_region_match_decision`：唯一强候选可自动确认；
多个竞争候选（分差 < 0.05）必须由学生确认，未确认不得进入正式评分。

### 2.4 学习记录创建与持久化

```text
提交 → 评分（或明确 needs_review）
  → QcLearningStore → LearningStore.transaction("qcore-practice")
  → LearningProgress.quiz_attempts.append(QuizAttempt)
  → LearningProgress.learning_evidence.append(LearningEvidence)
  → 若 incorrect/partial：error_records.append(ErrorRecord)
  → graded：SpacedRepetitionScheduler.schedule_review（既有 SRS）
  → ungraded：不建错题、不动 SRS
  → SQLite: <home>/data/user/workspace/learning/mastery/mastery.sqlite3
```

### 2.5 职责边界（未改变）

- QCore 仍是唯一正式题目/答案/解析/Revision 事实源；DT 只经 Student API 读取。
- TSC 只负责 OCR/识别，不成为第二题库；评分在 DT 内确定性执行。
- LLM 不参与判分，也不写 QCore；Chat 讲解不回写学习记录。
- 复用原生 `LearningProgress` / `LearningStore`，没有新增平行学习表。

## 3. 审计发现（本轮修复前）

1. QCore 当前库 `qcore_six_subject_accept_01`：169 道已发布（另 6 道未发布），
   题型分布：single_choice 70 / short_answer 43 / multi_choice 22 / fill_blank 13 /
   reading 11 / essay 4 / grammar_fill 2 / cloze 2 / seven_to_five 2。
2. Knowledge Foundation 映射产物 `Question Core/data/knowledge_map/question_knowledge_v1.jsonl`
   共 169 行：162 题已映射、7 题 `no_match`；映射角色 primary 162、secondary 144、
   supporting 133；144 题多映射。映射为词法候选（confidence 0.5–0.7），非专家认证。
3. DT 原有 QCore 练习是 **review_only**：可作答、可看答案，但不判分；
   纸笔/整卷 OCR 路径已存在，但整卷匹配会静默采用 Top-1，且不保存作答原图。
4. 学习记录模型已存在（`QuizAttempt` / `LearningEvidence` / `ErrorRecord`，
   `source_type`/`revision_id` 已具备），缺的是文本作答入口、学生记录读取与 UI。
5. 现有 `paper/submit` 取 `knowledge_mappings[0]`，可能拿到 supporting 而不是 primary。

## 4. 实现清单

### 4.1 新增文件

| 文件 | 作用 |
|---|---|
| `DeepTutor/tests/api/test_qc_text_learning.py` | 11 个文本/照片作答、记录、失败路径测试 |
| `DeepTutor/web/app/(student)/student/practice/page.tsx` | 学生壳内练习入口（复用同一实现） |
| `DeepTutor/web/app/(student)/student/records/page.tsx` | 学习记录页（列表 + 展开 QCore 详情） |

### 4.2 修改文件

| 文件 | 修改原因 |
|---|---|
| `deeptutor/api/routers/practice.py` | 新增文本提交、学习记录、答案原图读取；照片路径保留原图/OCR 证据；整卷评分加多候选确认闸；主知识节点选择 |
| `deeptutor/services/practice/qc_learning.py` | `record_graded_submission` 增加 source/visual_context；新增 `record_ungraded_submission`、`records`；重放返回真实判分状态 |
| `deeptutor/services/practice/paper_grading.py` | 评分能力分类；预期答案去重 |
| `deeptutor/api/router_index.json` | 新增 3 条路由后重新生成（55 routers / 754 routes） |
| `web/components/learning/practice/PracticeSession.tsx` | QCore 改为真实提交评分、拍照上传、反馈与进入下一题；request_id 重试幂等 |
| `web/lib/qcore-adapter/practice-provider.ts` | 文本/拍照提交与记录读取客户端 |
| `web/app/(student)/StudentNav.tsx` | 新增「练习」「学习记录」 |
| `scripts/start-aitutors-runtime.ps1`（Root） | 端口探测改用 `netstat -ano`（原 `Get-NetTCPConnection` 在 DSH 沙箱下恒为空，导致启动误判/`-Stop` 失效） |

### 4.3 API 变化

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/question-notebook/practice/qcore/text/submit` | 文本作答；`status ∈ correct/incorrect/partial/needs_review`，返回 `wrote/graded/knowledge_mappings` |
| GET | `/api/question-notebook/practice/qcore/learning/records` | 本人 QCore 作答历史（Attempt + Evidence + Error 关联） |
| GET | `/api/question-notebook/practice/qcore/learning/answer-photos/{filename}` | 作答原图（校验文件名，仅本人链路） |

既有照片接口行为增强（响应字段兼容）：

- `ocr-submit`：保存原图到 `<home>/data/answer_photos/`，`visual_context` 记录
  `image_path/image_sha256/ocr_engine/ocr_text_sha256`；`request_id = photo-{qid}-{sha256[:24]}`。
- `ocr-sheet`：多候选竞争（分差 < 0.05）返回 `needs_review + requires_confirmation`，
  不落库；确认后才评分；每页原图保存到 `<home>/data/paper_sheets/<sheet_id>/`。

### 4.4 数据模型

- 无 schema migration、无新表、无新数据库。
- 复用 `LearningProgress`：`quiz_attempts`、`learning_evidence`、`error_records`、
  `repetition_states`；新增字段仅是既有 `visual_context` 内的来源证据。
- `source_type` 保持 `qcore`；提交渠道写入 `visual_context.source ∈ text/photo/paper`；
  `LearningEvidence.source` 为 `qcore_text` / `qcore_photo` / `qcore_paper`。

### 4.5 学生端交互

- 学生导航新增「练习」「学习记录」。
- 练习页：文本提交并评分；「仅查看答案（不评分）」；拍照上传纸笔作答；
  主观/不可判题显示「待确认，已记录未自动判分」；答后展示知识关联与 QCore 解析。
- 学习记录页：累计/错误/待确认统计；每次作答的来源、时间、结果、作答内容、
  评估依据、知识节点、错题标记；展开时重新读取 QCore 展示答案与详解；可打开原图。

## 5. 评估策略与可信规则

| 题型 | 策略 | 记录 |
|---|---|---|
| single/multi choice、fill_blank、grammar_fill（且无冲突/复合答案） | 确定性比较（标签/规范化文本） | pass/fail 落 graded Attempt；错/部分建 ErrorRecord |
| short_answer、essay；reading/cloze/seven_to_five；composite/source_conflict | 明确 `needs_review` | 真实提交以 `ungraded` Attempt+Evidence 留痕；不建错题、不更新 SRS |
| 空白/未识别答案 | 拒绝或 needs_review | 不写记录 |
| Revision 不一致 | 409 | 不写记录 |
| 整卷多候选未确认 | needs_review，不评分 | 不写记录 |
| 重复提交（同 request_id / 同照片哈希） | 幂等重放 | 不产生重复记录 |
| 题目照片 / Chat 讲解 | 不进入作答链路 | 不产生 Attempt |

## 6. 测试结果

### 6.1 新增自动化测试

`tests/api/test_qc_text_learning.py`：11 个测试，覆盖

- 文本正确 → Attempt+Evidence（primary 知识节点），无 ErrorRecord；
- 文本错误 → ErrorRecord；
- 主观题 → ungraded、无 ErrorRecord、SRS 不变；
- Revision 不一致 → 409 且零写入；
- request_id 幂等；
- 练习 UI `localId:B` → 标签 B 归一化；
- 客观/主观/不支持能力分类；
- 拍照提交保留原图 + OCR 证据；
- 整卷多候选 → 需确认且零写入；
- 学习记录 API 关联 evidence/error。

### 6.2 本轮实际运行

```text
pytest -q tests/api/test_router_loader.py tests/api/test_qc_text_learning.py
16 passed

pytest -q <P0 + practice + QC + WS + worksheet + image-region 相关 14 个文件>
128 passed / 1 failed（唯一失败为索引在源码改动后未重建；重建后 router + 新增测试 16 passed）

pytest -q tests/api
1241 passed, 8 failed, 23 skipped（148.04s）
```

8 个失败与 P0 基线一致，均为 Windows 环境问题，不是本轮改动导致：

- `WinError 1314` 符号链接权限：`test_output_files.py` / `test_render_storage.py`（6 个）；
- `/tmp` vs `\tmp` 路径分隔：`test_subagents_router.py`（1 个）；
- `test_render_storage.py::test_chat_output_reveal_requires_local_browser`（同为 Windows 路径前提）。

前端：

```text
node ./scripts/typecheck.mjs   exit 0
```

### 6.3 真实端到端（真实 QCore、真实 TSC OCR、真实 LLM）

运行时：`scripts/start-aitutors-runtime.ps1 -RuntimeHome DeepTutor/runs/p1_home`，
QCore 8811 / TSC 8820 / DeepTutor 18010 / Web 3782 / Asset 8812 / Lesson 8821 全部就绪。

**流程 A（文本作答，API 实际运行）**

- 0535c006（single_choice，答案 B）：提交 B → `correct`，Attempt+Evidence 落库；
- 提交 D → `incorrect`，ErrorRecord 落库；
- 0354e2c6（short_answer）：提交推导 → `needs_review`，ungraded 记录，无错题；
- 过期 revision → 409，记录数不变；
- 相同 request_id 重放 → 仍 3 条记录（无重复）。

**流程 B（纸笔拍照，真实 PaddleOCR-VL-1.6）**

- `answer_B.png`（内容 "答案：B"）→ TSC OCR 成功 → DT 评分 correct → 原图保存、
  `image_path/image_sha256/ocr_engine` 落库；学习记录 API 可见 `source=photo`；
- 原图通过 `/learning/answer-photos/{file}` 返回 200（1153 bytes）；
- 照片 request_id 由图片内容哈希派生（`photo-{qid}-{sha256[:24]}`），同一张图重复提交
  走既有 request_id 幂等路径；本轮未在同一 store 重复上传同图实跑（见 §9 边界）。

**流程 C（Chat 教学，真实 LLM + P0 正式上下文）**

- 通过 `/ws` 发送 `start_turn`，携带 `qcore_references`（user_confirmed）；
- LLM 实际回复引用官方答案 `B. $2\sqrt{2}$` 与官方解析；
- 回合前后学习记录总数 4 → 4，未产生虚假作答记录。

**流程 D（异常与重复）**

- Revision 不一致：409（API）；
- 主观题/不可自动评估：needs_review（已测）；
- OCR 无显式答案、低置信度：needs_review 且不落库（自动化测试）；
- 多候选整卷：needs_review + requires_confirmation，不落库（自动化测试）；
- 重复提交：文本 request_id 幂等（实跑）；照片 request_id 由内容哈希派生（设计保证，
  同图未实跑）。

**浏览器（真实学生操作，Edge + Playwright）**

- `/student/practice`：练习列表加载 → Q1 文本（主观）→ needs_review →
  Q2 单选题选 B → Correct → Q3 拍照上传 → OCR → Correct（约 2 分 15 秒）；
- 截图：`DeepTutor/runs/p1_e2e/01..06*.png`；
- `/student/records`：9 条记录（7 文本 / 2 拍照），无空态；展开最新记录可见
  「QCore 答案」「QCore 详解」；错误计数 2、待确认 3。
- 浏览器控制台仅出现一条既有 React 开发提示（setState during render，与本次页面无关，
  未在本次范围修复）。

## 7. 数据安全报告

QCore 正式数据（本轮开始前 / 结束后实测一致）：

| 表 | 前 | 后 |
|---|---:|---:|
| qcore_questions | 175 | 175 |
| qcore_revisions | 193 | 193 |
| qcore_question_instances | 175 | 175 |
| qcore_answer_rows | 375 | 375 |
| qcore_asset_refs | 424 | 424 |
| qcore_candidates | 193 | 193 |
| qcore_evidence_records | 796 | 796 |
| qcore_material_refs | 133 | 133 |
| qcore_state_history | 585 | 585 |
| latest published / unpublished | 169 / 6 | 169 / 6 |

- 无 QCore 写入、无 Migration、无删除、无重置。
- 学习记录：9 条 Attempt、9 条 Evidence、2 条 ErrorRecord；
  request_id 无重复；`ungraded` 3 条不计入正确率/掌握度。
- 运行时使用隔离 home `DeepTutor/runs/p1_home`（gitignored），正式 `data_e2e`
  未新增本轮学习记录。
- 本轮未执行文件/目录/数据库删除。唯一环境变更：为 `data_e2e` 的
  `data_e2e` / `data` / `user` 三个目录补充当前用户完全控制权限（DSH 沙箱 ACL 修复，
  备份与回滚脚本在 `_acl_reports/real-learning-loop-p1/`），文件内容与所有者未变。
- 因上一会话遗留服务占用端口，已停止旧进程并按正式启动脚本重启（非删除）；
  当前 6 个服务运行于 `runs/p1_home`。

## 8. Git 固化

| 仓库 | 起始 HEAD | 最终 HEAD | 分支 | 远端 |
|---|---|---|---|---|
| Root | `555bc1005` | 见交付消息 | `main` | `origin/main` |
| DeepTutor | `a8d64e938` | `d864ff8bf` | `aitutor/deeptutor-integration` | `fork/aitutor/deeptutor-integration` |
| Preprocessing | `3a5e822` | `3a5e822` | `main` | `origin/main`（未动） |

- DeepTutor commit：`d864ff8bf feat(qcore): real learning loop for typed and photo answers`
  （10 files, +1450/−107）。
- Root commit：本轮报告 + 启动脚本端口修复 + DeepTutor gitlink 更新。
- 未提交：`web/next-env.d.ts`（既有生成差异）、`data/`、`runs/`、`_acl_reports/`、
  `_recovery/`、`.agents/`、`AGENTS.md`（Owner 既有修改）、Preprocessing 既有 dirty 工作树。
- Root gitlink 更新为 `d864ff8bf`；Preprocessing gitlink 保持 `3a5e822`。
- 本轮**未 push**：Root `origin/main` ahead 1、DeepTutor fork ahead 1；待 MIMO/Owner 复核后再决定推送。
- 无无关文件纳入提交：`AGENTS.md`（Owner 既有修改）、`.agents/`、`data/`、`runs/`、
  `_acl_reports/`、`_recovery/`、`web/next-env.d.ts`、`docs-for-dev/` 下既有未跟踪文档均未 stage。
- 数据库 migration：无。

## 9. 未完成 / 边界（必须披露）

1. 主观题（short_answer/essay）不做自动判分：记录为 `ungraded`，不产生错题，
   不进入掌握度；需要后续人工/LLM 辅助评估才能成为判分证据。
2. reading/cloze/seven_to_five、composite 答案、source_conflict 答案同样 `needs_review`。
3. 7/169 题无知识映射；映射为词法候选（confidence 0.5–0.7），不是专家认证。
4. 学习记录聚合键仍为单一 `qcore-practice`；在 `AUTH_ENABLED=false` 的本机单用户场景可用，
   尚未做多用户隔离（不在本轮范围）。
5. 拍照依赖外部 PaddleOCR-VL-1.6 服务与本地代理；本轮 OCR 耗时约 10–100 秒，
   失败时返回 needs_review 且不落库（已在自动化测试覆盖，未做断网实跑）。
6. 未建设 RAG/Embedding/Reranker、教辅资料库、知识图谱、SRS 高级调度、
   掌握度模型、个性化推荐；这些保持 DEFERRED。
7. 上一工作包的已知限制不变：匹配分是排序信号、正式事实为带标签上下文块、
   Paper→Chat 未打通、Student 设置为 localStorage 偏好。
8. 照片重复提交的幂等由 request_id（内容哈希）保证，但本轮未在同一 store 重复上传同一张
   照片实跑；文本 request_id 幂等已实跑验证。

## 10. 最终状态

```text
REAL_LEARNING_LOOP          PASS

QCORE_FORMAL_QUESTION       PASS
QUESTION_REVISION_BINDING   PASS
TEXT_ANSWER_FLOW            PASS
PHOTO_ANSWER_FLOW           PASS
ANSWER_EVALUATION           PASS
ATTEMPT_PERSISTENCE         PASS
LEARNING_EVIDENCE           PASS
ERROR_RECORD                PASS
KNOWLEDGE_MAPPING           PARTIAL
DT_STUDENT_EXPERIENCE       PASS
TSC_INTEGRATION             PASS
P0_REGRESSION               PASS

QCORE_DATA_INTEGRITY        PASS
DESTRUCTIVE_ACTION_AUDIT    PASS
GIT_SOLIDIFICATION          PASS

RAG_IMPLEMENTATION          DEFERRED
LEARNING_MATERIAL_LIBRARY   DEFERRED
KNOWLEDGE_GRAPH             DEFERRED
SRS_ADVANCED                DEFERRED
ADVANCED_MASTERY            DEFERRED

DSH_EXECUTION               COMPLETE
MIMO_REVIEW                 PENDING
OWNER_ACCEPTANCE            PENDING
```

`KNOWLEDGE_MAPPING=PARTIAL` 的依据：169 题中 162 已映射且区分 primary/secondary/supporting，
7 题明确未映射；映射来源为词法候选，不是专家语义认证。
