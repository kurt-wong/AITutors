# PBA Personal Security Baseline — MIMO 最终短复核

- 对象：`docs/security-audit-2026-11-30/SECURITY-BASELINE.md` + 三收尾 + findings 归档
- 复核方：MIMO（最终短复核；文档/测试源码/基线哈希对照）
- 日期：2026-11-30
- 前序：二次 `CONDITIONAL_PASS` → Owner 个人部署裁决 → DSH 归档
- **总判：`PASS` — 可正式归档 `AITutors Personal Deployment Security & Data Integrity Baseline — Source + Isolated-Test Verified`**

---

## 0. 一句话

**三收尾有可执行测试与文档证据；12 项 `FIXED_AND_TESTED` 且 `production=NOT_VERIFIED`；两残余 `DEFERRED_NOT_PLANNED`；基线哈希未变；归档定位与 Owner 个人部署模型一致。MIMO 同意关闭本轮安全整改。**

---

## 1. 归档定位 — **PASS**

`SECURITY-BASELINE.md`：

| 要求 | 结果 |
|---|---|
| 名称 | **AITutors Personal Deployment Security & Data Integrity Baseline — Source + Isolated-Test Verified** |
| 个人单用户 / loopback / 可信 LAN | 已写 |
| 12 项修复保留 | 已列 |
| **不宣称** Production Security Verified / 多用户隔离 / 公网 | 已写 |
| 重评估触发条件 | 已列（多用户、共享 workspace、公网、第三方 API、不可信 LAN 等） |
| 运维边界（不端口转发、备份可恢复等） | 已写 |

`findings.json` → `baseline` 段与文档一致：`production_security_verified: false`，`multi_user_identity: NOT_IN_SCOPE`。

---

## 2. 三收尾 — **PASS**

| 项 | 证据 | 结果 |
|---|---|---|
| **SEC-05 查询次数** | `test_student_api_query_count.py`：`limit=2`，题数 2→9，`before_cursor_execute` 计数 **相等** | **成立**（1 passed 与证据一致） |
| **SEC-06 并发/回滚** | `test_pg_state_history.py` 含 `test_concurrent_approval_one_wins`、`test_failed_transition_rolls_back_without_partial_state`、`test_failed_append_leaves_no_rows`、`test_illegal_not_ready_to_approved_rejected` 等 | **成立**（TEST-EVIDENCE：**22 passed**；组合 23 与 DSH 一致） |
| **TEST-EVIDENCE 清理** | 全文 **无** `FIXED_NOT_RUNTIME` 残留；写明 `verification_scope.production=NOT_VERIFIED`；`FIXED_AND_TESTED`≠生产关闭 | **成立** |

---

## 3. Finding / 残余 / 基线哈希 — **PASS**

| 检查 | 结果 |
|---|---|
| 12 项 `status` | **全部 `FIXED_AND_TESTED`** |
| `verification_scope.production` | **12/12 `NOT_VERIFIED`** |
| `baseline.closed_scope` | SEC-02-IDENTITY-BINDING、FUNC-03-PRIMARY-INSTANCE = **`DEFERRED_NOT_PLANNED`** |
| SEC-02 代码层残余 | `residual_risk=ACCEPTED_RESIDUAL_RISK`（token 可转发）— 与「身份绑定另项 deferred」**相容** |
| FUNC-03 | 确定性排序保留；**不宣称**业务主实例 |
| `verification_scope_legend` | 已定义四层 scope |
| **V0.1-usable manifest** | SHA **`56076aee…4598ea` MATCH** |
| NEEDS-VALIDATION | 顶部已写 Owner 个人基线裁决：**非阻断、非已确认漏洞、不外探** |

---

## 4. 与 Owner 裁决对齐 — **PASS**

| Owner 要求 | 归档 |
|---|---|
| 停止安全功能扩张 | 是；两残余不立项 |
| 12 项禁回退 | 是 |
| 五项真实重点（边界/完整性/备份/内部简单/可追溯） | 写入 §4 运维边界 |
| 基线命名 Personal + Source + Isolated-Test | 是 |
| 能源转回题目/知识/NLP/学习分析 | Owner 侧后续；本归档不挡 |

---

## 5. 复核范围声明（短核边界）

- **已做**：基线文档、findings 结构、三收尾测试**源码存在性与断言逻辑**、TEST-EVIDENCE 清稿、NEEDS-VALIDATION、manifest 哈希。  
- **未做**（与「短复核」及只读一致）：本机**未重跑** 22+1 条 PG 测试（依赖隔离库 fixture）；未再探测端口；未改任何文件。  
- 测试通过性以 DSH `TEST-EVIDENCE` + 测试文件可执行结构为据；MIMO 确认**断言覆盖 Owner 点名场景**（SQL 次数不变、并发恰一成功、失败回滚、非法迁移拒绝）。

---

## 6. 分项裁决

| 分项 | 裁决 |
|---|---|
| SECURITY-BASELINE 定位与边界 | **PASS** |
| SEC-05 / SEC-06 / TEST-EVIDENCE 三收尾 | **PASS** |
| findings 12×FIXED + production NOT_VERIFIED | **PASS** |
| 两残余 DEFERRED_NOT_PLANNED | **PASS** |
| NV 按个人模型接受、非阻断 | **PASS** |
| V0.1-usable 哈希 | **PASS** |
| **终核总判** | **`PASS`** |

---

## 7. 给 Owner

1. **MIMO 终核通过。** 可正式归档：  
   **`AITutors Personal Deployment Security & Data Integrity Baseline — Source + Isolated-Test Verified`**  
2. 本轮安全整改 **关闭**；SEC-02-IDENTITY-BINDING / FUNC-03-PRIMARY-INSTANCE 维持 **DEFERRED_NOT_PLANNED**，仅触发条件满足时重开。  
3. **不**进入 Production Security Verified；维持 loopback/不扩公网。  
4. 后续资源按 Owner 方向转回：真实题目、知识体系、NLP、智能学习分析、学生端。  
5. MIMO 不代改码、不代 git 提交。

---

## 8. 工作声明

对照 `SECURITY-BASELINE.md`、`findings.json`、`TEST-EVIDENCE.md`、`NEEDS-VALIDATION.md`、`test_pg_state_history.py`、`test_student_api_query_count.py`、`manifest.json`；只读；未重跑 PG 套件。

```text
MIMO_FINAL_VERDICT = PASS
BASELINE = AITutors Personal Deployment Security & Data Integrity Baseline
SCOPE = Source + Isolated-Test Verified
PRODUCTION_SECURITY_VERIFIED = false (by design)
SEC-02-IDENTITY / FUNC-03-PRIMARY = DEFERRED_NOT_PLANNED
THREE_CLOSURES = SEC-05 query-count OK; SEC-06 concurrent/rollback tests present; TEST-EVIDENCE cleaned
V01_USABLE_MANIFEST = 56076aee…4598ea MATCH
ROUND_CLOSED = YES (security remediation)
```

**停等 Owner 正式宣布归档；安全整改轮关闭。**
