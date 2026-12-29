# PBA SECURITY-REMEDIATION-01 MIMO 独立复核报告

- 任务对象：`AITUTORS-SECURITY-AND-DATA-INTEGRITY-REMEDIATION-01` 交付
- 复核方：MIMO（独立源码对照 + 基线哈希 + 交付物检查；只读）
- 日期：2026-11-30
- 依据：原审计 12 confirmed + MIMO 代码审计复核 + 本任务书关闭条件
- **总判：`CONDITIONAL_PASS`（源码整改总体成立且披露诚实；尚不能宣布生产关闭）**

---

## 0. 一句话结论

**DSH 的状态总表（5 项 FIXED_AND_TESTED / 7 项 FIXED_NOT_RUNTIME_VERIFIED / 不自我宣布生产关闭）与源码证据总体一致，可采信为「源码整改交付」；但 SEC-04 存在未修完的 `verify=False` 残留路径，且 `findings.json` 未写入整改状态——生产关闭仍不成立，与 DSH 自评同向。**

---

## 1. DSH 结论核对总表

| ID | DSH 自评 | MIMO 源码核验 | 裁决 |
|---|---|---|---|
| SEC-01 | FIXED_AND_TESTED（单元） | `require-auth.ts` 权威调 `/api/auth/profile`；AUTH 关且无 `QCORE_TEACH_ALLOW_ANON` → **401 fail-closed**；4 条 qcore-teach 路由均接入；vitest 4 项 | **成立**（live 未验，与披露一致） |
| SEC-02 | FIXED_AND_TESTED（QCore） | 无 `submitted` Query；`X-QCore-Submission-Token` HMAC；负向测试 `test_client_submitted_flag_is_not_proof` 存在 | **成立**；残余：token 不绑 QCore 用户（DSH 已披露） |
| SEC-03 | FIXED_NOT_RUNTIME_VERIFIED | 四端点均 `Depends(require_admin)`；import 被 `defusedxml` 阻断 | **成立** |
| SEC-04 | FIXED_AND_TESTED | 主 OCR 路径 `verify` 走 CA/True；**但 `batch_convert_pdf.py:216` 图片下载会话仍 `_dl_session.verify = False`** | **部分成立 → 见条件 1** |
| SEC-05 | FIXED_NOT_RUNTIME_VERIFIED | 列表 `limit/offset` + `one_reader`；无 PG 实测 | **成立** |
| SEC-06 | FIXED_NOT_RUNTIME_VERIFIED | `append_state_snapshot`：`with_for_update` + 同事务读当前态 + `review/publication_transition_allowed` + 拒重复 + 新 revision 初始态 | **源码成立**；PG 并发/回滚未跑 |
| SEC-07 | FIXED_AND_TESTED | `api.py` 中间件缺 `revision_id` → **401**；再调 verify | **成立** |
| SEC-08 | FIXED_AND_TESTED | `/health` 仅 `{"status":"ok"}` | **成立** |
| SEC-09 | FIXED_NOT_RUNTIME_VERIFIED | `max_workers` 已调、24h/cleanup 代码在 | **成立**（无时间/并发测） |
| FUNC-01 | FIXED_NOT_RUNTIME_VERIFIED | 优先 `v0.1_final` + `ocr_page_start/end`；无 `source_transcription` 默认；写前逐字校验逻辑在 | **源码成立**；无隔离重跑 |
| FUNC-02 | FIXED_NOT_RUNTIME_VERIFIED | 显式 `[start,end]`；仅 chapter/section 作父；`find_block` 有长度比约束，**已无** `q in c or c in q` 裸双向 | **源码成立**；无重跑 |
| FUNC-03 | FIXED_NOT_RUNTIME_VERIFIED | `instances[0]` **已删**；改 `primary_instance` 确定性排序 | **源码成立**；非业务主实例（已披露） |

**DSH 未夸大**：未把 FIXED_NOT_RUNTIME_VERIFIED 写成生产关闭；NV 写 MITIGATED/UNABLE；测试失败 `test_q14_attribution` 未计通过。

---

## 2. 基线保护 — **PASS**

| 检查 | 结果 |
|---|---|
| `v0.1_usable/manifest.json` SHA-256 | **`56076aee…4598ea` MATCH** |
| manifest `outputs` 逐文件 hash 抽查 | **mismatches = 0** |
| 未写 `v0.1_usable/` | 与交付声明一致 |

---

## 3. 交付物 — **PASS（除 findings 状态）**

| 文件 | 状态 |
|---|---|
| REMEDIATION-REPORT / TEST-EVIDENCE / DEPLOYMENT-VALIDATION | 存在 |
| FUNC-01-STATISTICS-RECONCILIATION + `func01_stats.json` + 复算脚本 | 存在 |
| **`coverage-ledger.json`** | **已补齐**（前序缺陷关闭） |
| `findings.json` Finding 状态 | **仍全是 `confirmed`，未写入 FIXED_* / 残余风险** → 见条件 2 |

FUNC-01 统计对账口径（生产 13.70% / usable 14.27% / 历史 17.50% 跨集混合且部分不可复算）**处理方式可接受**：保留历史数字 + 标注不可复算，未删改分母凑数。

---

## 4. 测试证据 — **与自评一致**

| 套件 | DSH | MIMO |
|---|---|---|
| QCore strict_adapter | 460 pass / 1 基线失败 | 证据文件记录一致；失败文件本轮未改的声明合理 |
| Student API | 12 pass 含负向 submitted | 测试源码可见 |
| TSC | 65 pass | 证据记录一致 |
| DeepTutor web | typecheck/eslint 0 + vitest 4 | 证据记录一致 |
| PG / DeepTutor Python / live Cookie | **未跑** | 与 FIXED_NOT_RUNTIME_VERIFIED 一致 |

MIMO **未重跑**全套测试（只读复核）；证据链完整可追溯到命令与输出摘录。

---

## 5. 部署核查 NV — **分类可接受**

`DEPLOYMENT-VALIDATION.md`：NV-01 **MITIGATED_LOCAL_ONLY / UNABLE_TO_VERIFY_EXTERNAL**；NV-02 **MITIGATED_LOOPBACK / UNABLE_TO_VERIFY_CROSS_HOST**。  
与仓库内 compose/loopback 事实一致；**未**把 unable 写成安全通过。生产必须 `AUTH_ENABLED=true` 的前提已写明。

---

## 6. 阻断生产关闭的条件（MIMO）

### 条件 1 — SEC-04 残留（源码级，本轮应关）
`Preprocessing/ocr_service/batch_convert_pdf.py:216`：
```python
_dl_session.verify = False  # 图片下载独立会话
```
主 OCR 会话已修，**图片下载仍禁证书校验**，与「生产默认路径开启证书验证」验收不符。  
→ 改为 `True`/`OCR_CA_BUNDLE`，或给出不可修的书面残留理由并降为 `ACCEPTED_RESIDUAL_RISK`（须 Owner 点头）。

### 条件 2 — 审计归档状态同步
`findings.json` 12 项仍为 `confirmed`，未标 `FIXED_AND_TESTED` / `FIXED_NOT_RUNTIME_VERIFIED` / 残余风险。  
任务书要求 Finding 状态更新——**补状态字段，不改原始 severity/描述**。

### 条件 3 — 生产关闭前的运行时验证（DSH 已列，MIMO 确认必要）
在宣布「生产安全关闭」或扩大暴露面前，至少完成：
1. SEC-01：真实 Cookie 正/负向（伪造 exp-only → 401；合法登录 → 200）  
2. SEC-02：practice 代理在有/无本用户提交时的签发与 QCore 放行  
3. SEC-03：learner 打 acceptance/candidates → **403**  
4. SEC-06：隔离 PG 上非法迁移拒绝 + 并发/回滚  
5. FUNC-01/02：隔离临时目录重跑，证明不再产出 TOC 节点/错章（**不写 V0.1-usable**）

未完成前：状态维持 **源码已修 + 部分单测通过**，**不** = 生产关闭。

### 非阻断披露（同意保留）
- SEC-02 token 为 5 分钟 bearer，不绑 QCore 用户（可转发）→ 后续应下沉 Attempt  
- FUNC-03 primary=确定性排序非业务主字段  
- SEC-05/09 无真实库/时间盒测试  

---

## 7. 分项裁决

| 分项 | 裁决 |
|---|---|
| 12 项源码根因是否落实 | **PASS**（SEC-04 见条件 1 残留） |
| DSH 状态表诚实性 | **PASS** |
| V0.1-usable 基线保护 | **PASS** |
| coverage + FUNC-01 统计对账 | **PASS** |
| NV 分类 | **PASS** |
| 测试证据链 | **PASS**（范围与未跑项一致） |
| findings 归档状态 | **FAIL（本项）** → 条件 2 |
| **是否可宣布生产关闭** | **否**（与 DSH 一致） |
| **整改交付总判** | **`CONDITIONAL_PASS`** |

---

## 8. 给 Owner

1. **采纳 DSH「源码整改完成、不宣布生产关闭」的判断**；MIMO 总判 `CONDITIONAL_PASS`。  
2. **先关条件 1–2**（SEC-04 残留 + findings 状态），属小修。  
3. **条件 3 运行时验证**完成前：维持 loopback 暴露、不开外部面、不宣称 Security Baseline 生产关闭。  
4. 条件 3 通过后，可归档为 **AITutors Security & Data Integrity Baseline（source+test verified）**；跨主机 TLS / 外网 AUTH 仍按 NV 剩余风险管理。  
5. MIMO 不代改码；条件 1–2 修复后可再核或由 Owner 豁免（仅限 SEC-04 残留的书面 ACCEPTED_RESIDUAL_RISK）。

---

## 9. MIMO 工作声明

- 对照 12 项修复源码、基线 SHA、交付文档、测试证据摘录；未改文件；未跑目标测试套件；未探测部署。  
- 脚本：`AITutors/_dsh/mimo_verify/remediation_verify.py`。  

```text
MIMO_VERDICT = CONDITIONAL_PASS
SOURCE_FIXES = 11/12 complete + SEC-04 residual verify=False (image dl session)
BASELINE_V01_USABLE = hash intact (56076aee…4598ea), outputs 0 mismatch
COVERAGE_LEDGER = present
FINDINGS_JSON_STATUS = not updated (condition 2)
RUNTIME_VERIFICATION = not done (condition 3) — production close NOT approved
DSH_HONESTY = PASS (did not overclaim production close)
```

**停等 Owner：是否责令条件 1–2 小修，以及条件 3 运行时验证的授权范围。**
