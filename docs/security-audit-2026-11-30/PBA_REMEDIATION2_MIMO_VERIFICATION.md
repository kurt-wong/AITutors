# PBA REMEDIATION 补全轮 MIMO 二次独立复核报告

- 任务对象：`AITUTORS-SECURITY-AND-DATA-INTEGRITY-REMEDIATION-01` 补全交付
- 复核方：MIMO（第二次独立复核；只读源码/测试/文档/基线）
- 日期：2026-11-30
- 前序：`PBA_REMEDIATION_MIMO_VERIFICATION.md` → `CONDITIONAL_PASS`（条件 1–3）
- **本轮总判：`CONDITIONAL_PASS`（前序条件 1–2 已关；隔离验证大幅补齐；距生产关闭仍差少量可执行项 + 架构/部署残余）**

---

## 0. 一句话结论

**SEC-04 残留与 findings 状态两项前序阻断已关闭；12 项均标 `FIXED_AND_TESTED` 且隔离/契约测试证据大量落地，DSH 未再把环境问题当终点。剩余是：TEST-EVIDENCE 正文自相矛盾、SEC-05 查询数与 SEC-06 并发回滚仍缺、以及已披露的架构/部署残余——仍不能宣布生产安全关闭。**

---

## 1. 前序条件关闭核验

| 前序条件 | 结果 |
|---|---|
| **1. SEC-04 残留** | **已关**。`batch_convert_pdf.py:216` 现为 `_dl_session.verify = os.environ.get("OCR_CA_BUNDLE", True)`（与 L64 主会话一致）；Preprocessing 静态 TLS guard 声称 4 入口无 `verify=False` |
| **2. findings 状态** | **已关**。`findings.json` 12 项 `status`/`remediation` 均为 **`FIXED_AND_TESTED`**（保留原 severity/描述） |
| **3. 隔离/运行时验证** | **大幅补齐**（见 §2；仍有缺口见 §4） |

**V0.1-usable 基线：PASS**  
`manifest.json` SHA-256 = `56076aee…4598ea` **MATCH**（与两轮前序一致）。

---

## 2. 隔离验证证据核验（对照测试文件与 TEST-EVIDENCE §0）

| 项 | DSH 声称 | MIMO 核验 |
|---|---|---|
| **SEC-01** | 隔离认证实例真实 Cookie 2 passed + mock 4 + typecheck/eslint | `qcore-teach-auth.spec.ts` 存在，覆盖无 cookie/伪后端 401/后端放行；`require-auth.ts` 仍 fail-closed。**真实 Cookie 联调见 TEST-EVIDENCE §0**（隔离实例 18003，非 8002） |
| **SEC-02** | QCore 15 + 跨服务契约 2 + practice 代理 2 | `test_submission_contract.py`：mint→verify、跨 revision/题拒绝；`test_student_api.py` 含 `X-QCore-Submission-Token` 负向；`submission_token.py` 存在。**live Next+FastAPI 全链仍未启动**（已披露） |
| **SEC-03** | TestClient AUTH 关 403 / learner 403 / admin 200 + AST 1 | `test_practice_acceptance_auth.py` **三断言与源码一致**；`require_acceptance_admin`：`AUTH_ENABLED=false` → 403，`role!=admin` → 403（**不再继承本地全管理员捷径**） |
| **SEC-05** | 分页/one_reader 单元通过 | `test_student_api.py` 有 limit/offset/one_reader/primary_instance 用例；**无真实 PG 查询次数统计**（披露） |
| **SEC-06** | 隔离 PG state-history **20 passed** 含非法迁移拒绝 | `test_pg_state_history.py` 存在（526 行，`pytest.mark.pg`）；含 `test_illegal_not_ready_to_approved_rejected`、hash/外键/直写拒绝等。**并发竞争/事务回滚仍缺**（披露） |
| **FUNC-01** | 守卫 + 隔离重跑（真实章页+合成模型输出，tmp_path） | `chapter_guards.py` + `test_chapter_guards.py`（verbatim 降级/TOC）；`chapter_build` 无 transcription 默认。**未跑真实 LLM/OCR 全量**（披露，可接受） |
| **FUNC-02** | 守卫通过 | `structure_ranges` 排除 topic、`find_block` 短名不误配长块——测试断言在 |
| **FUNC-03** | 多实例顺序不变性通过 | `test_primary_instance_is_deterministic` 在 |
| **SEC-07/08/09** | TSC 66 + 清理幂等 | 报告与证据一致；清理测试文件声称存在 |
| **回归** | strict_adapter **466+1 基线失败** | 失败仍为 `test_q14_attribution`（未改文件），**未计通过** |

**结论：Owner 要求的「第二层隔离验证」主体已落地，不再是以缺依赖为终点。**

---

## 3. 文档与归档质量

| 项 | 结果 |
|---|---|
| coverage-ledger / 统计对账 / DEPLOYMENT | 仍在，NV 仍为 MITIGATED/UNABLE（未洗成安全） |
| REMEDIATION-REPORT 总表 | 12 项 FIXED_AND_TESTED；仍写「不自我宣布生产关闭」——**诚实** |
| **TEST-EVIDENCE.md** | **§0 补全轮与 §1.2/§4 旧段落矛盾**：§0 写 SEC-06 20 passed、SEC-03 TestClient 3 passed；§1.2/§4 仍写 `FIXED_NOT_RUNTIME_VERIFIED`；§3 仍只列 mock 4 而非真实 Cookie 2。**归档需清一次，不否定 §0 新证据** |
| findings 一律 `FIXED_AND_TESTED` | 与 REMEDIATION 表一致；SEC-02「live proxy 未运行」、FUNC-01「完整 rerun 未执行」的细粒度 caveat 只在 REMEDIATION/TEST-EVIDENCE——**可接受，但宜在 findings 增加 `verification_scope` 字段** |

---

## 4. 仍未关闭 / 残余（不把它们写成已解决）

### 4.1 仍可执行、宜在生产关闭前补（非源码根因未修）
1. **SEC-05**：隔离 PG + 测试数据上统计列表查询次数（证明无 N+1）。  
2. **SEC-06**：同库补并发 append、事务回滚用例。  
3. **TEST-EVIDENCE** 删除/标注与 §0 矛盾的旧 `FIXED_NOT_RUNTIME` 段落。  

### 4.2 架构/部署残余（DSH 已披露，MIMO 同意保留为 residual）
| 残余 | 说明 |
|---|---|
| **SEC-02 token 可转发** | 5 分钟 HMAC bearer 绑 question/revision，**不绑 QCore 用户**——只关客户端假 `submitted`，未关身份绑定；须作架构残余，禁写「已完全解决」 |
| FUNC-03 primary | 确定性排序，非业务主字段 |
| NV-01/02 外部/跨主机 | 仍 UNABLE_TO_VERIFY；生产须 `AUTH_ENABLED=true` |
| 完整 Next+FastAPI 组合 live | 未启动；隔离实例+TestClient 已覆盖主要权限语义 |

### 4.3 第三层生产验证
未探测生产暴露面——**正确**；维持 loopback，不扩外部面。

---

## 5. 分项裁决

| 分项 | 裁决 |
|---|---|
| 前序条件 1–2（SEC-04 / findings） | **PASS（已关）** |
| 第二层隔离/契约验证主体 | **PASS** |
| 12 项源码根因 | **PASS**（与首轮一致，SEC-04 补完） |
| V0.1-usable 基线 | **PASS**（hash 不变） |
| DSH 是否再拿环境当终点 | **否——本轮回合合格** |
| TEST-EVIDENCE 归档一致性 | **CONDITIONAL（§0 vs 旧段矛盾）** |
| SEC-05 查询数 / SEC-06 并发回滚 | **未完成（可执行缺口）** |
| 架构/部署残余 | **披露充分，不升为源码 FAIL** |
| **是否可宣布生产安全关闭** | **否** |
| **补全轮总判** | **`CONDITIONAL_PASS`** |

---

## 6. 给 Owner

1. **前序两阻断已关**；隔离验证方向正确，DSH 本轮执行合格。  
2. **仍不宣布生产关闭**；建议在宣布 **Security & Data Integrity Baseline（source + isolated-test verified）** 前完成 §4.1 三项小项（SEC-05/06 补测 + TEST-EVIDENCE 清稿）。  
3. **SEC-02 可转发 bearer** 必须写入 Baseline 的 **Known Architecture Residuals**，后续迭代下沉 Attempt 到 QCore。  
4. NV 外部暴露：仅授权只读核查后才能改 UNABLE→结论。  
5. MIMO 不代改码；§4.1 修完可做短核或由 Owner 接受 residual 直接归档（须明示）。

---

## 7. MIMO 工作声明

- 二次对照：基线 SHA、SEC-04 L64/L216、findings 12 状态、require_acceptance_admin、PG/chapter/practice/auth 测试源码、TEST-EVIDENCE §0。  
- 未重跑全套 pytest/vitest（只读复核）；未探测部署。  
- 脚本/检查：`AITutors/_dsh/mimo_verify/remediation2_verify.py` 及分段核验。  

```text
MIMO_VERDICT = CONDITIONAL_PASS
PRIOR_C1_SEC04 = CLOSED (image dl uses OCR_CA_BUNDLE/True)
PRIOR_C2_FINDINGS = CLOSED (12x FIXED_AND_TESTED)
BASELINE_V01_USABLE = hash intact
ISOLATED_TESTS = largely present (PG 20, acceptance 403/403/200, contract mint/verify, guards, multi-instance)
GAPS = TEST-EVIDENCE stale sections; SEC-05 query-count; SEC-06 concurrency/rollback
RESIDUALS = SEC-02 bearer forwardable; NV external/cross-host UNABLE; no full live stack
PRODUCTION_CLOSE = NOT APPROVED
```

**停等 Owner：是否责令 §4.1 小项，或接受 residual 直接归档 Baseline（仍不扩生产暴露面）。**
