# MIMO 核验：SEC-02 / FUNC-03 架构残余论证

- 对象：DSH 关于「为何不继续硬修 SEC-02 用户绑定与 FUNC-03 主实例」的论证
- 复核方：MIMO（源码对照，只读）
- 日期：2026-11-30
- **总判：论证方向 `PASS`（保留为架构残余、不纳入本轮收尾正确）；对 SEC-02「本用户 attempt」表述需更正**

---

## 0. 一句话

**「不能靠再塞一个 `user_id` 关闭 SEC-02」「确定性排序 ≠ 业务主实例」两条核心判断成立；三条关闭路径与残余风险定性基本正确。但 DSH 写的「practice 已确认当前用户的 attempt」与代码不符——`_has_submission` 未绑定调用者身份，多用户同 workspace 下风险比原文更宽。**

---

## 1. SEC-02 论证核验

### 1.1 已证实（与 DSH 一致）

| 主张 | 源码 |
|---|---|
| QCore 无调用者认证 | `student_api.py` `get_question` 无 `require_auth`/API key；仅 Header `X-QCore-Submission-Token` |
| Token 只绑 question+revision+exp | `submission_token.py` payload = `f"{question_id}\|{revision_id}\|{expires_at}"`；`submission_token_valid` 同构校验，**无 user** |
| 客户端 `submitted` 已不能解锁 | Query 已删；仅 HMAC 通过才 `submitted=True` 语义 |
| 「塞 user_id 无认证 = 安全剧场」 | **成立**：QCore 无法验证 HTTP 调用者是谁；伪造 `user_id` 与转发 token 同样过 HMAC |
| loopback 降低暴露 | 与 NV-02 / Student API 默认 `127.0.0.1` 一致 |
| 三条关闭路径 | 网关注入身份 / QCore 自建 Attempt / 答案收回 DeepTutor——均属信任模型变更，非收尾级小改 |

### 1.2 需更正（DSH 表述过强）

DSH 写：practice「查**本用户** `QcLearningStore` 的未作废 attempt」。

实际：

```text
practice._has_submission(question_id, revision_id)
  → QcLearningStore().attempts(question_id)
  → LearningStore（workspace 级）中 book_id="qcore-practice"
  → 仅按 question_id 过滤，不过滤 payload.user_id
```

- `proxy_qcore_question` 虽有 `Depends(require_auth)`（调用者须登录），但 **`payload` 未传入 `_has_submission`**。  
- `LearningStore` 文档为 **workspace-scoped**，非 per-user 表。  

**含义**：

| 部署 | 实际语义 |
|---|---|
| 单用户本机 workspace（当前默认姿态） | 近似「本用户」——workspace≈用户，DSH 结论大体可用 |
| 多用户共用同一 DeepTutor workspace | **任一用户提交 → 任一已登录用户经 proxy 可拿到解锁 token**；残余比「仅 token 转发」更宽 |

**归档要求**：架构残余说明应写成两层——  
① Token 可转发且 QCore 不认调用者（DSH 已写）；  
② Proxy 签发侧未校验「attempt 属于当前 principal」（须补记）。  
多用户隔离落地前，禁止把 `_has_submission` 描述成已完成用户绑定。

### 1.3 残余风险定性

- DSH：「已提交用户转发 5 分钟 token / 截获 + 直连 QCore」→ **对单用户 loopback 成立**。  
- MIMO 追加：同 workspace 多用户时，**未提交者也可能经合法登录 proxy 获得答案**（在有人已提交的前提下）。  
- 二者都不等于「任意学生无条件拿答案」；**标架构残余、不写已解决 = 正确**。

### 1.4 为何本轮不硬修 — **同意**

再加 `user_id` 字段不解决调用者认证；真正关闭必须改 QCore 信任边界或 Attempt 所有权，超出 `REMEDIATION` 三收尾范围，且需 Owner 先裁「QCore 是否身份感知」。与 Owner 两层基线（Source+Isolated vs Production）划分一致。

**建议小任务名（待令，非本轮）**：`SEC-02-IDENTITY-BINDING`（网关 / QCore attempt / 答案收回 三选一）——DSH 路径表可采纳；实施前应同时修 `_has_submission` 的 principal 过滤（即便方案 A 也应在 mint 前校验 attempt.owner==current user）。

---

## 2. FUNC-03 论证核验

| 主张 | 结果 |
|---|---|
| 已消除 `instances[0]` 顺序依赖 | **PASS**：`_primary_instance` 按 `source_document_id, paper_segment_id, ordinal, printed_number, instance_id` 排序 |
| 确定性 ≠ 业务主实例 | **PASS**：契约无 `is_primary` / `primary_instance_id` / `instance_role`（全库 grep 0 命中） |
| 强行选一个=把产品假设写进契约 | **同意**；与「来源忠实」及 QuestionInstance 多源设计一致 |
| 关闭需：业务规则 → 契约字段 → Manifest/Adapter 落库 → 可回滚 backfill → 消费语义 | **合理**；非代码技巧 |
| 本轮保留「确定性排序 + 文档标注」 | **正确**；禁写成业务主实例已完成 |

**残余定性 PASS**；`FUNC-03-PRIMARY-INSTANCE` 立项条件=Owner 先定规则（当前卷优先 / 来源优先级 / 全部并列）。

---

## 3. 与当前基线口径的对齐

DSH 残余定性与 Owner 已同步边界一致：

```text
Source + Isolated-Test Verified = 12 项源码 + 隔离测试（待三收尾后 MIMO 终核）
Production Security Verified     = 另议
SEC-02 用户绑定 / FUNC-03 主实例  = 架构残余，未关闭
```

**不把未完成当结束、不把无业务规则的猜测包装成完成 = 成立。**

---

## 4. 分项裁决

| 项 | 裁决 |
|---|---|
| SEC-02：不能靠加 user_id 关闭 | **PASS** |
| SEC-02：三条关闭路径 | **PASS**（均超本轮范围） |
| SEC-02：「本用户 attempt」表述 | **FAIL（表述）** → 须改为「workspace 级 attempt + 登录 proxy；未绑 principal」 |
| SEC-02：保留为架构残余 | **PASS** |
| FUNC-03：排序≠业务主实例 | **PASS** |
| FUNC-03：本轮不硬修 | **PASS** |
| **论证总体** | **`PASS`（附 SEC-02 表述更正）** |

---

## 5. 给 Owner

1. **采纳**：两项不进三收尾、不硬修；分列 `SEC-02-IDENTITY-BINDING` / `FUNC-03-PRIMARY-INSTANCE` 待业务裁决。  
2. **归档时更正**一句：SEC-02 残余 = 「token 可转发 + QCore 无调用者认证 + **签发侧 attempt 未绑定当前用户**」，避免「已查本用户」误导后续。  
3. 单用户 loopback 现状下风险仍有限；**多用户 workspace 启用前必须先关 principal 绑定**，否则不可扩生产多用户面。  
4. MIMO 不代改码；表述更正可并入 TEST-EVIDENCE/残余清单一次完成，或随三收尾文档清理顺带。

---

## 6. 工作声明

对照：`student_api.py`、`submission_token.py`、`practice.py` `_has_submission`、`qc_learning.py`、`learning/storage.py`、`QuestionInstance` 契约；未改文件。

```text
MIMO_VERDICT_ON_ARGUMENT = PASS
SEC-02_USER_CLAIM = INCORRECT (workspace-level attempts, no principal filter)
FUNC-03_DETERMINISM_NOT_BUSINESS = CONFIRMED
KEEP_AS_ARCH_RESIDUAL = AGREE
```
