# PBA END-TO-END-BUSINESS-FLOW-ACCEPTANCE MIMO 独立复核报告

- 任务对象：`AITUTORS-END-TO-END-BUSINESS-FLOW-ACCEPTANCE-01`
- 报告：`docs/business-flow/AITUTORS-END-TO-END-BUSINESS-FLOW-ACCEPTANCE-01.md`
- 状态地图：`docs/business-flow/AITUTORS-END-TO-END-BUSINESS-FLOW-STATUS-MAP.json`
- 复核方：MIMO（只读；PG 只读查询 + 本地 SQLite/文件对照）
- 日期：2026-11-30
- **总判：`PASS` — 盘点结论与 P0 断点成立，可作为下阶段建设依据；非「业务已闭环」验收**

---

## 0. 一句话结论

**「题目生产 + QCore→Student API→DT 列表/详情」已用生产库独立证实；「做题→判分→错题→掌握度→推荐」四条 P0 断点全部在真实数据上复现。报告未把 Mock/单测冒充业务闭环，边界（只读、不改 V0.1-usable）成立。**

---

## 1. 生产库独立重算（`qcore_six_subject_accept_01` @ 127.0.0.1:55432）

| 指标 | DSH | MIMO 只读 psql | 结果 |
|---|---:|---:|---|
| `qcore_questions` | 175 | **175** | PASS |
| `qcore_revisions` | 193 | **193** | PASS |
| `qcore_state_history` | 585 | **585** | PASS |
| `qcore_candidates` | 193 | **193** | PASS |
| `qcore_evidence_records` | 796 | **796** | PASS |
| `qcore_question_instances` | 175 | **175** | PASS |
| 最新 state：published/approved/complete | 169 | **169** | PASS |
| 最新 state：unpublished/not_ready | 6 | **6** | PASS |
| `answer_visibility` / `explanation_visibility` | 全 `review_only` | **193/193 = review_only** | PASS |
| 知识映射表（knowledge/node/mapping） | 无 | **0 张**（全表仅 11 张 qcore_* + alembic） | PASS |

**发布边界**：6 道 not_ready 不在 published 集合——与「未发布不进学生面」一致。

---

## 2. 四条 P0 — 全部独立证实

### P0-1 题目身份链断裂 — **CONFIRMED**

| 检查 | 结果 |
|---|---|
| `qid-map-g4.json` entries | **9**（结构 `entries` dict） |
| 9 个 question_id ∈ 当前 `qcore_questions` | **0** |
| 9 个 question_id ∈ `qcore_question_instances` | **0** |
| 当前 published 样例 ID | `b42aeaca-…` 等，与 map **完全不同 UUID 空间** |
| `qc_quiz_attempts` | **10 行 / 6 个 distinct question_id** |
| 6 个 attempt qid ∈ 当前 QCore | **0**（与 map 共用旧 ID 空间；attempt ∩ map = 全部 6 个） |

**结论**：当前 169 题与练习元数据/历史 attempt **身份链断裂**成立；旧学习数据不能计入当前题闭环。

### P0-2 无判分 / 答案不释放 / 无错题 — **CONFIRMED**

| 检查 | 结果 |
|---|---|
| 193 revisions answer/explanation visibility | **全 `review_only`**（含 answers[] 内嵌 visibility） |
| `qc_learning_evidence` | **10**，payload 含 `result: ungraded`、`grade_reason: review_only_no_reference` |
| `qc_error_records` | **0** |
| `assessment_attempts` | **0** |
| 代码侧 | `qc_learning.py` 固定 ungraded / review_only_no_reference（与数据一致） |

**结论**：学生可自评记录，但**无官方判分、无错题、无正确率**；与「自检非判分学习」定性一致。  
（注：QCore **库内有答案文本**，只是 visibility=review_only 不向学生释放——属策略/链路问题，不是「没有答案数据」。）

### P0-3 Question→Knowledge 映射不存在 — **CONFIRMED**

| 检查 | 结果 |
|---|---|
| QCore 表 | **无** QuestionNodeMapping / knowledge / node 表 |
| `AITUTORS-QCORE-DEEPTUTOR-KNOWLEDGE-CONTRACT-V1.json` | **`design_only`** |
| `…KNOWLEDGE-CORE-V1.json` | **`core_only_no_schema_implementation`** |
| QCore / DeepTutor Python 引用 `v0.1_usable` / `kfch:` | **0 命中** |

**结论**：7,230 节点等为**离线资产**，运行时未消费——成立。

### P0-4 Mastery / 推荐占位 — **CONFIRMED**

生产 `mastery.sqlite3`（`data/user/workspace/learning/mastery/`）：

| 检查 | 结果 |
|---|---|
| `mastery_paths` | **1**（`qcore-practice`） |
| `mastery_learning_evidence` | **0** |
| `mastery_events` | 14（非掌握度投影） |
| 模块/ KP | 「新模块 1」→ **「氧化还原反应」×1** |
| `source_grounded` | **false** |
| topic_meta goal | 空字符串 |

**结论**：占位路径成立；无 question→node→evidence 投影则不可能有真实 Mastery/推荐。

---

## 3. 已成立链路（抽样）

| 环节 | 证据 |
|---|---|
| QCore→DT | 生产 169 published；端口探测 **8811 关闭**（临时 API 已停）、**8002/8820/8821 开**、**3782 关**——与报告一致 |
| evidence 源 | 796 条与报告一致；revision payload 内 evidence 指向 `runs/qcore_six_subject_accept_01/...md` + content_hash |
| V0.1-usable | manifest SHA **`56076aee…4598ea` MATCH** |
| asset-map | `asset-map-175.json` entries **93**（与 93 命中一致；92 未映射为 185−92 口径，MIMO 未重算 distinct assets 全量） |
| 知识契约状态 | design_only / core_only 如上 |

**未在本轮 MIMO 重跑**：DT 代理 169 联调（8811 已停）、TSC catalog 169 全量比对、796 条 hash 全量、12 PDF 链路——与「只读短核」边界一致；**不削弱 P0 结论**（P0 不依赖这些）。

---

## 4. 文档一致性（小项）

| 项 | 说明 |
|---|---|
| MD 表 S01 vs status map | MD 写 **PASS（证据存在）**，JSON 写 **PARTIAL**（未全量重跑）——语义同向，**标签不一致**，建议统一为 PARTIAL 或「PASS-with-scope」 |
| P0 计数 | JSON `p0_blockers: 7`（按 stage 计）vs MD §4 四条主题——**内容一致、粒度不同**，可接受 |
| P0 编号顺序 | 用户摘要 P0-1=身份 vs MD §4 P0-1=知识映射——**主题都在，编号顺序不同**，归档时建议以 status map `S04/S06/S08/S09/S11/S12` 为准 |

不影响 P0 实质判断。

---

## 5. 边界 — **PASS**

- 只读盘点声明与行为一致（MIMO 亦只读；未写生产库）。  
- **未改** V0.1-usable（hash 未变）。  
- **未改** QCore/DT/TSC 业务代码（本轮验证范围）。  
- 未把单元测试/Mock 写成业务闭环通过。

---

## 6. 分项裁决

| 分项 | 裁决 |
|---|---|
| 生产计数与发布状态 | **PASS**（独立 psql 全对） |
| P0-1 身份链 | **PASS（断点证实）** |
| P0-2 判分/错题 | **PASS（断点证实）** |
| P0-3 知识映射 | **PASS（未实现证实）** |
| P0-4 Mastery | **PASS（占位证实）** |
| 已通链路定性 | **PASS**（在已测范围内） |
| 报告方法与边界 | **PASS** |
| 文档小不一致 | **非阻断**（§4） |
| **总判** | **`PASS`（业务状态盘点有效）** |

**明确**：本 PASS ≠ 「学生完整学习闭环已验收」；恰相反——**闭环未建成**已被可靠证明。

---

## 7. 给 Owner

1. **采纳**本盘点为下阶段输入；四 P0 + P1/P2 清单可信。  
2. 建设顺序与 Owner 此前一致仍成立：**身份链 → 判分策略 → 最小 Q–K 映射 pilot → Mastery 投影 → Book/TSC/拍照 → 浏览器 E2E**。  
3. 下一轮任务书可直接引用本报告 + status map 的 `S04/S06/S08/S09/S11/S12` 作为 P0 范围。  
4. MIMO 不代修业务代码；修复令另发。

---

## 8. MIMO 工作声明

- 只读：生产 PG（Docker psql）、`chat_history.db`、`mastery.sqlite3`、qid/asset map、知识契约、代码 grep、端口探测、V0.1-usable hash。  
- 脚本：`AITutors/_dsh/mimo_verify/e2e_*.py`。  
- 未启动 Student API、未改数据、未重跑 OCR/全链。  

```text
MIMO_VERDICT = PASS (inventory valid)
QCORE = 175/193/585; published=169; not_ready=6; visibility=review_only 193/193
P0_IDENTITY = CONFIRMED (qid-map9 ∩ QCore=0; attempts6 ∩ QCore=0)
P0_GRADING = CONFIRMED (ungraded10; error=0; assessment=0)
P0_KNOWLEDGE = CONFIRMED (no mapping tables; contracts design_only)
P0_MASTERY = CONFIRMED (1 path; evidence=0; source_grounded=false)
V01_USABLE = hash intact
BUSINESS_LOOP = NOT_CLOSED (by design of findings)
```

**停等 Owner 依据本盘点下发下阶段建设执行令。**
