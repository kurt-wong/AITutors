# PBA AITutors 代码审计 MIMO 独立复核报告

- 审计对象：`docs/security-audit-2026-11-30/`（REPORT / FINDINGS-DETAIL / findings.json / NEEDS-VALIDATION）
- 复核方：MIMO（独立源码对照，只读）
- 日期：2026-11-30
- **总判：`PASS`（发现项定性与证据链整体成立；1 项交付物缺失 + 1 处统计口径需更正）**

---

## 0. 一句话结论

**12 项 confirmed 发现中，MIMO 逐条对照源码均能复现证据路径；3 个高危（SEC-01/02/03）与 FUNC-01 的攻击/失败路径成立，定级合理。**  
包内 `coverage-ledger.json` **不存在**（REPORT 引用了它）；FUNC-01 的「1,221 / 13.7%」与前序 MIMO 实测 **1,560 / 17.5%** 口径不一致——不影响「多数非逐字」结论，但数字应统一。

---

## 1. 交付物完整性

| 文件 | 状态 |
|---|---|
| `REPORT.md` | 存在 |
| `FINDINGS-DETAIL.md` | 存在 |
| `findings.json` | 存在（12 confirmed） |
| `NEEDS-VALIDATION.md` | 存在 |
| **`coverage-ledger.json`** | **缺失**（REPORT §8 引用「覆盖清单见 coverage-ledger.json」） |

**结论：审计正文三件套齐全；coverage 清单未落盘 = 交付瑕疵，不否定发现本身。**

---

## 2. 高危逐条核验

### SEC-01 未验签 JWT + 持有 TSC 服务令牌的 Next 路由 — **CONFIRMED**

| 证据点 | MIMO 对照 |
|---|---|
| `proxy-policy.ts:69-92` `classifyToken` 只 parse payload + 查 `exp`，不验签；无 `exp` 也 `valid` | **逐行成立** |
| `proxy.ts:82-89`：`!AUTH_ENABLED` 直接 `next()`；启用时 `classifyToken==="valid"` 即放行 | **成立** |
| `isBackendPath` 对 `/api/qcore-teach/` 返回 false（`proxy-policy.ts:32`）→ 不走 FastAPI | **成立** |
| `bundle/route.ts:17-49` 无自身鉴权；`server-client.ts:14-18` 附加 `X-TSC-Token` | **成立** |
| `search-text/route.ts` 同样无鉴权，可耗 TSC/LLM | **成立** |
| bundle 含 `answer_display` / `explanation_text`（`qcore_source.py:170-200`） | **成立** |

**攻击路径成立**：伪造三段式 `dt_token`（未来 `exp`）→ 中间件放行 → Next 路由用服务令牌取答案包。  
`AUTH_ENABLED=false`（默认路径）时甚至无需伪造。  
**定级 high 恰当。**

附注：`proxy-policy.ts:69-72` 注释称「backend does real verification on every API call」——对**改写到 FastAPI 的路径**大致成立，对 **qcore-teach 同源 Next 路由不成立**；审计指出这一点是对的。

### SEC-02 答案可见性信任客户端 `submitted` — **CONFIRMED**

| 证据点 | MIMO 对照 |
|---|---|
| `student_api.py:28-35` `field_visible`：`student_after_submit` → `bool(submitted)` | **成立** |
| `student_api.py:301-316` `submitted: bool = Query(...)`，无服务端提交记录 | **成立** |
| `practice.py:225-230` 原样转发 query | **成立** |
| `client.ts:294-301` 浏览器拼 `?submitted=` | **成立** |

**路径成立**：答题前 `?submitted=true` 即可见 `student_after_submit` 答案/解析。  
审计已正确限定前提（题目须标为该可见性；默认 `review_only` 不受此影响）——**未夸大**。  
**定级 high 恰当。**

### SEC-03 验收/候选代理挂在 learner 路由 — **CONFIRMED**

| 证据点 | MIMO 对照 |
|---|---|
| `practice.py:252-294` acceptance/candidates 与 practice 同一 `router`，无 admin 检查 | **成立** |
| `questions.json:82-91` 整个 practice router `auth=learning` | **成立** |
| 注释自述为 Owner 验收通道、数据源隔离验收库 | **成立** |

**路径成立**：learner 身份可打 `/qcore-acceptance/proxy/...`、`/qcore-candidates/proxy/...`（前提：`:8813/:8814` 实例在跑——审计 preconditions 已写）。  
**定级 high 恰当。**

### FUNC-01 目录页当正文 + 默认 `source_transcription` — **CONFIRMED（代码）；统计数字需对齐**

| 证据点 | MIMO 对照 |
|---|---|
| `chapter_build.py:85-102` 章起止=旧框架 `source_refs.page`，无目录/前置页排除 | **成立** |
| `chapter_build.py:136` `content_origin or "source_transcription"` | **成立** |
| 数学/物理目录页污染（V0.1-chapter 产物） | 前序 MIMO 已独立证实（338/672 等） |
| 「8,913 中 1,221（13.7%）逐字」 | **与前序 MIMO 1,560（17.5%）不一致** |

**定性成立**：管线缺陷真实，会污染任何重跑产物。  
**数字**：两套口径都支持「绝大多数非逐字」；建议审计改为「约 13.7%–17.5%（口径见 MIMO V0.1 报告）」或附测量脚本，避免双数字并存。  
**附注（不降级）**：该缺陷位于 `v0.1_chapter` 产线；`v0.1_complete/usable` 已在**产物层**绑定 verbatim + 隔离目录页，但 **`chapter_build.py` 源码缺陷仍在**，重跑即复发——审计按代码缺陷定 high 正确。

---

## 3. 中危逐条核验

| ID | 结论 | MIMO 证据 |
|---|---|---|
| **SEC-04** | **CONFIRMED** | `ocr_client.py:72`、`ocr_parts.py:40`、`pac_ocr_runner.py:67`、`batch_convert_pdf.py:64` 均 `verify=False`（另有 DeepTutor LLM HTTP client 同类问题，审计未单列——可接受为范围外/同类） |
| **SEC-05** | **CONFIRMED** | `student_api_server.py:51-57` 每次 `reader()` 枚举全部 question_id 并逐个 `get_question_aggregate`；`student_api.py:295-317` 列表/详情均走 `reader()`，无分页 |
| **SEC-06** | **CONFIRMED** | `repository.py:545-597` 只校验 revision 存在/归属/hash/位置递增，**不读当前 state、不调 `can_transition_*`**；`state.py` 有迁移谓词但仓库层未强制 |
| **FUNC-02** | **CONFIRMED** | `assemble_chapter.py:58-64` 最近 `page<=node_page`（含 topic）；`:40-47` `q in c or c in q` 双向子串 |
| **FUNC-03** | **CONFIRMED** | `student_api.py:234/258` `instances[0]` 取来源卷/题号；多实例题会错 |

**定级均恰当。**

---

## 4. 低危逐条核验

| ID | 结论 | MIMO 证据 |
|---|---|---|
| **SEC-07** | **CONFIRMED** | `auth.py:63` `if revision_id is not None and token_revision != revision_id`——省略参数则跳过 revision 比对 |
| **SEC-08** | **CONFIRMED** | `api.py:210-233` `/health` 返回 database、published_bundles、auth_required、token 配置位 |
| **SEC-09** | **CONFIRMED** | `api.py:85` `max_workers=1`；job JSON 落盘无清理路径 |

**定级恰当。**

---

## 5. NEEDS-VALIDATION（NV-01/NV-02）— **分类正确**

| 项 | 源码事实 | MIMO |
|---|---|---|
| NV-01 | `main.py:99` auth 关闭时 `allow_origin_regex=r"https?://.*"`；`proxy.ts:82` 关闭时跳过网关 | **源码成立**；实际暴露面取决于部署——**标 needs_validation 正确**，不应在未验证前升为 confirmed critical |
| NV-02 | TSC/QCore 默认 `http://127.0.0.1:…`；跨主机才成问题 | **源码成立**；同样应待部署确认 |

审计未把这两项写成已确认漏洞——**克制正确。**

---

## 6. 「做得好的部分」抽查 — **无夸大**

| 声称 | MIMO |
|---|---|
| admission fail-closed | `content_audit.py:519` `enforce_content_audit` 存在并在实体构造前调用（前序已核） |
| 拒绝 `aitutors*` 生产库 | `persistence/config.py` `PROTECTED_DB_PREFIX = "aitutors"` |
| 三轴状态机有真实校验 | `state.py` `can_transition_review` / `can_publish` 存在且被 `approve_revision`/`publish_revision` 调用（**但仓库 append 不强制——即 SEC-06**） |
| TSC `compare_digest` / HMAC lesson token | `auth.py:34/30` 成立 |
| 未见硬编码生产密钥 | 抽查未发现；`.env` 未入库与 gitignore 说法与项目规则一致 |

---

## 7. 审计方法与限制（对照）

| 审计自述 | MIMO 意见 |
|---|---|
| 只读源码、未动态渗透 | 与交付物一致；MIMO 亦为只读对照 |
| 未逐行 DeepTutor 上游 | 范围声明清楚 |
| mapper 只重点读 | 诚实 |
| 部署拓扑不在仓库 | NV 分类正确 |
| **coverage-ledger.json** | **未找到——限制/覆盖清单未按 REPORT 交付** |

---

## 8. 分项裁决

| 分项 | 裁决 |
|---|---|
| 4 高危定性与证据 | **PASS**（全部源码复现） |
| 5 中危 + 3 低危 | **PASS** |
| NV-01/NV-02 分类 | **PASS** |
| 「做得好的部分」 | **PASS** |
| 修复优先级 P0/P1/P2 | **合理**（与风险一致） |
| 交付物齐套 | **CONDITIONAL**（缺 `coverage-ledger.json`） |
| FUNC-01 统计数字 | **需更正口径**（1221/13.7% vs 1560/17.5%） |
| **总判** | **`PASS`**（发现可信；补 coverage 清单 + 统一 FUNC-01 数字即可归档） |

---

## 9. 给 Owner

1. **采纳本审计为有效安全基线**；P0=SEC-01/02/03 的判断正确，修复前不扩大生产暴露面的建议成立。  
2. **归档前小修**：补 `coverage-ledger.json`；FUNC-01 逐字率改为区间或附测量脚本。  
3. **与知识基线关系**：FUNC-01 对应的是 `v0.1_chapter` 产线代码；`v0.1_usable` 产物层已修症状，**但若有人重跑 `chapter_build.py` 会复发**——修复应落在产线代码，不只在产物。  
4. NV-01/02 在部署侧验证前，不按 critical 对外表述。  
5. MIMO 不代 DSH/工程侧改代码；修复执行与回归测试按 Owner 另令。

---

## 10. MIMO 工作声明

- 对照源码复核全部 12 confirmed + 2 NV + 抽查正面结论；未改任何文件；未运行目标代码。  
- 证据以本报告 §2–§6 的 file:line 为准，与 FINDINGS-DETAIL 交叉一致（除 coverage 缺失与 FUNC-01 数字）。  

```text
MIMO_VERDICT = PASS
SEC-01/02/03/FUNC-01 = CONFIRMED (source-level)
SEC-04..09 = CONFIRMED
NV-01/02 = correctly needs_validation
COVERAGE_LEDGER = MISSING (delivery gap)
FUNC-01 VERBATIM RATE = 1221/13.7% vs prior 1560/17.5% — reconcile
```

**停等 Owner 对审计采纳与修复令的裁决。**
