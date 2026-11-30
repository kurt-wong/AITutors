# AITutors Personal Deployment Security & Data Integrity Baseline

- 状态：**Source + Isolated-Test Verified；待 MIMO 最终复核**
- 定位：个人单用户、本地/可信局域网部署
- 不宣称：`Production Security Verified`、多用户身份隔离、公网安全

## 1. 安全模型

本基线基于以下明确假设：

1. 系统由单一实际使用者运行和维护；
2. 服务只在本机 loopback 或受控局域网内提供，不做公网暴露；
3. 局域网内设备受信任，或至少不能访问服务端口；
4. DeepTutor、QCore、TSC 是同一人系统内的协作组件，不存在学生/教师/管理员并发角色；
5. 不把该系统作为商业多租户 SaaS 运营。

在这个模型下，安全目标不是“抵抗互联网级多租户攻击”，而是：

- 外部不可随意访问；
- 正式题目、答案、revision、知识基线不被错误覆盖；
- 自动化失败可发现、可追溯、可恢复；
- 内部配置错误不导致数据泄露或破坏。

## 2. 已验证并保留的修复

12 项源码问题全部有代码修复和可执行测试，`findings.json` 为 `FIXED_AND_TESTED`：

- SEC-01：qcore-teach 真实后端鉴权；隔离认证实例真实 Cookie 正负向通过。
- SEC-02：客户端 `submitted` 绕过已修复；答案只在本用户存在提交记录时释放。
- SEC-03：验收/候选代理 fail-closed，AUTH 关闭、learner 均 403，admin 200。
- SEC-04：OCR 全路径 TLS 验证，含图片下载会话。
- SEC-05：分页 + 单题详情；隔离 PG 验证查询次数不随总题数增长。
- SEC-06：持久化边界强制合法迁移；隔离 PG 验证非法迁移/并发/回滚。
- SEC-07：lesson token 强制 revision 绑定。
- SEC-08：`/health` 不再暴露内部配置。
- SEC-09：任务清理、worker 池、保留策略。
- FUNC-01：目录页跳过、来源校验、禁止默认 transcription；真实章节 + 合成模型隔离重跑通过。
- FUNC-02：显式章节区间、topic 排除、有界 block 匹配。
- FUNC-03：删除 `instances[0]` 顺序依赖，改为确定性排序。

V0.1-usable 正式基线 manifest SHA-256 保持
`56076aee5556b3dcdc4dc5d4c3e9e4a3597ce306481333c43d92d4a4df4598ea`。

## 3. 明确关闭、不纳入本基线目标的项

| 项 | 决定 | 理由 |
|---|---|---|
| SEC-02-IDENTITY-BINDING | **DEFERRED_NOT_PLANNED** | 单用户 workspace 无 principal 隔离需求；QCore Student API 无调用者身份，真正绑定需要改信任边界/Attempt 架构 |
| FUNC-03-PRIMARY-INSTANCE | **DEFERRED_NOT_PLANNED** | 确定性排序只解决顺序依赖；业务主实例需要 Owner 规则和契约字段，不能猜 |
| NV-01 生产暴露面 | **不探测、不扩大** | 当前仅 loopback；外部反向代理/防火墙事实不在本机控制范围 |
| NV-02 跨主机明文 | **保持可信局域网** | 同机 loopback 风险低；跨不可信网络才需要 TLS/mTLS |

SEC-02 的残余风险仍存在：5 分钟 HMAC token 是可转发 bearer capability，未绑定 QCore 侧用户身份。FUNC-03 当前选择是确定性排序，不是业务主实例定义。

## 4. 必须保留的运维边界

1. 不把 8002/8820/8821/8811 等端口映射到公网，不在路由器做端口转发。
2. 如局域网内存在不可信设备，使用主机防火墙限制来源，而不是直接信任整个 LAN。
3. 若未来开启 DeepTutor 登录（`AUTH_ENABLED=true`），保持 admin 账号强密码，不共享 cookie。
4. 跨主机访问 TSC/QCore 时，使用 TLS/mTLS 或 SSH 隧道；不要明文 bearer token 过不可信网段。
5. 定期备份：PostgreSQL、原始 PDF/OCR 证据、QCore revision/state history、知识基线、Manifest、配置和 Git 仓库；备份必须做恢复演练。
6. 发布/状态变更保留 revision 与 state_history；不使用手工 DB 修改绕过审核。

## 5. 重新评估触发条件

出现以下任一变化，重新评估身份隔离与生产安全：

- AITutors 支持多个独立用户；
- DeepTutor workspace 被多人共享；
- 允许其他人通过浏览器访问题库/答案；
- 服务通过公网或端口转发对外提供；
- 内部 API 被第三方程序/设备调用；
- 局域网出现不可信设备。

## 6. 归档结论

本基线可命名为：

**AITutors Personal Deployment Security & Data Integrity Baseline — Source + Isolated-Test Verified**

它不包含、也不承诺：

- 多用户身份隔离；
- 生产环境外部暴露面安全；
- 跨不可信网络的传输安全；
- 业务主实例语义。

在上述个人部署假设成立时，可作为安全与数据完整性的工程基线；假设变化时按第 5 节重新立项。
