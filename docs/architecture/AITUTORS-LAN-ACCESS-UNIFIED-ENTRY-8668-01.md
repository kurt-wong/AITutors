# AITUTORS LAN ACCESS — UNIFIED ENTRY 8668

- 日期：2026-12-09
- 任务：`AITUTORS-LAN-ACCESS-UNIFIED-ENTRY-8668-01`
- 状态：**IMPLEMENTED / LOCAL + HOST-LAN VERIFIED；第二台物理 LAN 设备待 Owner 实测**
- 边界：仅家庭/办公室 LAN；不做公网端口映射。

## 1. 最终地址

```text
http://192.168.0.88:8668
```

- 主机有线网卡：`192.168.0.88/24`，网关 `192.168.0.1`（Windows 主机）
- WLAN：`192.168.0.51/24`（同网段；入口仍指向有线地址）
- 8666 被 `daily-stock-analysis` 的 `stock-server` 占用，按 Owner 裁决改用 **8668**，未触碰 stock 服务。
- 初次选用的 6668 被 Chromium/Chrome 视为 `ERR_UNSAFE_PORT`（6665–6669 受限段），浏览器在发出请求前就拦截；因此改到 **8668**。
- DHCP 地址保留应针对 **有线以太网** 网卡，不要与 WLAN 混淆。

## 2. 拓扑

```text
LAN 浏览器
  -> Aitutor-nginx (Docker, 0.0.0.0:8668 -> :80)
  -> host.docker.internal:3782 (DeepTutor Next.js)
       -> 127.0.0.1:18010 (DeepTutor FastAPI)
            -> QCore Student API / Retrieval（本机内部，不暴露 LAN）
```

- 只发布 8668；3782/18010 在主机上监听，但通过 Windows 防火墙对 LAN 阻断（loopback 不受影响）。
- PostgreSQL（55432）、Redis（56379）、MinIO（59000/59001）保持 `127.0.0.1` 绑定。

## 3. 代码与配置

| 文件 | 作用 |
|---|---|
| `Infrastructure/docker-compose.yml` | 新增 `nginx` 服务，`0.0.0.0:${AITUTOR_LAN_PORT:-8668}:80` |
| `Infrastructure/nginx/conf.d/aitutors.conf` | 反代 `/` 到 `host.docker.internal:3782`；WebSocket/SSE/大文件/长超时 |
| `Infrastructure/.env.example` | 新增 `AITUTOR_LAN_PORT=8668` |
| `Infrastructure/README.md` | 服务/端口/入口说明 |
| `Infrastructure/scripts/firewall-8668.ps1` | 允许 8668；阻断 LAN 访问 3782/18010（需管理员） |
| `Infrastructure/scripts/start-aitutors-lan.ps1` | 冷启动顺序：Docker 基础设施 → DeepTutor → 验证入口 |
| `%APPDATA%\...\Startup\AITutors-LAN.cmd` | 用户登录自动执行启动脚本 |

## 4. Windows 防火墙

管理员执行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File D:\Project\AITutors\Infrastructure\scripts\firewall-8668.ps1
```

已创建：

| 规则 | 方向 | 动作 | 端口 | 远程地址 | Profile |
|---|---|---|---|---|---|---|
| `AITutors LAN 8668` | Inbound | Allow | TCP 8668 | `192.168.0.0/24` | Private, Public |
| `AITutors Block Internal 3782` | Inbound | Block | TCP 3782 | `192.168.0.0/24` | Private, Public |
| `AITutors Block Internal 18010` | Inbound | Block | TCP 18010 | `192.168.0.0/24` | Private, Public |

- 本机以太网当前网络类别是 **Public**（`Get-NetConnectionProfile`），所以规则必须同时覆盖 Public，否则 LAN 访问会被 Windows 默认策略挡住；RemoteAddress 仍严格限制在 `192.168.0.0/24`。
- 未关闭防火墙。
- 未开放 5432/6379/9000/9001。
- 如果平板/手机使用其他子网，需要把该子网加入 8668 允许规则（不要放开到 Any）。

## 5. 冷启动

1. Docker Desktop 启动，`aitutor-infra` 的容器 `restart: unless-stopped` 自动起来。
2. 运行 `Infrastructure\scripts\start-aitutors-lan.ps1`（本文写于 2026-12-02，当时由一个登录时执行的 `AITutors-LAN.cmd` 包装；当前仓库内没有该 `.cmd`，本机也没有对应的登录计划任务或启动项，所以需要手工运行该脚本；2026-12-13 起它被固定为**日常唯一入口**，自动化测试改用 `scripts\start-aitutors-runtime.ps1`）：
   - 等 Docker 可用；
   - `docker compose up -d`（基础设施 + nginx）；
   - 若 3782/18010 不可达，`deeptutor start --detach --no-browser`；
   - 轮询 3782/18010，最后验证 `http://127.0.0.1:8668/chat`。
3. 日志：`DeepTutor/data/user/runtime/lan-start.log`。

冷启动实测：停止 DeepTutor 后执行脚本，**12 秒**恢复，`/chat` 返回 200。

## 6. 验证结果

| 验证 | 结果 |
|---|---|
| `http://127.0.0.1:8668/chat` | 200 |
| `http://192.168.0.88:8668/chat` | 200 |
| `http://192.168.0.88:8668/api/auth/status` | 200，JSON 正常 |
| WebSocket `ws://192.168.0.88:8668/ws` | 握手成功 |
| SSE `/api/calendar/stream` | 200 `text/event-stream`，持续收到数据 |
| multipart 上传（非法图片） | 400（请求已到达后端，大小/格式校验生效） |
| 冷启动（stop → script） | 12s，入口恢复 200 |
| 内部端口本机可达 | 3782/18010 200（loopback） |
| 内部端口 LAN 阻断规则 | 已创建（3782/18010 Block） |

**未完成**：第二台物理 LAN 设备（平板/手机）实测。当前只能从主机通过 `192.168.0.88:8668` 自测，不能替代外部设备验证；请 Owner 在平板/手机浏览器打开入口确认。

## 7. 运维

```powershell
cd D:\Project\AITutors\Infrastructure
docker compose ps
docker compose logs -f nginx
docker compose restart nginx
```

停止 LAN 入口（不影响数据库）：

```powershell
docker compose stop nginx
```

DeepTutor 本体：

```powershell
cd D:\Project\AITutors\DeepTutor
.\.venv\Scripts\python.exe -m deeptutor_cli.main status --home .
```

## 8. 安全边界

- 仅 LAN，不做路由器端口映射/公网暴露。
- 局域网用户可访问系统及其数据；只允许可信 LAN。
- 未把 3782/18010 发布到 nginx；未开放数据库/Redis/MinIO。
- 8666 的 stock-server 属于另一个项目，本次未修改。
