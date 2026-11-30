# 部署核查（NV-01 / NV-02）

> Owner decision：接受个人单用户、可信局域网、loopback 部署模型；不做外部探测，不将 NV-01/02 视为当前基线阻断项。生产安全不在本基线承诺范围。重新评估条件见 `SECURITY-BASELINE.md`。

核查方式：仓库内 compose、运行时 settings、默认配置与实际环境变量文件；**未探测线上端点**。

## 实测本机监听（2026-11-30 20:00）

`Get-NetTCPConnection -State Listen` 过滤 3782/8001/8002/8820/8821/8811/8813/8814：

| 端口 | 监听地址 | 结论 |
|---|---|---|
| 8002 | 127.0.0.1 | DeepTutor 后端，仅 loopback |
| 8820 | 127.0.0.1 | TSC API，仅 loopback |
| 8821 | 127.0.0.1 | Interactive Lesson，仅 loopback |
| 3782 | 未监听 | Web 前端当前未启动 |
| 8811/8813/8814 | 未监听 | QCore Student/验收/候选当前未启动 |

`/api/auth/status` 实测返回 `enabled:false, authenticated:true, role:admin`——这正说明**不能用现有 8002 做 Cookie 联调**：它不给 Cookie 也把请求当本地管理员。真实 Cookie 测试因此使用隔离实例（临时 `DEEPTUTOR_HOME`、端口 18003、`AUTH_ENABLED=true`），测试后已停止；8002 未修改。

## NV-01 — AUTH_ENABLED 与实际暴露面

### 证据

- `DeepTutor/data/user/settings/auth.json`：`enabled: false`，`cookie_secure: false`。
- `DeepTutor/data/user/settings/system.json`：`backend_port: 8002`，`frontend_port: 3782`，`cors_origin: ""`，`cors_origins: []`。
- `DeepTutor/compose.yaml:161-163`：前端端口绑定 `127.0.0.1:${HOST_PORT_FRONTEND:-3782}:3782`；后端 `127.0.0.1:${HOST_PORT_BACKEND:-8001}:8001`。
- 未发现 `.env`/`.env.local` 覆盖 `AUTH_ENABLED`；只有 `.env.example`。
- `DeepTutor/deeptutor/api/main.py:95-100`：auth 关闭时 CORS 使用 `https?://.*`；`proxy.ts:82` 直接跳过 web gate。

### 结论

| 判定 | 内容 |
|---|---|
| 当前本机实测 | **MITIGATED（仅 loopback）**：8002/8820/8821 均只监听 127.0.0.1；3782/8811/8813/8814 未监听。 |
| 实际生产/反向代理 | **UNABLE_TO_VERIFY**：仓库内没有反向代理、LAN 映射或生产环境变量证据，无法确认是否暴露。 |
| 代码层缓解 | SEC-01 修复后 qcore-teach 路由默认 fail-closed：`AUTH_ENABLED` 不为 true 时返回 401，除非显式 `QCORE_TEACH_ALLOW_ANON=true`。即使部署者忘记开启认证，也不会匿名返回答案解析。 |

**剩余风险**：若生产通过反向代理把 `:3782` 暴露到外网且 `AUTH_ENABLED=false`，FastAPI 的业务 API 仍是本地单用户语义（auth 关闭），不只是 qcore-teach 受影响。必须在生产开启 `AUTH_ENABLED=true` 或限制在网络边界内。

## NV-02 — 内部服务令牌与明文 HTTP

### 证据

- `DeepTutor/web/lib/qcore-teach/server-config.ts:34-39`：`TSC_BASE_URL` 默认 `http://127.0.0.1:8820`。
- `DeepTutor/deeptutor/api/routers/practice.py:202`：`QCORE_STUDENT_API_BASE` 默认 `http://127.0.0.1:8811`。
- `Teaching Script Compiler/tsc_compiler/api.py:203-208`：`X-TSC-Token` 是唯一服务端门禁。
- 当前 `system.json` 的 `next_public_api_base*` 为空，未配置远程内部服务地址。

### 结论

| 链路 | 当前判定 |
|---|---|
| TSC → QCore（TSC 只读快照/本地） | 同机 loopback，**MITIGATED** |
| DeepTutor Next → TSC :8820 | 默认 loopback，**MITIGATED** |
| DeepTutor → QCore :8811 | 默认 loopback，**MITIGATED** |
| 跨主机/容器网络 | **UNABLE_TO_VERIFY**：仓库内无远程 base URL 证据 |

**剩余风险**：任何把 `TSC_BASE_URL`/`QCORE_STUDENT_API_BASE` 改为跨主机的部署，都会以明文 HTTP 发送 bearer token。此类部署必须使用 TLS/mTLS 或 Unix socket；本轮未修改部署拓扑，只记录边界。

## 未执行

- 未从外部主机探测 3782/8001/8820/8811。
- 未读取生产环境变量或密钥。
- 未修改生产 compose/运行时配置。
