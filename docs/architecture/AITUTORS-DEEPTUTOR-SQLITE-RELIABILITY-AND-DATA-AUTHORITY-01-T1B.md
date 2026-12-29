# AITUTORS-DEEPTUTOR-SQLITE-RELIABILITY-AND-DATA-AUTHORITY-01 — T1b 交付

> 日期：2026-12-12
> 阶段：**T1b 完成，等待 Owner 验收**（T2 / T3 / T4 未开始）
> 前置：T0 ACCEPTED、T1a ACCEPTED WITH DOCUMENTED LIMITATIONS
> 基线：DeepTutor HEAD `7dab9a07a`，Root HEAD `abe9fbc2f`；未 commit、未 push。

## 1. 结论速览

| 项 | 结果 |
|---|---|
| 三个启动入口统一 | **PASS** — LAN / `start_backend.bat` / canonical `start-aitutors-runtime.ps1` 全部复用 `sqlite_runtime`，无第二套检测逻辑 |
| 后端 `/health/live` + `/health/ready` | **PASS** — 真实后端进程实测：`503, 503, 200, 200, 200, 200`（预热→就绪） |
| 前端链路 | **PASS** — 经 Next 代理实测 `GET /api/health` 返回后端 ready（200，含 3 项检查） |
| Backup API 冒烟 | **PASS** — `chat_history.db` + `mastery.sqlite3` 各一份，`quick_check`/`integrity_check` 通过、计数一致、存放于项目树外 |
| Ready 防抖 | **PASS** — 缓存 5s，连续 3 次失败降级、连续 3 次成功恢复；单次抖动不翻转（单测） |
| 已知失败 | 2 项，均**先于本轮存在**且有证明（见 §6） |

## 2. 三个启动入口

| 入口 | 状态 | 证据 |
|---|---|---|
| `Infrastructure/scripts/start-aitutors-lan.ps1` | 已接线（T1a 起） | T1a 实跑该脚本拉起真实服务栈，`lan-start.log` 记录 `sqlite temp dir`；T1b 未改动该逻辑 |
| `DeepTutor/scripts/start_backend.bat` | 已接线（T1a 起） | 按其预检行做**等价批处理**执行（`%~dp0`/`%VAR%` 展开语义一致）→ 退出码 0、`TEMP=D:\...\DeepTutor\runs\sqlite-temp` |
| `scripts/start-aitutors-runtime.ps1`（canonical） | **本轮补齐** | 新增主备目录 + `sqlite_runtime ensure` 预检 + 失败退出；新增 `-Preflight` 开关。实测：预检 exit 0（active=`DeepTutor\runs\sqlite-temp`，home=`data_e2e`）；把主目录换成普通文件后 exit 1 并给出明确原因 |

三个入口都只调用 `deeptutor.services.sqlite_runtime`，没有复制第二套探测逻辑。canonical 入口还会把 `TMP/TEMP/SQLITE_TMPDIR` 覆盖为**预检报告里的 active 目录**（而不是硬编码主目录），因此切到备用时后续服务继承的是真正生效的路径。

## 3. 健康检查

### 3.1 实现

- `/health/live`：只回 `{"status":"alive"}`，不做任何数据库工作。
- `/health/ready`、`/health`、**`/api/health`**：同一处理器。
  - `app.state.ready` 未就绪 → 503 `application_starting`
  - coordinator 不可用 → 503 `coordination_unavailable`
  - `sqlite_health.ReadinessProbe` 三项检查：
    1. `temp_directory`：目录建/写/读/删探针
    2. `sqlite_temp_directory`：`PRAGMA temp_store_directory` 赋值（SQLite 侧写权限校验）
    3. `session_query`：对**最新会话**执行真实消息查询（`LIMIT 1`，2s 超时）
  - 结果缓存 5s；连续 3 次失败才降级，连续 3 次成功才恢复；首次评估为 `warming up`（不因一次幸运探针变 Ready）。
  - 只有通过上方全部 gate 才返回 200，否则 503 并带 `ready/reason/checks`。

### 3.2 真实后端证据（`Question Core/runs/t1b_health_e2e/health_e2e.json`）

临时端口 18110、**scratch `DEEPTUTOR_HOME`**（不碰真实用户数据）：

- `/health/live` → 200
- `/health/ready` 连续采样：**503, 503, 200, 200, 200, 200**（预热可见，之后稳定 Ready）
- `/api/health` → 200，且 `ready` 与 `/health/ready` 一致
- 最终 payload 的三项检查全部 `ok`，`consecutive_successes=6`

### 3.3 前端链路（`proxy_chain.json`）

链路：浏览器同源 `/api/health` → `web/proxy.ts` 的 `isBackendPath` 改写 → 后端 `/api/health`。

实测（后端 18110 + `next dev` 3799）：

- 直连后端 `/api/health`：200
- 经前端代理 `GET http://127.0.0.1:3799/api/health`：**200**，`ready=true`，`checks=[temp_directory, sqlite_temp_directory, session_query]`
- 经代理 `GET http://127.0.0.1:3799/health/live`：**404，属预期行为**。`proxy-policy.ts::isBackendPath` 只改写 `/api/*`、`/ws`、`/files/`；`/health/*` 不进入改写，由 Next 应用自行处理，因而没有该页面。前端与运维读取后端健康状态必须走 `/api/health`（同源可用），直连后端时可继续用 `/health/live`、`/health/ready`、`/health`。
  - 更正说明（2026-12-12 Owner 指令）：本节此前写作"经代理 `/health/live`：200"，与实测不符，现按实测更正；代码无需改动，`/api/health` 已覆盖前端需求。

### 3.4 前端展示

- 新增 `web/lib/server-health.ts`：`nextReadinessState`（纯函数，连续 2 次失败才显示、一次成功即隐藏）+ `probeServerReadiness`（同源 `/api/health`，503 视为"未就绪"而非网络错误）。
- 新增 `web/components/layout/ServerReadinessBanner.tsx`，挂在 `AppShell` 顶部：`role="alert"`、文案复用既有 i18n key（`Couldn't reach the server...`）、带 `Retry`。轮询 15s，页面不可见时不轮询。
- 验证：`vitest tests/server-health.spec.ts` **6 passed**；`tsc --noEmit` 通过。

## 4. Backup API 冒烟

`deeptutor/services/sqlite_backup.py`（新增，可复用）：

- 使用 `sqlite3.Connection.backup()`，目标库归一化为 `journal_mode=DELETE` 并清除边车文件（单文件自包含）。
- 备份后重新打开：`quick_check`、`integrity_check`、主表计数与源库比对。

本次冒烟（`D:\AITutors-backups\deeptutor\sqlite-reliability-20261212\t1b_smoke\`）：

| 库 | 大小 | 计数（源=备份） | 校验 |
|---|---|---|---|
| `data\user\chat_history.db` | 61,505,536 B | sessions 5 / messages 26 / turns 13 / turn_events 99,930 | quick + integrity ok |
| `data\user\workspace\learning\mastery\mastery.sqlite3` | 401,408 B | mastery_paths 3 | quick + integrity ok |

源 SHA256 记录在备份 JSON 中；备份文件在项目树外。本阶段不做轮转与定期恢复（T4）。

## 5. 测试

| 测试 | 结果 |
|---|---|
| `tests/services/test_sqlite_runtime.py` | 11 passed |
| `tests/services/test_sqlite_health.py`（新） | 9 passed（预热、单次不翻转、恢复阈值、缓存、超时、无 runtime 报告、真实库读、缺库、extra checks） |
| `tests/services/test_sqlite_session_query_plan.py` | 3 passed |
| `tests/services/session/test_sqlite_store.py` | 1 failed（既有 Windows 问题，见 §6.1） |
| `tests/api/test_main_exception_handler.py` | 1 failed（既有环境问题，见 §6.2） |
| `web/tests/server-health.spec.ts` | 6 passed |
| `tsc --noEmit`（web） | 通过 |
| PowerShell 语法解析（两个启动脚本） | 0 error |

## 6. 已知失败（本轮未改断言）

### 6.1 `test_sqlite_store_migrates_legacy_chat_history_db`

T1a 已证明：测试用 `with sqlite3.connect(...)` 不关闭连接，Windows 上打开句柄的文件不能 `os.replace`（`[WinError 32]`，关闭后成功）。POSIX-only 测试。

### 6.2 `test_main_exception_handler.py::test_unhandled_exception_response_carries_cors_headers`

- 现象：500 响应缺 `access-control-allow-origin`。
- 机理：`main.py:100` 在 **auth 开启**时把 `allow_origin_regex` 置空，而 `data/user/settings/auth.json` 为 `enabled: true`、`system.json` 的 `cors_origins` 为空 → 跨域 Origin 不被允许。
- 证明：同一测试在 `DEEPTUTOR_AUTH_ENABLED=false` 下 **2 passed**；开启时 1 failed。该断言与本轮改动无关（改动前 `/api/health` 为 404，同样不会带该头）。
- 说明：这是"生产 profile（AUTH_ENABLED=true）+ 空 cors_origins"导致的既有测试环境不匹配，未修改测试或 CORS 策略。

## 7. 修改清单

**DeepTutor**

- `M deeptutor/api/main.py`（健康端点 + `/api/health` 别名）
- `M deeptutor/services/session/sqlite_store.py`（T1a 已提交内容，未再改）
- `M scripts/start_backend.bat`（T1a 起）
- `A deeptutor/services/sqlite_health.py`
- `A deeptutor/services/sqlite_backup.py`
- `A tests/services/test_sqlite_health.py`
- `M web/components/layout/AppShell.tsx`（挂载 banner）
- `A web/lib/server-health.ts`
- `A web/components/layout/ServerReadinessBanner.tsx`
- `A web/tests/server-health.spec.ts`

**Root**

- `M scripts/start-aitutors-runtime.ps1`（主备 + 预检 + `-Preflight`）
- `M Infrastructure/scripts/start-aitutors-lan.ps1`（T1a 起）

未触碰：`voice/**`、`routers/{auth,capabilities}.py`、`multi_user/model_access.py`、`provider_runtime.py`、既有 locales、`tests/multi_user/*`、`tests/services/test_mimo_voice.py`。

`next dev` 在前端链路验证时改写了 `web/next-env.d.ts`、`web/tsconfig.json`（指向临时 dist）；已 `git checkout --` 还原，两文件当前干净。

## 8. 尚存限制（明确未做）

1. **生产前端包未重建**：LAN 脚本服务的是预构建 `.next-deeptutor`。banner 的源码已就位，但要在该入口看到它必须重建前端（`cd web; npm run build`，或删除 `.next-deeptutor` 让 launcher 自动重建）。canonical launcher 用 `next dev`，下次启动即生效。**本轮未重建**，以免替换生产产物。
2. **canonical launcher 只做了 preflight 实跑**，没有启动完整 6 进程栈（会占用 3782/18010/8811 等真实端口并拉起 Next dev）。完整启动验证留给 Owner 安排的时间窗。
3. `start_backend.bat` 的预检以"逐行等价批处理"验证，未直接执行该 .bat（它会启动 18010 服务）。
4. 真实 Session 查询验证用的是 **scratch home（空库）**；带真实会话的读取已在 T1a 对 4 个真实库验证（修复前后计划 + 行数），本轮未重复。
