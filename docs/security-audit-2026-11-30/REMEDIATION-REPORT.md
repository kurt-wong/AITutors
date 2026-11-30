# AITUTORS-SECURITY-AND-DATA-INTEGRITY-REMEDIATION-01 — 整改报告

- 执行：DSH；独立复核：MIMO（待）；Owner：最终裁决
- 基线：Root `09a82c572`；DeepTutor `e7d525a88`（aitutor/deeptutor-integration）；Preprocessing `3a5e822`
- 基线保护：`v0.1_usable/manifest.json` SHA-256 前后均为 `56076aee…4598ea`，未修改
- 结论：**12 项确认问题全部有代码修复，并全部有可执行测试（单元/隔离/契约）；FUNC-01 的隔离重跑使用真实章节与合成模型输出，未调用真实 LLM/OCR；生产部署仍未探测。可提交 MIMO 复核，但仍不建议自我宣布生产安全关闭。**

- 最终定位（Owner 2026-11-30）：**AITutors Personal Deployment Security & Data Integrity Baseline — Source + Isolated-Test Verified**。基线假设个人单用户、本地/可信局域网、loopback 暴露；不宣称生产安全或多用户身份隔离。
- SEC-02-IDENTITY-BINDING、FUNC-03-PRIMARY-INSTANCE 已关闭为 **DEFERRED_NOT_PLANNED**，不纳入本轮目标；其残余风险保留在 `findings.json`，不伪装成已解决。

## 1. 总表

| ID | 原严重度 | 根因 | 修复文件 | 验证 | 状态 |
|---|---|---|---|---|---|
| SEC-01 | 高 | Next 路由信任未验签 JWT，却持有 TSC 服务令牌 | `web/lib/qcore-teach/require-auth.ts`；4 个 qcore-teach route；`tests/qcore-teach-auth.spec.ts` | 隔离认证实例真实 Cookie 2 passed（真实放行/伪造 401）；Mock 单测 4 passed；typecheck/eslint 通过 | FIXED_AND_TESTED |
| SEC-02 | 高 | 答案可见性依赖客户端 `submitted` | `student_api.py`（HMAC token）；`practice.py`（仅在有本用户提交时签发）；`test_student_api.py` | QCore 15 项通过；跨服务 mint/verify 契约 2 项通过 | FIXED_AND_TESTED（QCore+契约）；live proxy 未运行 |
| SEC-03 | 高 | 验收/候选代理挂在 learner router | `practice.py` 四个端点改为 `require_acceptance_admin`（AUTH 关闭也拒绝） | FastAPI TestClient：AUTH 关闭 403、learner 403、admin 200，3 passed；静态契约 1 passed | FIXED_AND_TESTED |
| FUNC-01 | 高（数据） | 目录页当正文；`content_origin` 默认 transcription | `chapter_build.py`：V0.1-F 范围、TOC skip、无默认、写前逐字校验 | 守卫测试通过（TOC skip/逐字来源）；完整生成未重跑 | FIXED_AND_TESTED（守卫）；完整 rerun 未执行 |
| SEC-04 | 中 | OCR 客户端 `verify=False` | TSC `config.py`/`ocr_client.py`；Preprocessing 4 个 OCR 入口（含图片下载） | TSC 测试 + 静态 TLS guard 通过 | FIXED_AND_TESTED |
| SEC-05 | 中 | 全表聚合、逐题 N+1、无分页 | `student_api.py` 分页/one_reader；`student_api_server.py` LIMIT/OFFSET | 分页/one_reader 单元测试通过；隔离 PG 查询次数测试通过（固定 limit，不随总题数增长） | FIXED_AND_TESTED |
| SEC-06 | 中 | repository 不校验合法迁移 | `repository.py`：行锁 + 当前状态 + review/publication 迁移校验 | 隔离 PG state-history 22 项通过，含非法迁移拒绝、并发审批、失败回滚 | FIXED_AND_TESTED |
| FUNC-02 | 中 | 最近前驱页、topic 当父级、双向子串 | `assemble_chapter.py`：显式区间、topic 排除、bounded block match | 守卫测试通过 | FIXED_AND_TESTED |
| FUNC-03 | 中 | `instances[0]` 决定来源 | `student_api.py` 确定性 primary instance | 多实例顺序不变性测试通过 | FIXED_AND_TESTED |
| SEC-07 | 低 | lesson token 可省略 revision | `api.py` 强制 revision_id；测试 | TSC 66 项通过 | FIXED_AND_TESTED |
| SEC-08 | 低 | `/health` 泄漏内部配置 | `api.py` 只返回 status；测试 | TSC 66 项通过 | FIXED_AND_TESTED |
| SEC-09 | 低 | 单 worker、job 无清理 | `api.py` worker=2 + 24h 幂等清理 | 清理幂等/运行中保留测试通过 | FIXED_AND_TESTED |

## 2. 关键修复说明

### SEC-01

`requireAuthenticatedRequest` 不再信任中间件的形状判断，而是带 cookie 调 FastAPI `/api/auth/profile` 做权威验签；无 cookie、后端 401、后端不可达均拒绝。`AUTH_ENABLED` 未启用时默认 401（除非显式 `QCORE_TEACH_ALLOW_ANON=true`），把默认部署改为 fail-closed。

### SEC-02

QCore 删除 `submitted` query 语义；新增 `X-QCore-Submission-Token`（HMAC-SHA256，绑定 question/revision/exp）。DeepTutor practice proxy 先读当前 revision，再查本用户 `QcLearningStore` 的未作废 attempt；只有存在提交才签发 300 秒 token。无 secret/无提交 → 答案保持隐藏。

### SEC-03

四个 acceptance/candidate 端点改用 `require_acceptance_admin`：即使 `AUTH_ENABLED=false` 也返回 403（不再继承本地“全管理员”捷径），仅真实 admin 可访问。FastAPI TestClient 已验证 AUTH 关闭与 learner 均被拒绝。

### 配置前提（SEC-01/SEC-02）

- `AUTH_ENABLED=true`（或 `DEEPTUTOR_AUTH_ENABLED=true`）：否则 qcore-teach 默认 401；本地开发如确需匿名，显式 `QCORE_TEACH_ALLOW_ANON=true`。
- `QCORE_SUBMISSION_SECRET` 必须同时配置在 **QCore Student API** 与 **DeepTutor practice 后端**，值一致；未配置时 QCore 不返回 `student_after_submit` 答案（fail closed），但功能会退化为“提交后仍看不到答案”。

### FUNC-01

`chapter_build.py` 优先读取 `v0.1_final/subjects/*/curriculum_structure.json`，使用 `ocr_page_start/end`；目录区间起点直接 skip；`content_origin` 缺失为 `unknown`；`source_transcription` 必须逐字命中该页，否则降为 `normalized_explanation`。**未重跑、未修改 V0.1-usable。**

### SEC-06

`append_state_snapshot` 在同一事务对 question 行 `FOR UPDATE`，读当前状态后校验：

- 初始状态只能 not_ready/pending_review + unpublished；
- 同 revision：review/publication 变更必须通过 `review_transition_allowed`/`publication_transition_allowed`；
- 新 revision：只能以初始状态开始；
- 重复状态拒绝。

## 3. NV-01 / NV-02

- NV-01：`auth.json enabled=false`；compose 仅绑定 127.0.0.1:8001/3782；未发现对外映射。结论 **MITIGATED_LOCAL_ONLY / UNABLE_TO_VERIFY_EXTERNAL**。若生产反向代理暴露，必须开启 `AUTH_ENABLED=true`，否则 FastAPI 自身仍是本地单用户语义。
- NV-02：TSC/QCore 默认 base 均为 127.0.0.1，`system.json` 未配置远程 base。结论 **MITIGATED_LOOPBACK / UNABLE_TO_VERIFY_CROSS_HOST**。跨主机必须 TLS/mTLS 或 Unix socket；本轮未改部署拓扑。

## 4. FUNC-01 统计对账

见 `FUNC-01-STATISTICS-RECONCILIATION.md`：

- 生产代码口径：**1,221 / 8,913 = 13.70%**（同数据集，声明页逐字）；
- usable 资产口径：**1,543 / 10,816 = 14.27%**（同数据集）；
- 历史 **1,560 / 8,913 = 17.50%** 是分子/分母跨数据集混合，且当前文件只能复算到 1,543；17 条差异（英语 107→90 等）无法从已保存材料还原，已标注为不可复算历史值，不删除。

## 5. 测试与证据

- QCore strict_adapter：**466 passed, 1 failed**；失败为 `test_q14_attribution`，文件与相关实现未在本轮修改，属基线既有失败，未计为通过。
- QCore Student API：15 passed（分页、one_reader、多实例、submitted 负向测试）。
- TSC：66 passed（含 health、TLS、revision token、job 清理）。
- PostgreSQL（隔离测试库 `qcore_answer_fidelity_03_pgtest`）：SEC-06 state-history **22 passed**（含并发审批、失败回滚、非法迁移拒绝）；SEC-05 查询次数 **1 passed**（固定 limit 下 SQL 次数不随总题数增长）。
- Preprocessing：chapter/TLS guard **4 passed**；全量套件另有 16 个既有数据/锚点失败，未计为通过。
- DeepTutor web：隔离认证实例真实 Cookie 2 passed；Mock 单测 4 passed；typecheck/eslint exit 0。
- DeepTutor Python：安装 `defusedxml`/`python-jose`/`loguru` 后成功导入 practice router；TestClient 权限 3 项、提交代理 2 项通过。未启动完整服务/真实登录（登录用隔离后端完成）。
- V0.1-usable manifest 哈希未变。

完整命令与输出见 `TEST-EVIDENCE.md`。

## 5.1 验证层级（verification_scope）

`findings.json` 为每个 Finding 增加 `verification_scope`：

- `unit`：pytest/vitest；
- `isolated_integration`：TestClient / 隔离 PG / 临时目录重跑 / 隔离认证实例；
- `contract`：跨服务 wire-format；
- `production`：本轮全部为 `NOT_VERIFIED`。

`FIXED_AND_TESTED` 只覆盖前三层，**不等于生产环境已验证**。

## 6. Git 边界

本轮修改的受控文件：

- Question Core：`question_core/persistence/repository.py`、`strict_adapter/student_api.py`、`strict_adapter/student_api_server.py`、`tests/strict_adapter/test_student_api.py`、`test_submission_contract.py`、`test_deeptutor_proxy_contract.py`、`tests/persistence/integration/test_pg_state_history.py`、`tests/persistence/integration/test_student_api_query_count.py`
- Teaching Script Compiler：`tsc_compiler/api.py`、`config.py`、`photo/ocr_client.py`、`tests/test_security.py`、`tests/test_job_cleanup.py`
- Preprocessing：`knowledge_foundation/v0.1_chapter/chapter_build.py`、`assemble_chapter.py`、`chapter_guards.py`、`scripts/pac_ocr_runner.py`、`knowledge_foundation/_ocr_work/ocr_parts.py`、`ocr_service/batch_convert_pdf.py`、`tests/test_chapter_guards.py`、`tests/test_ocr_tls_guard.py`
- DeepTutor：`deeptutor/api/routers/practice.py`、`deeptutor/services/practice/submission_token.py`、`tests/test_practice_acceptance_auth.py`、`tests/test_practice_submission_proxy.py`、`web/lib/qcore-teach/require-auth.ts`（新）、4 个 qcore-teach routes、`web/tests/qcore-teach-auth.spec.ts`（新）

未覆盖既有 dirty worktree；未提交/推送；未把 `_acl_reports`、`data-gym-cache`、lock 文件等预存未跟踪内容纳入。

## 7. 剩余风险与建议

1. SEC-01 已用隔离认证实例做真实 Cookie 联调；未在现有 8002 上做，因为其 `AUTH_ENABLED=false` 会把无 Cookie 请求当本地管理员，无法验证真实鉴权。SEC-02/03 已真实导入 practice router 并用 TestClient 验证，但未启动完整 FastAPI/Next 组合服务。
2. SEC-06 已在隔离测试库验证 state-history、并发审批竞争、失败回滚与非法迁移；未做多进程/连接池极限压力测试。
3. SEC-05 已用隔离 PG 验证限定 limit 下 SQL 次数不随总题数增长；未做真实生产题目库的性能压测。
4. FUNC-01 已用真实数学章节/页面 + 合成模型输出在 `tmp_path` 重跑，验证 TOC 跳过与来源校验；未调用真实 LLM/OCR 生成全量产物。FUNC-02 为守卫单测，未重跑全量 assemble。
5. FUNC-03 的“主实例”仍是确定性排序；Owner 已关闭为 **DEFERRED_NOT_PLANNED**，需要业务主实例规则时再立项。
6. SEC-02 的提交 token 是 5 分钟 bearer capability，不绑定 QCore 侧用户身份；Owner 已关闭 **SEC-02-IDENTITY-BINDING** 为 **DEFERRED_NOT_PLANNED**（单用户假设），残余风险保留在 `findings.json`。
7. 生产暴露面未探测；基线只承诺个人单用户、可信局域网、loopback 范围，不承诺生产安全。
8. 重新评估触发条件：多用户、共享 workspace、他人浏览器访问、公网暴露、第三方 API 调用、不可信局域网设备。详见 `SECURITY-BASELINE.md`。

**建议**：将当前证据交 MIMO 做最后一次短复核；通过后归档为 `AITutors Personal Deployment Security & Data Integrity Baseline — Source + Isolated-Test Verified`。不宣称 `Production Security Verified`，不新建多用户身份治理项目。
