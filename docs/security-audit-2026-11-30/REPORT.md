# AITutors 全面代码审计报告

> 整改状态：本报告保留 2026-11-30 的原始审计结论（历史基线）。逐项修复、测试与剩余风险见 `REMEDIATION-REPORT.md`、`TEST-EVIDENCE.md`、`DEPLOYMENT-VALIDATION.md`；最终归档定位见 `SECURITY-BASELINE.md`（Personal Deployment Security & Data Integrity Baseline，非 Production Security Verified）。

- 审计对象：`D:\Project\AITutors`（Question Core + Preprocessing + DeepTutor 集成 + Teaching Script Compiler + Interactive Lesson）
- 审计日期：2026-11-30
- 审计方式：源码审查（只读），未执行目标代码、未探测线上服务、未改任何文件
- 覆盖：项目自有代码 + DeepTutor 的 AITutors 集成面；DeepTutor 上游 3 万+ Python 文件不在范围
- 结论：**不建议直接扩大生产暴露面。发现 4 个高危、5 个中危、3 个低危问题；其中 3 个高危直接导致答案/未发布题目泄露或鉴权绕过。**

## 1. 总体判断

知识/数据层的工程约束（admission fail-closed、三轴状态机、内容审计、来源分级、迁移约束）整体是认真设计的，QCore 的契约与状态不变量明显优于一般项目。

主要风险不在“数据库被拖库”，而在**边界连接处**：

1. Next.js 中间件把“JWT 形状正确”当成“已登录”，而持有 TSC 服务令牌的 Next 路由没有二次鉴权；
2. QCore 把“是否已提交”交给客户端 query 参数；
3. Owner 验收/候选代理被挂在 learner 路由下；
4. 数据生产管线把目录页当正文、把模型归纳默认标成原文转录。

这四类问题都会让“看起来有权限控制”的链路实际失效。

## 2. 发现汇总

| ID | 严重度 | 类别 | 标题 |
|---|---|---|---|
| SEC-01 | **高** | 鉴权 | qcore-teach Next 路由信任未验签 JWT，且持有 TSC 服务令牌 |
| SEC-02 | **高** | 业务逻辑/越权 | QCore 答案可见性信任客户端 `submitted` 参数 |
| SEC-03 | **高** | 越权/数据泄露 | 验收/候选 QCore 代理暴露在 learner 路由 |
| FUNC-01 | **高** | 数据完整性 | 章节管线把目录页当正文、默认标 `source_transcription` |
| SEC-04 | 中 | 传输安全 | OCR API 关闭 TLS 校验 |
| SEC-05 | 中 | 可用性 | Student API 每次请求全表聚合，无分页 |
| SEC-06 | 中 | 流程完整性 | 状态历史追加不校验合法迁移，可绕过人审 |
| FUNC-02 | 中 | 数据完整性 | 结构归属用“最近前驱页”、block 用双向子串匹配 |
| FUNC-03 | 中 | 业务逻辑 | 发布包/列表用 `instances[0]` 归属来源 |
| SEC-07 | 低 | 授权范围 | lesson token 省略 revision_id 时可访问新 revision |
| SEC-08 | 低 | 信息泄露 | TSC `/health` 暴露库名/发布数/鉴权配置 |
| SEC-09 | 低 | 可用性 | TSC 拍照任务单 worker、任务文件无清理 |

另有 2 项需要部署事实才能定级（见 `NEEDS-VALIDATION.md`）：默认关闭鉴权 + 宽松 CORS 的实际暴露面；内部服务令牌是否跨主机明文传输。

## 3. 三个必须先修的高危问题

### SEC-01 未验签 JWT + 持有服务令牌的 Next 路由

`proxy-policy.ts:69-92` 只解析 payload 的 `exp`，不验签；`proxy.ts:82-89` 把它当作登录成功；`qcore-teach/bundle/route.ts` 没有自己的鉴权，却用服务端 `TSC_SERVICE_TOKEN` 去 TSC 取回包含答案解析的 teaching bundle。

攻击路径：伪造 `dt_token`（任意 header/payload + 随意签名，exp 设为未来）→ 请求 `/api/qcore-teach/bundle?question_id=<uuid>` → 拿到答案解析；`/api/qcore-teach/search-text` 还可消耗 TSC/LLM。

修复：Next 路由自己验签（secret/keys），或把 qcore-teach 全部改走 FastAPI `require_auth`；给“伪造 exp-only cookie 必须 401”加回归测试。

### SEC-02 `submitted=true` 答案泄露

`student_api.py:28-35` 把 `student_after_submit` 的可见性交给 `bool(submitted)`；`student_api.py:301-316` 的 `submitted` 直接来自 query；`practice.py:225-230` 原样转发；浏览器端 `client.ts:294-301` 由 UI 状态拼参数。

任何 learner 在答题前请求 `?submitted=true` 即可拿答案。修复：服务端记录 attempt/submission（user+question+revision），可见性由服务端记录决定，客户端布尔值不再参与。

### SEC-03 验收/候选库对 learner 开放

`practice.py:236-294` 的 `/qcore-acceptance/proxy/...` 与 `/qcore-candidates/proxy/...` 使用同一 practice router；`questions.json:82-91` 把整个 router 注册为 `auth=learning`。任何 learner 可列出验收库/候选池（未发布、未完成题目）。

修复：改为 `require_admin` 或独立内部服务/端口；生产构建移除；加“learner 访问返回 403”测试。

## 4. 数据完整性问题（FUNC-01 高）

`chapter_build.py:85-102` 用旧框架的 `source_refs` 页起点切章，没有排除目录/前置页；`chapter_build.py:132-136` 在模型未给 `content_origin` 时默认 `source_transcription`。

实测（已交付的 V0.1-chapter 产物）：

- 数学 338/672、物理 306/553 个节点的来源页落在目录页区间；
- 七科 8,913 条 `source_transcription` 只有 1,221 条（13.7%）在声明页逐字可核。

这不是“OCR 不准”，而是管线把目录索引当正文、把归纳当原文。任何下游（QCore 映射、讲题脚本、知识检索）都会被污染。

修复：章范围必须来自已核验框架并显式排除目录/前置页；`content_origin` 不设 transcription 默认值；写库前做逐字校验；加目录页回归测试。

## 5. 中低危与功能问题

- **SEC-04**：TSC/Preprocessing 的 OCR 客户端 `verify=False`，token 和试卷图片可被中间人截获/篡改。改 `verify=True` 或显式 CA。
- **SEC-05**：`student_api_server.reader()` 每次请求枚举全部 question 并逐个 `get_question_aggregate`，`/student/questions` 无分页；N+1 放大为 O(N) 请求，易被拖垮。加列表分页/详情单查/缓存/限流。
- **SEC-06**：`append_state_snapshot` 只校验 revision/哈希/位置唯一，不与当前状态比较；内部写入者可构造 approved 快照跳过人审。仓库层应强制 `can_transition_*`，并加 DB 约束。
- **FUNC-02**：`assemble_chapter.py:58-64` 用“最近前驱页”赋 `structure_id`，且包含 topic；`:40-47` 的 block 匹配允许 `c in q`，短名称会误配长块。改为 [start,end] 区间匹配 + 精确/比例约束。
- **FUNC-03**：`student_api.py:234/258` 用 `instances[0]` 取来源卷/题号；同一题多次出现时可能显示错卷错号。改为确定性主实例或返回全部。
- **SEC-07/08/09**：lesson token 省略 revision 时跨版本；`/health` 暴露库名/配置；TSC 单 worker + 任务文件无清理。均为低危但应顺手修。

## 6. 做得好的部分

- QCore admission 是 fail-closed：`enforce_content_audit` 在任何实体构造前执行，失败即抛，不降级。
- 三轴状态机（completeness/review/publication）与“内容变更产生新 revision”在契约层有真实校验，不是注释。
- `state_history` 有唯一 `(question_id, position)`，并发发布不会产生两个 published（冲突方失败）。
- QCore 数据库配置拒绝 `aitutors*` 生产库；TSC 对 QCore 使用只读事务。
- TSC 服务令牌用 `secrets.compare_digest`；lesson token 用 HMAC；CORS 默认 localhost。
- practice 导入对 zip 解压大小/条目数、公式单元格、CSV 行列都有限制；未见明显 Zip Slip。
- 未发现生产密钥硬编码或入库 `.env`；`*.jsonl` 等考试数据被 `.gitignore` 排除。

## 7. 修复优先级

1. **P0（本周）**：SEC-01、SEC-02、SEC-03。三者都能直接泄露答案/未发布题目，且修复范围小。
2. **P1（本迭代）**：FUNC-01、SEC-04、SEC-05。分别对应知识可信度、传输安全、可用性。
3. **P2（下迭代）**：SEC-06、FUNC-02、FUNC-03、SEC-07/08/09。
4. **需要部署确认**：NV-01/NV-02（默认无鉴权暴露面、内部明文令牌）。

## 8. 审计限制

- 只读源码审计，未运行目标代码或渗透测试；所有结论基于代码路径与已交付数据计数。
- DeepTutor 上游未逐行审计；只审了 AITutors 改动/集成面。
- Strict Adapter 的 4.4k 行 mapper 只做了重点阅读与 grep，不是逐行证明。
- 部署拓扑（反向代理、AUTH_ENABLED、端口暴露）不在仓库内，相关结论标为 needs_validation。
- 无外部专家对题目/答案内容本身做学科验收。

完整证据、代码片段、攻击路径与修复建议见 `FINDINGS-DETAIL.md`；需部署确认项见 `NEEDS-VALIDATION.md`；覆盖清单见 `coverage-ledger.json`。
