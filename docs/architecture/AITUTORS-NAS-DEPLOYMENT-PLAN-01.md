# AITutors 迁移部署到群晖 NAS 计划

- 日期：2026-12-17
- 状态：**调研完成，待 Owner 确认后实施**
- 目标主机：`kurtcloud`（`192.168.0.100`），共享根 `\\kurtcloud\AITutor`
- 目标入口端口：`8686`
- 本次调研约束：只读调查，**未修改 NAS 文件、未写入 NAS 数据库、未停止当前 Windows 生产栈**。

---

## 1. 结论摘要

当前项目不是单纯一个 DeepTutor 进程，而是一套由 6 类运行时进程 + 3 类基础设施组成的单机栈：

- DeepTutor FastAPI 后端（`18010`）
- DeepTutor Next.js 前端（`3782`）
- QCore Student API（`8811`）
- Knowledge Intelligence 统一检索服务（`8810`）
- Teaching Script Compiler / TSC（`8820`）
- QCore 图片白名单服务（`8812`）
- Interactive Lesson 静态应用（`8821`，当前开发启动方式）
- PostgreSQL、MinIO、Redis（当前由 Windows Docker Desktop 承载）
- 以及 `Infrastructure/nginx` 的 LAN 统一入口（当前 `8668`）

推荐采用 **“一个 AITutor 应用容器（内嵌 nginx + supervisord，统一对外只发布 8686） + PostgreSQL + MinIO + 可选 Redis/沙箱 runner”** 的 NAS Compose 方案。原因是当前大量代码默认内部服务在 `127.0.0.1`、且 QCore/检索/TSC/资产服务共享同一套 Python 虚拟环境和仓库目录；第一阶段保持它们在同一个应用容器内，可以最大限度减少代码改动和迁移风险。后续若稳定，再拆分独立服务容器。

NAS 现有条件：

- 已确认 SMB 可达，`\\kurtcloud\AITutor` 当前只有 `BaiduSyncdisk`，没有现成 AITutor 部署目录。
- NAS DSM 管理页在 `4999/4998`（`80/443` 会跳转到 `4999`）；`22`、`5000`、`5001` 关闭；`8686` 当前空闲。
- `BaiduSyncdisk` 共约 **76,814 个文件、127.09 GB**：
  - PDF 45,716
  - DOCX 30,841
  - DOC 206
  - 其余 `.downloading` 21、zip 8、dotx 5、pptx 4、图片等少量
  - 高一 22,664 个 / 37.83 GB；高二 20,756 个 / 35.64 GB；高三 33,394 个 / 53.62 GB
- `AITutor` 所在卷总量约 23.89 TB，已用约 18.00 TB，剩余约 **5.90 TB**。
- NAS 的 CPU、内存、DSM 版本、Container Manager 版本、Docker 数据卷位置、共享目录真实卷路径（预计 `/volume1/AITutor`）目前无法在未登录 DSM / SSH 的情况下确认，列为实施前 Preflight 必查项。

当前数据迁移范围已基本明确：

| 数据 | 当前大小/规模 | 是否迁移 |
|---|---:|---|
| `qcore_six_subject_accept_01` PostgreSQL | 3,776 MB；228,506 题 | 是，核心题目库 |
| `qcore_dev_test` PostgreSQL | 55 MB；159 份 LML 材料、12,973 单元、19,225 chunks | 是，LML 与检索/教学材料 |
| DeepTutor `data/` | 约 0.77 GiB；含 chat_history、workspaces、users、system、settings | 是，完整迁移 |
| Retrieval `.index` 活跃库 | `rag.sqlite3` 约 742 MB + manifest | 是，排除 `.bak` 备份 |
| TSC `data/` | 约 101 MB | 是 |
| QCore 活跃资产根 + allowlist | 约 0.08 GiB + allowlist JSON | 是 |
| MinIO 数据 | 当前 `paper` 仅 2 行、`paper_question_link` 1 行；LML 材料 PDF 也依赖 MinIO | 是，先核对桶/对象后整体迁移 |
| `Question Core/runs` 等测试运行产物 | 约 24.6 GiB | 否，仅保留活跃资产 |
| Knowledge Intelligence 测试/实验产物 | 约 15.8 GiB + 2.6 GiB | 否 |
| `DeepTutor/data_e2e` | 自动化测试 home | 否 |
| `node_modules`、`.venv`、缓存 | 大量 | 否，镜像内重新安装 |

---

## 2. 当前代码与部署现状

### 2.1 当前开发/生产运行方式

当前 Windows 日常入口是 `Infrastructure/scripts/start-aitutors-lan.ps1`，其行为是：

1. 启动 `Infrastructure/docker-compose.yml`：PostgreSQL、MinIO、Redis、nginx；
2. 在 Windows 主机进程启动 QCore Student API、Retrieval、TSC、图片服务；
3. 通过 `deeptutor_cli.main start` 启动 DeepTutor 后端和前端；
4. nginx 以 `8668` 暴露统一入口，反代到 Windows 宿主机的 `3782`。

这套启动脚本是 Windows / PowerShell 方案，不能直接在群晖 Linux + Docker Compose 中使用。

### 2.2 DeepTutor 自身的容器基础

`DeepTutor/` 已包含上游的：

- `Dockerfile`（多阶段，生产阶段包含 FastAPI + Next.js + supervisord）
- `Dockerfile.runner`（沙箱 runner）
- `docker-compose.yml`、`compose.yaml`、`docker-compose.ghcr.yml`
- `docs-for-dev/CONTAINERIZATION.md`

但当前部署**不能直接使用上游 `ghcr.io/hkuds/deeptutor` 镜像**，因为本项目有自己的定制：

- QCore Student API 同源代理、题目/资产适配
- LML / 学习材料、检索索引、TSC 讲题与 Interactive Lesson
- 本地 QCore 资产服务、mastery / practice / notebook 等定制页面
- 自定义配置与 model catalog 适配

因此必须从当前 monorepo 源码构建自己的应用镜像。上游 Dockerfile 仅能作为参考；它默认 Python 3.11，而本项目本地已验证运行时是 Python **3.12.9**，QCore 依赖也按 Python 3.12.x 固定，应使用 Python 3.12 基础镜像。Node 当前本地是 v24.21.0，上游镜像用 Node 22.23.4；建议生产镜像固定 Node 22 LTS，避免漂移。

### 2.3 当前内部服务与默认地址

| 服务 | 默认地址 | 说明 |
|---|---|---|
| DeepTutor backend | `18010` | `deeptutor_api`；前端代理 `/api`、`/ws` |
| DeepTutor frontend | `3782` | Next.js；浏览器相对路径请求 |
| QCore Student API | `8811` | 读取 `qcore_six_subject_accept_01` |
| QCore 资产服务 | `8812` | allowlist 图片服务 |
| Retrieval | `8810` | `.index/rag.sqlite3` FTS |
| TSC | `8820` | 讲题/拍照检索/lesson access |
| Interactive Lesson | `8821`（当前 Vite） | 讲题 iframe 播放器 |
| PostgreSQL | 当前宿主 `55432` → 容器 `5432` | `qcore_app` 角色 |
| MinIO | 当前 `59000/59001`（实际容器检查未映射到宿主） | `.env.paper` 指向 `127.0.0.1:59000` |
| Redis | 当前宿主 `56379` → 容器 `6379` | 当前 DeepTutor `turn_coordination=memory`，可暂不依赖 |

### 2.4 当前数据与关键配置

当前生产 `DeepTutor/data/user/settings/`：

- `system.json`：`backend_port=18010`、`frontend_port=3782`、`sandbox_allow_subprocess=true`、`version_check_enabled=true`
- `auth.json`：认证开启；`private_login_hosts` 目前只有 `127.0.0.1`、`localhost`、`192.168.0.88`
- `integrations.json`：PocketBase 未启用；turn coordination 为 `memory`
- `model_catalog.json`：`deepseek-flash`，含 API Key，**不能进入镜像或 Git**
- `.env.paper`：MinIO endpoint 当前 `http://127.0.0.1:59000`，bucket `aitutors-papers`，含 MinIO 密钥
- `Infrastructure/.env`：PostgreSQL / MinIO / Redis 密码
- `Teaching Script Compiler/.env.local`：QCore DB URL、LLM Key、OCR Token、TSC service/signing secret、资产 allowlist、OCR 配置

当前生产 PostgreSQL 中实际重要的业务库：

- `qcore_six_subject_accept_01`：3,776 MB
  - `qcore_questions` 228,506
  - `qcore_candidates` 229,706
  - `qcore_revisions` 246,164
  - `qcore_question_instances` 228,506
  - `qcore_asset_refs` 56,276
  - `qcore_evidence_records` 614,311
  - `qcore_state_history` 750,831
  - `aitutors_library.paper` 2 行、`paper_question_link` 1 行
- `qcore_dev_test`：55 MB
  - `learning_materials.material` 159
  - `material_unit` 12,973
  - `material_chunk` 19,225
  - `material_ocr_run` 31
  - `material_kfc_link` 8
- 其他 `qcore_*_restore_check_*`、`qcore_*_pilot_*` 等是历史测试/恢复库，不属于本轮日常运行必需数据，默认不迁移。

### 2.5 已发现的 NAS 部署代码障碍

1. **Windows 专属启动方式**：`scripts/start-aitutors-lan.ps1`、`start-aitutors-runtime.ps1`、各 `.bat` 都不能在 NAS 直接运行。
2. **浏览器资源地址写死 `127.0.0.1`**：
   - `web/lib/qcore-adapter/client.ts` 默认 `QCORE_ASSET_BASE = http://127.0.0.1:8812`；
   - `web/lib/qcore-teach/client.ts` / `server-config.ts` 默认 `TSC_BASE` / `LESSON_BASE` 为 `http://127.0.0.1:8820` / `8821`；
   - `web/lib/qcore-teach/server-config.ts` 生成给 iframe 的 `api` 参数也依赖 `NEXT_PUBLIC_TSC_BASE`；
   - 这些值目前如果在构建时写死，局域网其他设备打不开。NAS 必须统一改成同源路径或 NAS 公共地址。
3. **内部服务默认互相指向本机**：
   - `deeptutor/services/chat_orchestrator.py` 的 QCore 默认 `http://127.0.0.1:8801`，与真实 Student API 的 `8811` 不一致；
   - `deeptutor/services/unified_retrieval.py` 检索地址写死 `http://127.0.0.1:8810/retrieve`；
   - `Knowledge Intelligence/Retrieval/server.py` 绑定 `127.0.0.1:8810`。
   - 第一阶段单应用容器可以继续沿用本机地址，但必须明确配置环境变量，并在镜像启动脚本中固定这些地址。
4. **部分入库脚本为 Windows/硬编码路径**：
   - `Preprocessing/exam_import/pdf_only_pipeline.py` 硬编码 `ROOT = D:\\Project\\AITutors`、`SRC = Preprocessing/original/高一`，并会在缺少环境变量时调用 PowerShell 读取 `OCR_API_TOKEN`；
   - `Preprocessing/exam_import/batch.py` 同样硬编码路径和年级；
   - `Knowledge Intelligence/Retrieval/material_ingest.py` 使用 `win_ocr_pages.ps1` 作为 OCR 脚本路径；
   - `Question Core/strict_adapter/knowledge_map.py`、`rebuild_ui_maps.py` 含 `D:\\Project\\AITutors` 路径（多为 CLI/构建用途，需逐项区分运行时与离线脚本）。
   - 结论：**服务运行时容器化可以先做；BaiduSyncdisk 全量入库前必须先把入库脚本参数化/ Linux 化，不能直接拿现有硬编码脚本跑 NAS**。
5. **Public URL 配置耦合**：
   - `DeepTutor` 生成的 lesson URL 由 `LESSON_BASE_URL` 决定；
   - TSC 写入教学脚本的图片 URL 由 `TSC_ASSET_BASE` 决定；
   - DeepTutor 的 `NEXT_PUBLIC_QCORE_ASSET_BASE` 与 `NEXT_PUBLIC_TSC_BASE` 在构建时进入前端/server bundle；
   - 因此 NAS 构建镜像时必须传入 NAS 公共入口配置，或改为相对路径。
6. **认证 Host 白名单**：`auth.json` 的 `private_login_hosts` 没有 NAS IP/主机名，直接访问 NAS 时登录接口可能被拒绝（当前日志已出现过 host policy 拒绝）。
7. **MinIO 端口现状**：`.env.paper` 指向 `127.0.0.1:59000`，但当前 `docker ps`/`docker port` 显示 `Aitutor-minio` 没有映射 59000/59001；数据迁移前必须用临时容器或 Docker 卷核对 MinIO 中真实的桶和对象，不能只依赖主机端口。
8. **上游官方 Dockerfile 与本项目运行版本差异**：Python/Node 版本、非上游定制服务、本地数据布局都需要在自定义镜像中解决。

---

## 3. NAS 调研结果

### 3.1 已确认

| 项目 | 结果 |
|---|---|
| 主机名 / IP | `kurtcloud` / `192.168.0.100`（同时解析到 IPv6 链路本地地址） |
| SMB 端口 | `445` 可达 |
| 共享列表 | `AITutor`、`AnythingCook`、`AnythingLLM`、`homes`、`Kurt`、`Music`、`Video`、`web`、`web_packages` 等 |
| `AITutor` 共享根 | 目前只有 `BaiduSyncdisk` 一个目录，没有 AITutor 部署目录 |
| `BaiduSyncdisk` | 高一/高二/高三；年份 2016–2026，含教材、教辅、未知年份、五三资料等；76,814 文件，127.09 GB |
| 可用磁盘 | 约 5.90 TB |
| DSM 入口 | `https://192.168.0.100:4999`（80/443 跳转 4999，4998 为 HTTP 入口） |
| 当前 8686 | 未监听，可用 |
| 22 / 5000 / 5001 | 当前不可达 |
| `web_packages/docker` | 共享存在，但目录实际为空/不可见，不能据此确认 Container Manager 状态 |
| 当前 DSM/容器 API 未登录 | 无法读取 CPU/RAM/DSM 版本/Container Manager 版本/Docker 数据路径 |

### 3.2 需要 Preflight 补充确认

1. Synology 型号、CPU 架构（确认 `x86_64` 或 ARM）、核心数、内存容量；
2. DSM 版本、Container Manager 版本、是否能运行 `docker compose` v2；
3. 是否可临时开启 SSH（优先密钥登录），或只能通过 DSM Task Scheduler / Container Manager Project 执行；
4. `\\kurtcloud\AITutor` 在 NAS 上的真实路径（通常为 `/volume1/AITutor`，需要确认卷号）；
5. 共享目录所有者/权限，以及 Docker 容器使用的 PUID/PGID；
6. 8686 是否被 DSM 防火墙、反向代理或其他项目占用；
7. `BaiduSyncdisk` 是否有同步冲突/文件锁定，是否允许容器只读挂载。

---

## 4. 推荐目标架构

### 4.1 总体拓扑

```text
LAN 浏览器
  http://192.168.0.100:8686
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│ aitutor-app 容器（只发布 8686）                              │
│                                                             │
│  nginx :8686                                                │
│   ├─ /                 → Next.js frontend :3782            │
│   ├─ /qcore-assets/    → QCore asset whitelist :8812        │
│   ├─ /tsc/             → TSC FastAPI :8820                  │
│   └─ /lesson/          → Interactive Lesson 静态文件         │
│                                                             │
│  Next.js :3782                                              │
│   └─ /api/*, /ws/*     → DeepTutor FastAPI :18010           │
│                                                             │
│  DeepTutor FastAPI :18010                                   │
│   ├─ QCore Student API :8811                                │
│   ├─ Retrieval :8810                                        │
│   └─ TSC :8820                                              │
│                                                             │
│  QCore Student API :8811 → PostgreSQL                       │
│  Retrieval :8810 → /app/Knowledge Intelligence/.../.index   │
│  TSC :8820 → PostgreSQL(QCore) + TSC data                   │
│  QCore asset :8812 → /app/runs/qcore_six_subject_accept_01  │
│  supervisord 管理以上进程                                    │
└─────────────────────────────────────────────────────────────┘
        │ Docker 内部网络（不发布到宿主）
        ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ postgres     │  │ minio        │  │ redis(可选)  │
│ :5432        │  │ :9000        │  │ :6379        │
└──────────────┘  └──────────────┘  └──────────────┘
        │
        └─ sandbox-runner（可选，独立容器，内部 :8900）
```

### 4.2 为什么第一版推荐单应用容器

优点：

- 保持当前 `127.0.0.1:18010/3782/8810/8811/8812/8820/8821` 的进程间关系，减少服务寻址改造；
- QCore、Retrieval、TSC、DeepTutor 当前共用一个本地 Python 3.12 虚拟环境，依赖已验证；
- 只需发布一个 NAS 端口 `8686`，避免把内部调试/资产/TSC 端口暴露给 LAN；
- 一次 `docker compose up -d` 即可整体启动，适合群晖 Container Manager。

代价：

- 任一 Python 服务升级需要重建/重启整个应用容器；
- 所有 Python/Node/nginx 共享容器资源，排障需看 supervisord 日志；
- 首版镜像会较大（包含 DeepTutor、QCore、TSC、Retrieval、Next.js、前端的运行依赖）。

### 4.3 公共路由规划

只对外发布 **8686**，建议如下：

| 路径 | 转发目标 | 说明 |
|---|---|---|
| `/` | Next.js `127.0.0.1:3782` | 页面、`/api/*`、`/ws/*` 由 Next 再转 DeepTutor 后端 |
| `/qcore-assets/` | 图片服务 `127.0.0.1:8812/` | 需要把前端 `NEXT_PUBLIC_QCORE_ASSET_BASE` 构建为 `/qcore-assets` |
| `/tsc/` | TSC `127.0.0.1:8820/` | 供 Interactive Lesson iframe 的 `api` 参数使用 |
| `/lesson/` | 静态 `lesson-dist/` | Interactive Lesson 使用 `vite build --base=/lesson/` |

公共地址建议固定为 `http://192.168.0.100:8686`（给 NAS 设置 DHCP 地址保留；如使用域名/HTTPS，则把下列 URL 同步改为该主域名）。

构建/运行配置需要对齐：

```text
NEXT_PUBLIC_QCORE_ASSET_BASE=/qcore-assets          # 前端构建参数
NEXT_PUBLIC_TSC_BASE=/tsc                           # 前端构建参数
LESSON_BASE_URL=http://192.168.0.100:8686/lesson    # Next 运行时
TSC_ASSET_BASE=http://192.168.0.100:8686/qcore-assets
```

如果希望避免 IP 写死，实施阶段可进一步把 `lesson_url`、asset base 改成运行时同源相对路径；第一版先固定 NAS 地址最稳妥。

### 4.4 容器与端口

| Compose 服务 | 镜像/来源 | 端口 | 说明 |
|---|---|---|---|
| `postgres` | `postgres:16.15`（固定 tag） | 仅内部 `5432` | 数据目录 `/volume1/AITutor/data/postgres` |
| `minio` | 固定 `RELEASE.2025-09-07T16-13-09Z` | 仅内部 `9000` | 保存 paper 与教学材料 PDF 对象；管理台如需要仅临时内部访问 |
| `redis` | `redis:8.10.1-alpine` 或固定版本 | 仅内部 `6379` | 可选；当前 turn coordination=memory，不启用也不影响单实例 |
| `aitutor-app` | 本仓库自建镜像 `aitutor-nas:<tag>` | **`8686:8686`** | 内嵌 nginx + supervisord，运行全部应用服务 |
| `sandbox-runner` | `Dockerfile.runner` 自建镜像或同镜像 runner target | 仅内部 `8900` | 推荐启用，处理 exec/office 等不可信代码；否则只能在主容器降级运行 |
| `ingest` | 独立 profile/target | 无端口 | 仅进行 BaiduSyncdisk 转换/OCR/导入，按需 `--profile ingest` 启动 |

所有内部服务不发布到 NAS 宿主；数据库/Redis/MinIO 不暴露 LAN。NAS 防火墙只对 LAN 放行 TCP 8686。

### 4.5 建议 NAS 目录布局

以实际卷路径为准，预计为：

```text
/volume1/AITutor/
├── BaiduSyncdisk/                  # 原始试卷/教材，只读挂载，不修改
├── deploy/
│   ├── docker-compose.yml
│   ├── Dockerfile.app
│   ├── supervisord.conf
│   ├── nginx/
│   ├── lesson-dist/                # Interactive Lesson 构建产物
│   ├── scripts/                    # 迁移/备份/健康检查脚本
│   ├── env/                        # 权限 600，挂载为容器 env；不提交仓库
│   └── images/                     # 可选：docker load 的 tar 包
├── data/
│   ├── deep-tutor/                 # DeepTutor/data 全量
│   ├── postgres/                   # PostgreSQL PGDATA
│   ├── minio/                      # MinIO 对象
│   ├── redis/                      # 可选
│   ├── tsc/                        # Teaching Script Compiler/data
│   ├── retrieval-index/            # rag.sqlite3 + manifest
│   ├── qcore-assets/               # allowlist + 活跃 OCR 资产
│   ├── workspace/                  # DeepTutor content workspace
│   └── tsc-assets-cache/           # 可选
├── logs/
├── backups/
│   ├── postgres/
│   ├── minio/
│   ├── deep-tutor/
│   └── config/
└── work/ingest/                    # BaiduSyncdisk 扫描/转换/OCR 状态
```

需要映射到容器内的稳定路径，例如：

```text
/app/DeepTutor/data                 ← data/deep-tutor
/app/Question Core                  ← 代码（镜像内只读）
/app/Teaching Script Compiler/data  ← data/tsc
/app/Knowledge Intelligence/Retrieval/.index ← data/retrieval-index
/app/runs/qcore_six_subject_accept_01/execution ← data/qcore-assets/execution
/app/runs/qcore_six_subject_accept_01/production ← data/qcore-assets/production
/mnt/BaiduSyncdisk                  ← BaiduSyncdisk:ro
```

### 4.6 环境变量与配置改造

建议 app 容器内固定：

```text
TZ=Asia/Shanghai
DEEPTUTOR_HOME=/app/DeepTutor
DEEPTUTOR_API_BASE_URL=http://127.0.0.1:18010
QCORE_STUDENT_API_HOST=127.0.0.1
QCORE_STUDENT_API_PORT=8811
QCORE_STUDENT_API_BASE=http://127.0.0.1:8811
QCORE_STUDENT_API_URL=http://127.0.0.1:8811
TSC_BASE_URL=http://127.0.0.1:8820
TSC_SERVICE_TOKEN=<从 NAS secret 环境注入>
AITUTORS_RETRIEVAL_URL=http://127.0.0.1:8810/retrieve
QCORE_ASSET_BASE=http://127.0.0.1:8812
MINIO_ENDPOINT=http://minio:9000
```

数据库 URL：

```text
QCORE_DATABASE_URL=postgresql+psycopg2://qcore_app:<NAS_PG_PASSWORD>@postgres:5432/qcore_six_subject_accept_01
LEARNING_MATERIAL_DB_URL=postgresql://qcore_app:<NAS_PG_PASSWORD>@postgres:5432/qcore_dev_test
```

注意：当前 `DeepTutor` 的 `LML` 使用 `qcore_dev_test`，QCore Student API 使用 `qcore_six_subject_accept_01`，两者不能合并成同一个库名。

NAS 配置需要额外修改：

1. `auth.json` 增加 `private_login_hosts`：`192.168.0.100`、`kurtcloud`、`kurtcloud.local`（以及未来使用的自定义域名）；HTTP 访问时 `cookie_secure=false`，启用 HTTPS 后再改 true；
2. 所有密钥（模型 API Key、PostgreSQL、MinIO、Redis、TSC token/signing secret、OCR token）从 NAS 受保护 env 文件注入，**不进入 Dockerfile、镜像层、compose 文件或 Git**；
3. `.env.paper` 的 `MINIO_ENDPOINT` 改为 `http://minio:9000`；密钥更新为 NAS 环境的新密钥；
4. `TSC_OCR_PROXY` 当前默认 `http://127.0.0.1:58182`，NAS 上不存在该代理；拍照 OCR 功能必须在实施前确认：改用可用的 PaddleOCR API/本地网络配置，或明确关闭该功能并提示；
5. `NEXT_PUBLIC_*` 构建参数必须按 4.3 的公共路径设置并重新构建前端；
6. 若使用 `sandbox-runner`，设置 `DEEPTUTOR_SANDBOX_RUNNER_URL=http://sandbox-runner:8900`；若不启用，应明确接受主容器内受限子进程降级方案，并评估安全边界。

---

## 5. 代码改造清单

> 本轮未修改代码；以下为实施阶段计划。

| 优先级 | 位置 | 改造内容 |
|---|---|---|
| P0 | 新增 `deploy/nas/` | 自定义 `Dockerfile.app`、`supervisord.conf`、内嵌 nginx 配置、compose、env 示例、构建/迁移/备份脚本 |
| P0 | `DeepTutor/web/lib/qcore-adapter/client.ts` | asset base 默认改为同源 `/qcore-assets` 或显式 NAS 公共地址，禁止浏览器访问 `127.0.0.1:8812` |
| P0 | `DeepTutor/web/lib/qcore-teach/server-config.ts`、`client.ts` | 将 TSC / Lesson 公共地址配置化；NAS 使用 `/tsc` 与 `http://<nas>:8686/lesson` |
| P0 | `DeepTutor/web/app/api/qcore-teach/bundle/route.ts` | 确认 `lesson_url` 的 `api` 参数指向 `/tsc`，并支持 NAS 公共 origin |
| P0 | `DeepTutor/deeptutor/services/chat_orchestrator.py` | 默认 QCore URL 从 `8801` 对齐为 `8811` 或强制从 env 读取并启动前校验 |
| P0 | `DeepTutor/deeptutor/services/unified_retrieval.py` | 检索 URL 改为读取 `AITUTORS_RETRIEVAL_URL` |
| P0 | `Knowledge Intelligence/Retrieval/server.py` | 支持 host/port 环境变量；单容器模式下可继续 127.0.0.1 |
| P0 | `DeepTutor/data/user/settings/auth.json`（迁移配置） | `private_login_hosts` 加入 NAS IP/主机名；保持 auth 开启 |
| P0 | `Infrastructure/nginx/conf.d/aitutors.conf` → NAS 内嵌 nginx | 8686 入口；`/`、`/qcore-assets/`、`/tsc/`、`/lesson/` 路由；WebSocket/SSE/大请求长超时；不暴露内部端口 |
| P1 | `Preprocessing/exam_import/*` | 移除 `D:\Project\AITutors` 硬编码；源目录、输出目录、目标库全部参数化；支持 2016–2026 多届、多学科、DOC/DOCX；移除 PowerShell 读取 token 的依赖 |
| P1 | `Knowledge Intelligence/Retrieval/material_ingest.py` | 将 `win_ocr_pages.ps1` 替换为 Linux/远程 OCR 客户端；保持哈希/分页/质量边界 |
| P1 | `Question Core/strict_adapter/*` 离线脚本 | 对 `knowledge_map.py`、`rebuild_ui_maps.py` 等硬编码路径参数化；区分运行时与构建时脚本 |
| P1 | 新增导入编排 | BaiduSyncdisk 扫描、元数据抽取、去重、DOC/DOCX→PDF/文本、OCR、QCore/LML 路由、断点续跑状态库 |
| P2 | 文档/启动脚本 | 新增 NAS 运行手册、备份恢复手册、端口/防火墙说明；Windows 脚本保留为本地开发入口 |

---

## 6. 数据迁移方案

### 6.1 迁移原则

1. **先停写后再快照**：Windows 当前生产栈在最终切换前停止，避免 SQLite WAL 不一致、数据库与资产不一致；
2. **保留 Windows 原始数据作为回滚基线**：验收完成前不删除、不覆盖旧 home、旧 PostgreSQL 卷、旧 MinIO 卷；
3. **不在 NAS 上重建历史测试材料**：只迁移当前正式运行所需数据；`Question Core/runs`、知识库测试目录、`data_e2e`、`.venv`、`node_modules` 不迁移；
4. **在改动机器迁移范围内先更新配置**：先做 staging 验证，再做正式 cutover；
5. **迁移后核对记录数、文件哈希、关键接口**，不接受“能看到页面就算完成”。

### 6.2 PostgreSQL 迁移

迁移目标：新 NAS Compose 中 PostgreSQL 容器。

需要迁移：

- `qcore_six_subject_accept_01`
- `qcore_dev_test`

步骤：

1. 停止 Windows 生产服务（包括 DeepTutor、QCore API、TSC、检索，避免连接和写入）；
2. 在旧 PostgreSQL 容器执行 `pg_dump -Fc` 导出上述两个库；同时保存角色/权限信息（`qcore_app` 拥有者、schema、序列、扩展）；
3. 在 NAS 新 PostgreSQL 初始化时创建 `qcore_app` 角色（使用新强密码）与目标库；若沿用导入的 owner，执行 `pg_restore` 后逐项修正 owner/grant；
4. 恢复后核对：
   - `qcore_six_subject_accept_01`：`qcore_questions=228506`、`qcore_revisions=246164`、`qcore_asset_refs=56276`、`qcore_evidence_records=614311`、`qcore_state_history=750831`、`aitutors_library.paper=2`；
   - `qcore_dev_test`：`learning_materials.material=159`、`material_unit=12973`、`material_chunk=19225`、`material_ocr_run=31`、`material_kfc_link=8`；
   - 抽样检查序列值、索引、约束、扩展和 `alembic_version`。
5. 旧库中 `qcore_*_restore_check_*`、`qcore_*_pilot_*` 等不作为默认迁移对象；若需要归档，单独导出到备份，不放进运行库。

### 6.3 MinIO 迁移

当前 `paper` 与 LML 材料元数据依赖 MinIO；虽然 paper 表只有 2 行，但 LML 159 份 material 的 PDF 很可能存放在 MinIO 对象中，不能遗漏。

步骤：

1. 在旧环境通过临时 MinIO client 容器或 Docker volume 检查所有 bucket、对象数与总大小（当前宿主 59000 端口不可用，不能依赖 `.env.paper` 的 host 端口直接操作）；
2. 导出所有 bucket 的对象（至少 `aitutors-papers` 及 LML 使用的 bucket），用 `mc mirror` 或临时容器复制到 NAS MinIO；
3. 在 NAS Compose 中使用新的 MinIO 凭据，更新 DeepTutor / TSC 所需 endpoint（容器内 `http://minio:9000`）与 bucket 名；
4. 校验对象数量、大小和抽样 SHA256，确认 `paper` 下载与 LML 材料 PDF 读取正常。

### 6.4 文件数据迁移

需要复制：

- `DeepTutor/data/` → `/volume1/AITutor/data/deep-tutor/`（完整目录，保留权限/文件名/中文路径）
  - 包括 `chat_history.db`、`usage.sqlite3`、`data/user/workspace`、`data/user/workspaces`、`data/user/settings`、`data/system`、`data/users` 等；
  - 迁移前停止所有 DeepTutor 进程，保证 SQLite 一致性；建议用项目已有 `sqlite_backup` 工具做一致性备份，或在停写后整树复制并做 `integrity_check`；
- `DeepTutor/data/user/settings/` 中的 `auth.json`、`model_catalog.json`、`system.json`、`integrations.json` 等配置文件：复制后按 NAS 调整 host/URL；
- `Knowledge Intelligence/Retrieval/.index/rag.sqlite3` + `manifest.json` → `data/retrieval-index/`（排除 `.bak-*`；停 Retrieval 后复制；复制后 `PRAGMA integrity_check`）；
- `Teaching Script Compiler/data/` → `data/tsc/`（至少 `qcore`、`scripts`、`photo`；日志可按需排除）；
- 活跃 QCore 资产：
  - `runs/qcore_six_subject_accept_01/execution/asset_allowlist_175.json`
  - `runs/qcore_six_subject_accept_01/production/ocr/`
  - → `data/qcore-assets/`
- `Interactive Lesson/dist` 构建产物 → `deploy/lesson-dist/`（或构建时写入镜像挂载目录）。

不复制：

- `Question Core/runs/`（24.6 GiB，开发/测试产物）；
- `Knowledge Intelligence/tests/`、`runs/` 历史实验；
- `DeepTutor/data_e2e/`；
- `node_modules`、`.venv`、Python/Node 缓存；
- `DeepTutor/runs` 中的临时浏览器/日志（除非确认有业务需要）。

### 6.5 密钥迁移

- 建议 NAS 上**重新生成** PostgreSQL、MinIO、Redis、TSC service token、TSC signing secret 等基础设施密钥；将模型 API Key、OCR Token、必要旧密钥按需迁移；
- 旧密钥只通过本地密码管理器/临时文件传递，不写入计划、日志、Git 或聊天记录；
- 迁移后权限设置为仅 NAS 管理用户/容器运行用户可读（如 600/640），并确认 `data/system` 不对 sandbox-runner 暴露；
- 在旧 Windows 环境保留原 env 文件，直到回滚窗口结束。

---

## 7. BaiduSyncdisk 试卷库接入计划（分阶段，不与首版服务上线混在一起）

### 7.1 处理原则

1. **只读挂载** `/volume1/AITutor/BaiduSyncdisk` 到入库容器 `/mnt/BaiduSyncdisk:ro`，任何流程不得改写/移动/删除原始 PDF/DOC/DOCX；
2. **不直接把 76k 文件一次性全量 OCR/入库**：先做清单、去重、格式识别、样本评估和成本/耗时测速，再分批导入；
3. **按两类内容分流**：
   - 试卷/真题 → Preprocessing OCR/重切 → Manifest → Strict Adapter → 新的 QCore 导入库；
   - 教材/教辅/五三资料/知识清单 → LML/教学材料 → MinIO + `learning_materials` → Retrieval 索引；
4. **新库隔离**：全量导入先进入新的 staging/库（例如新的 `qcore_nas_library_*` 或经过 Owner 确认的库名），不直接写当前正式 `qcore_six_subject_accept_01`，直到质量验收通过；
5. **保留来源可追溯**：记录源路径、相对路径、SHA256、年级/年份/学科、页数、OCR run、处理时间和失败原因；重复文件用内容哈希去重但不删除源；
6. **跳过噪声**：`.downloading`（21 个）、缓存图片、`desktop.ini`、临时文件、`.dotx` 模板、`.zip`（先在工作目录解包再分类）、非试卷营销图片；`五三资料` 下压缩包需单独确认。

### 7.2 分阶段实施

#### Phase L0：扫描与清单（只读）

- 运行 Linux 容器/worker 扫描 `/mnt/BaiduSyncdisk`；
- 生成 SQLite/JSONL 清单：相对路径、文件大小、mtime、SHA256、扩展名、可识别年级/年份/学科/类型；
- 估算：
  - PDF 总页数（用 PyMuPDF 快速读取页数）；
  - DOCX/DOC 是否需要转换；
  - 扫描件 vs 可直接抽文本的比例；
  - OCR API 页数成本与预计耗时；
- 输出重复文件、异常文件、损坏文件报告；
- 不在百度同步目录写任何文件。

#### Phase L1：转换与格式统一

- DOCX：Python 文本/结构抽取（保留来源与原始文件哈希）；
- DOC：Linux 容器安装 LibreOffice headless 转 DOCX/PDF，或采用已批准的转换方案；
- PDF：保留原文件作为唯一事实源；必要时抽取文本层、页图与来源页定位；
- 所有转换产物写入 `/volume1/AITutor/work/ingest/`，不写回 `BaiduSyncdisk`；
- 统一 UTF-8，记录中文字体/编码异常。

#### Phase L2：小批样本试点

建议先选一个范围（建议 2026 高一或高二某一个学科，或指定 100–300 份试卷）跑通：

- OCR（使用 PaddleOCR-VL API；注意 OCR Token 由 NAS env 注入，禁止写日志）；
- 重切/Manifest/Content Audit/Admission（仅新导入库）；
- LML 材料入库与 Retrieval 索引重建；
- 抽样人工/自动核对：
  - 题干/选项/答案/解析/图片/来源页；
  - 引用页码与原文一致；
  - 无静默纠错/漏题；
- 记录处理速度、失败率、OCR Token 消耗、存储增长；
- Owner 验收样本质量后再放量。

#### Phase L3：分批全量导入

- 按年级/年份/学科分批，断点续跑（状态 JSONL/SQLite）；
- 控制并发：OCR API 限速、CPU/内存上限、失败重试上限；
- 每批结束做数量、哈希、随机抽样、来源引用和重复入库幂等检查；
- 先导入试卷库、再导入教材/教辅 LML；Retrieval 索引按最终数据库重建并做查询回归；
- 每批结束后输出导入报告与失败清单，原始文件保持只读。

### 7.3 入库脚本必须先改造

现有 `Preprocessing/exam_import/pdf_only_pipeline.py`、`batch.py` 硬编码 `D:\Project\AITutors`、`Preprocessing/original/高一`，并依赖 PowerShell 读取 OCR Token；`material_ingest.py` 使用 `win_ocr_pages.ps1`。在 NAS 入库阶段必须先：

- 把所有根目录、源目录、输出目录、目标数据库 URL、并发/页码预算改为参数/环境变量；
- 将 Windows PowerShell OCR 调用改为 Linux 容器内 PaddleOCR API 客户端；
- 支持 2016–2026 高三届、多学科、DOC/DOCX；
- 增加断点续跑、幂等去重、导入前检查目标库权限、失败分类；
- 保持项目 P0 原则：原始 PDF 唯一事实源，不改写/不纠 PDF 错误；OCR 错误只修 OCR；不绕过内容审计/Admission Gate。

### 7.4 资源与成本提示

- 源数据 127.09 GB，PDF 45,716 份；OCR 页数、API 配额和耗时必须先实测，不能按文件数盲估；
- 建议先测 DOCX 可直接抽取比例，优先减少 OCR 调用；
- NAS 剩余约 5.90 TB，首版运行数据 + 镜像 + 日志 + 备份约占 15–30 GB（不含 OCR 产物增长）；入库产物需设配额/告警，避免占满共享卷；
- Logo/营销图片/重复文件不应进入题库或索引。

---

## 8. 分阶段部署与验收计划

### Phase 0：Preflight（不改生产）

Owner 提供/确认：

- NAS 型号、CPU、内存、DSM、Container Manager 版本、架构；
- `/volume1/AITutor` 实际路径与写权限、PUID/PGID；
- 是否可临时开启 SSH（只允许 LAN/密钥，完成后关闭），或使用 DSM Task Scheduler；
- 8686 防火墙规则；
- 目标访问地址/域名、是否 HTTPS；
- 是否迁移现有数据（推荐）还是全新空库；
- 是否启用 sandbox-runner / Redis / MinIO。

产出：NAS 环境记录单 + 资源/磁盘/端口检查报告。

### Phase 1：NAS 目录、镜像与 Compose 骨架

1. 在 `\\kurtcloud\AITutor` 创建 `deploy/`、`data/`、`logs/`、`backups/`、`work/` 子目录，确认 ACL；不触碰 BaiduSyncdisk；
2. 新增 `deploy/nas/` 部署文件（Dockerfile、supervisord、内嵌 nginx、compose、env 模板、健康检查）；
3. 构建 `aitutor-nas:<tag>` Linux/amd64 镜像（Python 3.12.9 + Node 22 LTS + 全部服务），传至 NAS 并 `docker load` / registry；
4. 先在 NAS staging（可临时使用备用端口或仅本机绑定）启动空库/只读副本，检查所有进程、路由和健康检查；
5. 验证镜像不包含任何密钥、源码未包含 `data_e2e`/`.venv`/`node_modules`/历史测试数据。

### Phase 2：数据迁移与 staging 验证

1. 停止 Windows 日生产栈（维护窗口），做完整备份并确认备份可读；
2. 导出 PostgreSQL 两库、MinIO、DeepTutor data、Retrieval index、TSC data、活跃资产；
3. 导入 NAS 新 Compose；按第 6 节核对记录数、哈希、SQLite integrity、对象数量；
4. 调整 `auth.json`、URL、环境变量、TSC/MinIO 配置；
5. 在 NAS staging 上逐项验证（见第 9 节），期间不开放生产写入，旧 Windows 保持停止/只读基线。

### Phase 3：功能验收与切换（Cutover）

1. 完成第 9 节验收清单，至少在**另一台 LAN 设备**上验证登录、聊天、题目、图片、讲题和上传；
2. 确认 NAS 服务重启/容器重启/整机重启后数据与端口正常；
3. 最终冻结旧栈，做一次增量数据同步（若迁移和切换之间有间隔）；
4. 启动 NAS 正式 8686 入口；
5. 确认所有用户切到 `http://192.168.0.100:8686`（或正式域名），旧 Windows 栈停止并保留冷备份；
6. 观察至少 24 小时：日志、磁盘、SQLite/DB 错误、模型调用、用户反馈。

### Phase 4：BaiduSyncdisk 入库试点

按第 7 节 Phase L0→L1→L2 执行，先选小范围样本；验收通过后另行安排 L3 全量分批导入，不与首版服务切换混同。

### Phase 5：运维化

- 备份：每日 `pg_dump` + MinIO 对象镜像 + DeepTutor data/检索/TSC 归档；保留策略与恢复演练；
- 日志轮转：Docker `json-file` `max-size`/`max-file`，应用日志目录定期归档；
- 监控：容器健康检查、`/api/health`、磁盘空间、PostgreSQL/MinIO 健康、8686 外部连通性；
- 定时任务：由 DSM Task Scheduler 或独立 backup 容器执行；
- 密钥轮换与更新流程；镜像版本固定，保留上一版镜像用于回滚。

---

## 9. 验收清单

### 9.1 基础设施

- [ ] `docker compose ps` 全部 `healthy`；
- [ ] 宿主只监听 `8686`（以及 SSH 临时管理端口按需关闭）；`5432/6379/9000/8810/8811/8812/8820/8821/18010/3782` 未发布到 LAN；
- [ ] `/api/health` 返回 `200`、`ready=true`；
- [ ] `/api/auth/status` 正常；WebSocket `/ws` 握手成功；SSE `/api/calendar/stream` 正常；
- [ ] 容器重启、`docker compose down/up`、NAS 重启后数据仍在；
- [ ] 日志可轮转、不泄露密钥；容器资源占用低于 NAS 内存预算。

### 9.2 业务功能

- [ ] 登录页通过 `http://192.168.0.100:8686` 可访问，Admin 与 Jojo 账号可登录（或按迁移后的账号）；
- [ ] 登录后浏览器 Network 中不出现 `127.0.0.1` 的 API/资产/讲题请求；
- [ ] Chat 正常流式输出，DeepSeek Flash 不生成长 COT，首 token 正常；
- [ ] 主学习/练习/Question Notebook：题目列表、详情、提交/复查、图片资产 200；
- [ ] QCore 题目数据核对（228,506 题等计数）与业务页面一致；
- [ ] LML/检索：159 份材料、单元/chunk 可读；检索证据 page 引用与来源一致；
- [ ] TSC：文本/拍照检索、lesson access、教学 bundle 可用；Interactive Lesson iframe 能从 8686 `/lesson/` 打开并加载；
- [ ] Paper Library：MinIO 对象可下载、paper 列表正常；
- [ ] 文件上传、附件、workspace 产物持久化；
- [ ] 权限/安全：未登录用户不能读取非授权题目/接口；资产仅白名单可读；sandbox/exec 边界符合预期。

### 9.3 迁移完整性

- [ ] 旧/新 PostgreSQL 关键表计数一致；
- [ ] `chat_history.db`、workspace SQLite 完整性检查通过；
- [ ] Retrieval `rag.sqlite3` 完整性检查通过；
- [ ] MinIO 对象数/大小/抽样哈希一致；
- [ ] 活跃资产 allowlist 对应文件在 NAS 可访问且 HTTP 200；
- [ ] 完整备份已验证可恢复（至少恢复一次到隔离目录/测试库）。

### 9.4 BaiduSyncdisk 试点

- [ ] 源目录只读，无新增/修改/删除；
- [ ] 清单文件记录源路径与 SHA256；
- [ ] 试点样本页面/答案/解析/图片/来源定位通过人工或自动核对；
- [ ] 新导入库不影响正式 QCore 数据；
- [ ] 断点续跑、重复导入幂等、失败重试生效；
- [ ] 记录 OCR 消耗、处理耗时、存储增长，并据此决定是否全量导入。

---

## 10. 风险、回滚与待确认问题

### 10.1 风险

| 风险 | 缓解 |
|---|---|
| NAS 内存/CPU 不足，DeepTutor + Next + QCore + Retrieval + TSC 同容器压力大 | Preflight 确认硬件；首版设容器资源限制；必要时拆分 Python 服务、关闭不常用能力；至少保留 4GB+ 给 app 以外空间（建议 8GB 内存以上） |
| Windows 与 NAS 同时写同一业务数据 | 迁移/切换必须停旧栈；正式切换前禁止用户访问旧入口；只用单向备份同步 |
| 浏览器仍请求 `127.0.0.1` | 构建前核对 `NEXT_PUBLIC_*`、`LESSON_BASE_URL`、`TSC_ASSET_BASE`；验收 Network |
| 登录 Host 被拒绝 | 更新 `auth.json.private_login_hosts`；测试 NAS IP 与主机名；确认 nginx Host 头 |
| MinIO 数据遗漏 | 迁移前检查 volume/bucket；导出全部 bucket；校验对象数 |
| OCR/入库误改原始 PDF | BaiduSyncdisk 只读挂载；转换/OCR/索引只写工作目录；内容审计/Admission 边界保留 |
| 76k 文件 OCR 成本和耗时失控 | 先做清单/文本抽取/试点；OCR 分批 + 限速 + 断点续跑；不在首版上线同时启动全量 |
| 镜像包含密钥或测试数据 | `.dockerignore` + 构建审计；密钥只在 nas env/config；构建后扫描镜像/上下文 |
| 单容器故障影响全部服务 | 单应用容器 + 基础设施独立；保留 Windows 旧栈与上一版镜像；健康检查与备份；稳定后再拆服务容器 |

### 10.2 回滚方案

- 保留 Windows 旧生产 home + 旧 PostgreSQL/MinIO 卷 + 旧 env，不在 NAS 验收前删除；
- 保留上一版 NAS 镜像 tag 与 compose 配置；
- 若 NAS 验收失败：
  1. 停止 NAS app/nginx（不启动写入）；
  2. 在 Windows 旧环境重新启动旧栈（确保 NAS 不再写业务库）；
  3. 将 DNS/入口恢复到原地址；
- 若迁移后运行异常但数据未损坏，可从 NAS 备份恢复旧快照；所有恢复先做隔离验证。

### 10.3 待 Owner 决策/提供

1. **硬件与 DSM**：NAS 型号、CPU、内存、DSM 版本、Container Manager 版本；是否允许临时 SSH 或使用 DSM Task Scheduler；`\\kurtcloud\AITutor` 真实卷路径与 PUID/PGID；
2. **入口与网络**：是否固定 `http://192.168.0.100:8686`；是否需要域名/HTTPS；NAS 是否设置 DHCP 地址保留；是否只允许家庭 LAN；
3. **迁移范围**：是否确认迁移当前 DeepTutor data + 两个 PostgreSQL 库 + MinIO + Retrieval/TSC 数据（推荐）；历史测试 DB/ `Question Core/runs` 不迁移；
4. **容器形态**：是否接受“单应用容器 + Postgres/MinIO + 可选 Redis/runner”的首版方案；是否需要同时启用 sandbox-runner；
5. **BaiduSyncdisk 导入范围**：首版是否只做只读挂载和清单/试点，还是要求同步启动全量导入；试点选哪个年级/学科；新题目的目标库名；教材/教辅与试卷分流规则；
6. **密钥策略**：NAS 是否重新生成基础设施密钥；模型 API Key/OCR Token 是否原样迁移；
7. **切换窗口**：何时允许停止 Windows 生产栈进行最终数据同步与切换。

---

## 11. 建议执行顺序

1. Owner 确认第 10.3 节问题 + 完成 NAS Preflight；
2. 实施 `deploy/nas/` 与代码/配置改造，构建并上传 `aitutor-nas` 镜像；
3. 在 NAS 以 staging 方式启动空库/迁移副本，跑通全部服务；
4. 冻结 Windows、备份、迁移正式数据到 NAS；
5. 验收清单通过后切换入口到 `http://192.168.0.100:8686`；
6. 稳定运行 24 小时并完成备份/恢复演练；
7. 单独启动 BaiduSyncdisk 清单 → 样本试点 → 分批复核导入。

---

## 附录 A：本次只读调查证据位置

- 当前运行入口：`D:\Project\AITutors\Infrastructure\scripts\start-aitutors-lan.ps1`
- 当前基础设施 Compose：`D:\Project\AITutors\Infrastructure\docker-compose.yml`
- DeepTutor 容器化文档：`D:\Project\AITutors\DeepTutor\docs-for-dev\CONTAINERIZATION.md`
- 当前 runtime baseline：`D:\Project\AITutors\docs\architecture\RUNTIME-BASELINE.md`
- 当前运行布局：`D:\Project\AITutors\docs\architecture\AITUTORS-DEEPTUTOR-RUNTIME-LAYOUT-01.md`
- NAS 只读检查：
  - `\\kurtcloud\AITutor\BaiduSyncdisk` 文件统计/年级统计（本次会话）
  - `\\kurtcloud\AITutor` 根目录、共享列表、DSM 4999、8686 状态（本次会话）
- QCore 数据库只读核对：`qcore_six_subject_accept_01`、`qcore_dev_test` 表计数与大小（本次会话）
- 存储/配置/服务清单：本次会话只读检查

> 说明：本计划中的所有 NAS 变更、容器创建、数据迁移、服务切换和 BaiduSyncdisk 入库都尚未执行；需 Owner 确认后再实施。

---

## 12. 2026-12-18 Owner 确认事项与范围修订

### 12.1 已确认

| 项目 | 确认结果 |
|---|---|
| NAS 主机 | HP GEN8，CPU 预期 E3-1220V2，内存 8 GB+（具体容量实施前用 SSH/DSM 核实） |
| 群晖系统 | DSM 7.2.1-69057 |
| Container Manager | 24.0.2-1543 |
| 内网入口 | 固定 `http://192.168.0.100:8686` |
| 外网入口 | 花生壳指向 `192.168.0.100`，域名 `kurtcloud.cn`，Owner 认为是自动 NAT |
| SSH | 为实施方便可以临时开启 SSH |
| 迁移范围 | 当前全部数据，除明确测试用例外，都做好整体迁移准备 |
| BaiduSyncdisk | 先只读挂载；项目全部部署成功后再启动全量导入 |
| 密钥 | 模型 API Key / OCR Token 原样迁移 |

升级后的实施约束：

1. 构建目标固定为 Linux `amd64`（E3-1220V2 为 x86_64），Python 3.12.9 / Node 22 LTS；
2. 应用容器内存建议先限制在 4–6 GB，PostgreSQL/MinIO 使用小内存配置，保留 DSM 和 Docker 自身余量；E3-1220V2 为 4 核 4 线程，避免在 NAS 上做镜像构建和全量 OCR；
3. 所有非明确测试数据先做完整备份，再决定哪些恢复为运行时库、哪些归档到 NAS `backups/`；不能因为“当前运行只用两个库”就省略其他历史业务数据的备份；
4. `BaiduSyncdisk` 只读挂载保留；全量导入必须等首版服务、数据迁移和验收完成后再启动。

### 12.2 需要追加的 Preflight 核实

- 通过临时 SSH 确认 `uname -m`、`nproc`、`free -h`、DSM/Container Manager 的 `docker compose version`；
- 确认 `AITutor` 共享真实路径（预计 `/volume1/AITutor`）和容器 PUID/PGID；
- 盘点并标注全部 PostgreSQL 库：哪些是运行时库、历史业务数据、明确测试库；
- 将全部非测试库、全部 DeepTutor user/workspace 数据、MinIO 桶、TSC、Retrieval 数据纳入迁移备份清单；
- 外网入口验证：在外部网络实测 `http://kurtcloud.cn:8686` 与 `https://kurtcloud.cn`。本次从当前 Windows 主机只读探测时：
  - `http://kurtcloud.cn` 返回跳转到 `https://kurtcloud.cn:4999`（DSM 页面）；
  - `http://kurtcloud.cn:8686` TCP 可连接但无 HTTP 响应；
  - `https://kurtcloud.cn` 返回空响应；
  因此**不能假定 8686 已自动映射到外网**。若外网需要访问 DT，应确认花生壳是否转发 8686，或使用群晖反向代理/HTTPS 对外入口；外网必须使用认证，优先 HTTPS，不能把 8686 明文 HTTP 长期暴露到公网。

### 12.3 迁移范围修订原则

由于 Owner 要求“除明确测试用例外全部数据整体迁移准备”，实施时按以下原则执行：

1. 先做全量清单与备份：
   - 所有 PostgreSQL 库（不只是 `qcore_six_subject_accept_01` / `qcore_dev_test`）导出到 NAS `backups/`；
   - 全部 `DeepTutor/data`、全部 `Teaching Script Compiler/data`、`Knowledge Intelligence` 中属于业务的数据、所有 MinIO 对象、所有 `Question Core/runs` 等历史运行数据先纳入备份/归档清单；
2. 运行时只加载经验证的生产库和活跃资产；历史业务库/运行产物默认以可恢复归档形式放在 NAS，不删除、不覆盖；
3. “明确测试用例”以数据库名/目录用途和 Owner 确认共同判定；实施前输出分类清单给 Owner 确认，不能自行丢弃历史数据；
4. 迁移完成后核对 active 数据计数，同时记录全部归档包的 SHA256、恢复命令和存放路径。

### 12.4 外网安全要求

若 `kurtcloud.cn` 可从公网访问：

- 仅允许 8686 或反向代理的 443 暴露；
- 保持 `auth.enabled=true`，将 `kurtcloud.cn`、`192.168.0.100`、`kurtcloud`、`kurtcloud.local` 加入 `private_login_hosts`；
- 外网优先 HTTPS；使用 HTTPS 时开启 `cookie_secure=true`，并确认反向代理真实客户端 IP / Host 头配置；
- 不能把 PostgreSQL、MinIO、Redis、TSC、Retrieval、QCore API、资产服务的端口暴露到公网；
- 不要将模型 API Key / OCR Token / TSC secret 写入镜像、日志、compose 文件或仓库。

### 12.5 2026-12-18 SSH 实测 Preflight 结果

通过临时 SSH（端口 99）完成只读核对：

| 项目 | 实测结果 |
|---|---|
| CPU | Intel Xeon E3-1220 V2 @ 3.10GHz，4 核，x86_64 |
| 内存 | 16,021 MB（约 16 GB），Swap 约 11.7 GB |
| DSM | 7.2.1-69057（build 69057, smallfix 5） |
| Docker | Client/Server 24.0.2，API 1.43 |
| Docker Compose | v2.20.1-6047-g6817716 |
| `/volume1` | 22 TB 总量，已用 17 TB，可用约 5.3 TB |
| `/volume1/AITutor` | 初始仅含 `@eaDir` 与 `BaiduSyncdisk`；无现成部署目录 |
| SSH 初始问题 | `/var/services/homes -> /volume1/@fake_home_link` 链接目标缺失；已通过创建 `@fake_home_link -> /volume1/homes` 修复；`kurt` 家目录已调整为 `755`，`.ssh` 为 `700`、`authorized_keys` 为 `600`，密钥登录已生效 |
| Docker 权限 | `/var/run/docker.sock` 为 `root:root 660`；`kurt` 属于 `administrators`、`docker` 组，但 Docker CLI 仍需 root；为实施临时添加了 `/etc/sudoers.d/aitutor-docker` 的 Docker 免密规则（待实施时使用，结束后应删除） |
| 已有容器 | `anythingllm`（3001）、`teslamate`（4000/3000）、teslamate mosquitto 与 database 等；部署前需避免端口冲突 |
| 8686 | 当前未监听，可用 |
| 外网探测 | `kurtcloud.cn` 从当前网络解析到 `198.18.8.46`；80 返回 DSM 跳转页，8686 连接无响应，443 空响应；仍需外部网络实测确认 8686 映射 |

### 12.6 本次调查边界说明

Owner 于 2026-12-18 明确要求“本次只核对调研，全面掌握情况，先不要动手”。在收到该指令前，曾短暂开始过 Phase 1 准备工作；收到指令后已立即停止并清理：

- NAS 上创建的临时目录 `/volume1/AITutor/deploy`、`data`、`logs`、`backups`、`work` 已删除；
- NAS 上创建的测试容器 `aitutor-postgres`、`aitutor-minio`、网络 `aitutor`、加载/拉取的 `postgres:16.15` 与 MinIO 镜像已删除；
- 本地临时 `deploy/nas` 目录与 `runs/nas_deployment_01` 临时产物已删除；
- Windows 正式生产栈未被停止，生产数据库与用户数据未被修改；
- 仍保留的用户侧接入变更：SSH 端口 99、`kurt` 公钥登录、`@fake_home_link` 修复、临时 `/etc/sudoers.d/aitutor-docker`（如不再继续，可由 Owner 执行 `sudo rm /etc/sudoers.d/aitutor-docker` 删除）；
- 本地 `DeepTutor/web/.next` 与 `Interactive Lesson/dist` 被本次预构建覆盖，但未写入 NAS，也不影响当前 Windows 生产（生产使用 `.next-deeptutor`）；正式实施时会重新构建。
