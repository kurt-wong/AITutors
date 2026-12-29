# AITutors NAS 完整部署与数据迁移计划

- 日期：2026-12-18
- 状态：**调研完成 / 待 Owner 批准后实施**
- 目标主机：`kurtcloud`（`192.168.0.100`），HP GEN8
- 目标入口：内网 `http://192.168.0.100:8686`；域名 `kurtcloud.cn`（花生壳）
- 本文范围：部署架构、代码/配置改造、全部数据盘点与迁移、切换/回滚、验收及 BaiduSyncdisk 后续导入边界
- 当前动作：**停止实施，仅完成调研与计划；未修改 NAS，未停止 Windows 生产栈**

---

## 1. 目标与边界

### 1.1 目标

1. 将当前 Windows 主机上的 AITutors 整套运行栈迁移到 NAS 的 Docker Compose 环境；
2. 默认且只对外发布 **8686**，内网固定 `http://192.168.0.100:8686`；
3. 保留现有账号、会话、题目库、LML 教学材料、TSC 讲题数据、检索索引、QCore 活跃资产和模型/OCR 配置；
4. 在验收通过后切换生产入口，旧 Windows 栈作为回滚基线保留；
5. `BaiduSyncdisk` 先只读挂载；首版部署与验收成功后再开展全量试卷导入。

### 1.2 不做什么

- 不在本轮调查/计划阶段创建 NAS 容器、修改 NAS 文件或执行迁移；
- 不删除、不覆盖 Windows 旧生产数据；
- 不直接改写 `BaiduSyncdisk` 中任何 PDF/DOC/DOCX；
- 不在没有备份和验收的情况下让两套栈同时写入生产数据；
- 不把模型 API Key、OCR Token、数据库密码等写入代码、镜像或报告。

---

## 2. 已确认的环境与现状

### 2.1 NAS 实测信息

| 项目 | 实测结果 |
|---|---|
| 主机 | HP GEN8 |
| CPU | Intel Xeon E3-1220 V2 @ 3.10GHz，4 核，x86_64 |
| 内存 | 16,021 MB（约 16 GB），Swap 约 11.7 GB |
| 系统 | DSM 7.2.1-69057（smallfix 5） |
| Docker | 24.0.2，API 1.43 |
| Docker Compose | v2.20.1-6047-g6817716 |
| 存储 | `/volume1` 22 TB，已用约 17 TB，剩约 5.3 TB |
| 共享目录 | `\\kurtcloud\AITutor`；初始仅含 `@eaDir` 和 `BaiduSyncdisk` |
| 已知已有容器 | `anythingllm`（3001）、`teslamate`（4000/3000）等；不与本部署共用网络 |
| 8686 | 当前空闲 |
| SSH | 临时开放端口 99，`kurt` 公钥登录可用；`kurt` 属于 `administrators`、`docker` 组 |
| Docker socket | `/var/run/docker.sock` 为 `root:root 660`；Docker 命令需 root 权限 |
| Docker 镜像拉取 | `postgres:16.15` 可从 NAS 拉取；`quay.io/minio/...` 在 NAS 拉取返回 unauthorized，需从 PC 传输镜像 |
| 外网 | `kurtcloud.cn` 当前探测 80 到 DSM，8686 无响应，443 空响应；外网 8686 映射/HTTPS 需另验 |

### 2.2 当前 Windows 生产栈

当前生产入口是 `Infrastructure/scripts/start-aitutors-lan.ps1`：

| 服务 | 端口 | 备注 |
|---|---:|---|
| DeepTutor backend | 18010 | FastAPI |
| DeepTutor frontend | 3782 | Next.js |
| QCore Student API | 8811 | 读取 `qcore_six_subject_accept_01` |
| Retrieval | 8810 | `.index/rag.sqlite3` |
| TSC | 8820 | 教学脚本/拍照/lesson |
| QCore asset server | 8812 | 白名单图片 |
| Interactive Lesson | 8821 | Vite 开发服务方式 |
| PostgreSQL | 宿主 55432 → 5432 | 应用角色 `qcore_app` |
| MinIO | `.env.paper` 指向 59000，当前宿主端口未发布 | 8.2 GB 数据，bucket：`aitutors-learning-materials`、`aitutors-papers` |
| Redis | 56379 | 当前 DeepTutor `turn_coordination=memory`，非首版必需 |
| nginx | 8668 | 当前 LAN 入口 |

当前生产栈在 2026-12-18 调查时仍保持运行；本轮没有停止它。

### 2.3 关键代码/配置事实

- DeepTutor 上游有 `Dockerfile`、`compose.yaml` 等，但**不能直接使用上游 GHCR 镜像**：本项目有 QCore、TSC、Retrieval、Interactive Lesson、LML、自定义资产生成/路由等定制。
- 当前本地运行 Python 3.12.9、Node v24.21.0；DeepTutor 上游镜像默认 Python 3.11、Node 22。NAS 镜像建议固定 **Python 3.12.9 + Node 22 LTS**，与 QCore/TSC 已固定依赖匹配。
- 当前前端公共地址有多处 `127.0.0.1` 默认值：
  - `web/lib/qcore-adapter/client.ts` 的 `QCORE_ASSET_BASE` 默认 `http://127.0.0.1:8812`；
  - `web/lib/qcore-teach/client.ts` / `server-config.ts` 的 TSC / Lesson 默认地址；
  - `Lessons` iframe 的 `api` 参数由 `publicCompilerBase()` 生成。
- 内部服务默认地址：
  - `chat_orchestrator.py` 的 QCore 默认 `http://127.0.0.1:8801`，实际 API 为 `8811`；
  - `unified_retrieval.py` 固定 `http://127.0.0.1:8810/retrieve`；
  - `Retrieval/server.py` 绑定 `127.0.0.1:8810`。
- `auth.json` 当前 `private_login_hosts` 只有 `127.0.0.1`、`localhost`、`192.168.0.88`，迁移到 NAS 必须加入 `192.168.0.100`、`kurtcloud`、`kurtcloud.local`、`kurtcloud.cn`（按最终域名）。
- `TSC/.env.local` 包含 `QCORE_DATABASE_URL`、`TSC_LLM_API_KEY`、`OCR_API_TOKEN`、`TSC_SERVICE_TOKEN`、`TSC_SIGNING_SECRET` 等；`DeepTutor/.env.paper` 包含 MinIO 凭据；`DeepTutor/data/user/settings/model_catalog.json` 包含模型 API Key。**以上内容只迁移配置值，不进入镜像、Git、报告或日志。**
- `TSC_OCR_PROXY` 默认 `http://127.0.0.1:58182`，NAS 上不存在该代理；拍照 OCR 功能需在实施前确认代理/API 可达性，或明确该功能不可用。

---

## 3. 目标部署架构

### 3.1 推荐第一版：单应用容器 + 基础设施 + 内嵌 nginx

```text
LAN / 外网（经花生壳）
        │  http(s)://192.168.0.100:8686  /  kurtcloud.cn
        ▼
┌────────────────────────────────────────────────────────────┐
│ aitutor-app 容器（只发布 8686，运行用户 1026:100）           │
│                                                            │
│  nginx :8686                                               │
│   ├─ /                → Next.js :3782                      │
│   ├─ /qcore-assets/   → QCore asset server :8812           │
│   ├─ /tsc/            → TSC FastAPI :8820                   │
│   └─ /lesson/         → Interactive Lesson 静态构建产物      │
│                                                            │
│  Next.js :3782 → /api/*,/ws/* → DeepTutor FastAPI :18010   │
│  DeepTutor FastAPI :18010                                  │
│   ├─ QCore Student API :8811                               │
│   ├─ Retrieval :8810                                       │
│   └─ TSC :8820                                             │
│  QCore Student API :8811 → PostgreSQL qcore_six_subject... │
│  Retrieval :8810 → rag.sqlite3（只读挂载）                   │
│  TSC :8820 → PostgreSQL + /app/data/tsc                    │
│  asset :8812 → 活跃 OCR 资产（只读挂载）                     │
│  supervisord 管理全部进程                                   │
└────────────────────────────────────────────────────────────┘
        │ 内部网络，不发布宿主端口
        ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ postgres     │  │ minio        │  │ redis(可选)  │
│ :5432        │  │ :9000        │  │ :6379        │
└──────────────┘  └──────────────┘  └──────────────┘
```

### 3.2 为什么第一版保持单应用容器

- 当前 QCore、Retrieval、TSC、DeepTutor 共用同一套 Python 环境和大量本机 `127.0.0.1` 假设；
- 单应用容器可保持内部端口不变，只通过内嵌 nginx 对外暴露 8686，迁移风险最低；
- PostgreSQL/MinIO 独立容器，便于数据备份、资源限制和服务重启；
- 首版稳定后，再按需拆分 Python 服务或增加独立 worker。

### 3.3 端口与路由

| 项目 | 配置 |
|---|---|
| 宿主发布端口 | **8686:8686**，仅此一个应用端口 |
| 容器内 nginx | `0.0.0.0:8686` |
| 容器内 Next.js | `127.0.0.1:3782` |
| 容器内 DeepTutor backend | `127.0.0.1:18010` |
| QCore Student API | `127.0.0.1:8811` |
| Retrieval | `127.0.0.1:8810` |
| TSC | `127.0.0.1:8820` |
| QCore asset | `127.0.0.1:8812` |
| PostgreSQL / MinIO | Docker 内部 `5432` / `9000`，不发布宿主端口 |
| 内部禁用发布 | 18010/3782/8810/8811/8812/8820/8821/5432/6379/9000/9001 |

Nginx 路由：

- `/` → `127.0.0.1:3782`；Next 负责 `/api/*`、`/ws/*` → `127.0.0.1:18010`；
- `/qcore-assets/` → `127.0.0.1:8812/`；
- `/tsc/` → `127.0.0.1:8820/`；
- `/lesson/` → `/app/lesson-dist/` 静态文件；
- WebSocket/SSE：关闭代理缓冲、长读超时（3600s）、`Upgrade`/`Connection` 转发；
- `client_max_body_size` 至少 100 MB。

### 3.4 公共 URL 环境

```text
NEXT_PUBLIC_QCORE_ASSET_BASE=/qcore-assets       # 前端构建时
NEXT_PUBLIC_TSC_BASE=/tsc                        # 前端构建/运行时
LESSON_BASE_URL=http://192.168.0.100:8686/lesson # Next 运行时
TSC_ASSET_BASE=http://192.168.0.100:8686/qcore-assets
```

如果外网使用 `kurtcloud.cn` 且 HTTPS，需同步修改公共地址；第一版先用固定内网 IP，部署后再验证外部入口。

---

## 4. 部署文件与代码改造清单

### 4.1 新增 NAS 部署资产

建议提交到仓库 `deploy/nas/`：

```text
deploy/nas/
├── Dockerfile.app                 # Python 3.12 + Node 运行环境 + nginx/supervisord
├── supervisord.conf               # backend/frontend/qcore/retrieval/tsc/asset/nginx
├── entrypoint.sh                  # 导出 DeepTutor JSON 配置，设置固定内部 URL
├── nginx/nginx.conf               # 8686 统一入口及 /qcore-assets、/tsc、/lesson 路由
├── docker-compose.yml             # postgres/minio/aitutor（可选 redis/runner）
├── postgres-init/01-init-aitutor.sh
├── env.example                    # 仅变量样例，不含真实密钥
└── scripts/
    ├── prepare_build_context.py   # 生成不含密钥/测试数据的构建上下文
    ├── migrate_*.sh / *.py        # 备份、验证、恢复脚本
    └── backup.sh                  # 定时备份
```

镜像构建采用“构建机准备上下文 + Docker 层安装依赖”的方式；**不在 NAS 上构建大镜像**，由 PC 构建 `linux/amd64` 后传输并用 `docker load`。

### 4.2 需要改造/确认的代码

| 优先级 | 文件/范围 | 内容 |
|---|---|---|
| P0 | `DeepTutor/web/lib/qcore-adapter/client.ts` | 构建/运行时 asset base 改为 `/qcore-assets`，禁止浏览器访问 `127.0.0.1:8812` |
| P0 | `DeepTutor/web/lib/qcore-teach/server-config.ts` / `client.ts` | TSC/Lesson 公共前缀改为 `/tsc` 和 NAS 公共地址 |
| P0 | `DeepTutor/web/app/api/qcore-teach/bundle/route.ts` | 确认 `lesson_url` 的 `api` 参数为 `/tsc`，lesson URL 指向 NAS `/lesson/` |
| P0 | `DeepTutor/deeptutor/services/chat_orchestrator.py` | 默认 QCore URL 统一为 `8811` 或强制环境变量，校验启动前配置 |
| P0 | `DeepTutor/deeptutor/services/unified_retrieval.py` | 检索 URL 支持 `AITUTORS_RETRIEVAL_URL` |
| P0 | NAS `auth.json` | `private_login_hosts` 加入内网/外网主机；`cookie_secure` 根据 HTTP/HTTPS 设置 |
| P0 | 镜像构建上下文 | 排除 `.env*`、`data/`、`.venv`、`node_modules`、`runs/`、测试数据及缓存 |
| P1 | `Preprocessing/exam_import/*` | 入库前参数化路径、支持全部年级/年份、DOC/DOCX、移除 PowerShell OCR Token 依赖 |
| P1 | `Knowledge Intelligence/Retrieval/material_ingest.py` | 替换 `win_ocr_pages.ps1` 为 Linux/远程 OCR；保留来源/哈希/质量边界 |
| P1 | `Question Core/strict_adapter/*` | 仅对运行时确实需要的硬编码路径做参数化（`knowledge_map.py`、`rebuild_ui_maps.py` 等区分 CLI/构建用途） |

### 4.3 配置与环境变量（NAS 容器）

容器内至少需要：

```text
TZ=Asia/Shanghai
DEEPTUTOR_HOME=/app/DeepTutor
DEEPTUTOR_API_BASE_URL=http://127.0.0.1:18010
QCORE_STUDENT_API_BASE=http://127.0.0.1:8811
QCORE_STUDENT_API_URL=http://127.0.0.1:8811
TSC_BASE_URL=http://127.0.0.1:8820
AITUTORS_RETRIEVAL_URL=http://127.0.0.1:8810/retrieve
QCORE_ASSET_BASE=http://192.168.0.100:8686/qcore-assets
LESSON_BASE_URL=http://192.168.0.100:8686/lesson
TSC_ASSET_BASE=http://192.168.0.100:8686/qcore-assets
MINIO_ENDPOINT=http://minio:9000
QCORE_DATABASE_URL=postgresql+psycopg2://qcore_app:<DB_PASSWORD>@postgres:5432/qcore_six_subject_accept_01
LEARNING_MATERIAL_DB_URL=postgresql://qcore_app:<DB_PASSWORD>@postgres:5432/qcore_dev_test
TSC_LLM_BASE_URL=https://api.deepseek.com
TSC_LLM_MODEL=deepseek-flash
```

- 模型 API Key 从 `DeepTutor/data/user/settings/model_catalog.json` 原样迁移；
- `OCR_API_TOKEN` 从现有 `Teaching Script Compiler/.env.local` 原样迁移；
- PostgreSQL/MinIO/TSC service/signing secret 建议重新生成强随机值并注入 NAS env（不写入镜像或仓库）；
- `TSC_DATA_DIR=/app/data/tsc`、`TSC_QCORE_ROOT=/app/Question Core`、`TSC_ASSET_ALLOWLIST=/app/runs/qcore_six_subject_accept_01/execution/asset_allowlist_175.json`。

---

## 5. 数据盘点与迁移范围

### 5.1 运行必需数据（Hot / 必须在切换前迁移）

| 数据 | 当前规模/内容 | NAS 运行位置 | 迁移方式 |
|---|---|---|---|
| PostgreSQL `qcore_six_subject_accept_01` | 3,776 MB；228,506 题、246,164 版本、614,311 证据、`aitutors_library.paper` 2 行等 | NAS `postgres` 容器 | 停写后 `pg_dump -Fc` 恢复 |
| PostgreSQL `qcore_dev_test` | 55 MB；159 材料、12,973 单元、19,225 chunks；DeepTutor LML 使用 | NAS `postgres` 容器 | 同上；注意该库不是测试库 |
| MinIO 对象数据 | 8.2 GB；buckets `aitutors-learning-materials`、`aitutors-papers` | NAS `minio` 容器 `/data` | 停写后复制整个 volume，核对 bucket/对象 |
| `DeepTutor/data` | 0.77 GiB / 12,457 文件；chat_history 59 MB、workspaces 544 MB、users 135 MB、system/settings | `/volume1/AITutor/data/deep-tutor` → `/app/DeepTutor/data` | 停写后整树复制，SQLite 完整性检查 |
| Retrieval `.index` 活跃库 | `rag.sqlite3` 约 742 MB + `manifest.json` | `/volume1/AITutor/data/retrieval-index` → 容器只读 | 停 Retrieval 后复制；排除 `.bak` |
| `Teaching Script Compiler/data` | 0.10 GB；qcore/scripts/photo 等 | `/volume1/AITutor/data/tsc` → `/app/data/tsc` | 整树复制 |
| QCore 活跃资产 | `runs/qcore_six_subject_accept_01/execution/asset_allowlist_175.json` + `production/ocr`（3,614 文件 / 0.08 GiB） | `/volume1/AITutor/data/qcore-assets` → `/app/runs/qcore_six_subject_accept_01/...` | 复制 allowlist 与资产根，HTTP 抽样验证 |
| 配置/密钥 | `DeepTutor/data/user/settings/*`、`TSC/.env.local` 值、`.env.paper` 值、模型 API Key、OCR Token | NAS env + `DeepTutor/data` | 原样/迁移，权限 600，不入镜像/日志 |

### 5.2 历史业务数据（Cold archive，不在首版运行库加载）

用户确认“全部数据，除明确测试用例，都做好整体迁移准备”。建议：

- 在 NAS `/volume1/AITutor/backups/windows-cold-archive-<date>/` 建立冷归档；
- 先归档、后决定是否恢复；不删除 Windows 原始数据；
- 归档对象及当前规模：

| 数据 | 当前规模 | 处置 |
|---|---:|---|
| 全部 PostgreSQL 库（除运行时两个；见 5.4） | 约 12–13 GB（含多个 restore/pilot 库） | `pg_dumpall`/逐库 dump 归档；不默认恢复到 NAS 运行实例 |
| `Question Core/runs` | 24.03 GiB / 654,011 文件，含历史 run、jojo_* 任务产物 | 冷归档 tar/压缩包；不作为运行数据挂载 |
| 根 `runs`（除活跃 `qcore_six_subject_accept_01` 资产） | 约 0.08 GiB，含 jojo 等任务产物 | 冷归档；活跃资产单独热迁移 |
| `Knowledge Intelligence/runs` | 2.58 GiB | 冷归档 |
| `Knowledge Intelligence/tests` | 15.43 GiB | 明确测试数据，默认不迁移；如 Owner 要求可归档但不加载 |
| `Preprocessing/Ocr-markdown` | 0.88 GiB | 冷归档（处理后的重要数据） |
| `Preprocessing/knowledge_foundation` | 5.52 GiB | 冷归档（含知识基础构建产物） |
| `Preprocessing/_archive` | 1.51 GiB | 冷归档 |
| `Preprocessing/data`、reports、logs 等 | 约 <1 GiB | 冷归档 |
| `Preprocessing/original` | **140.45 GiB / 77,463 文件**（原始 PDF/DOCX 集合） | **先与 `BaiduSyncdisk` 做路径/内容清单核对**；NAS 已有 127 GB 源文件；是否再完整复制 140 GB 需 Owner 确认；默认只冷归档已处理产物，原始集合以 BaiduSyncdisk 为唯一在线源，核对后单独决定是否归档 |
| `DeepTutor/data_e2e` | 0.08 GiB | 自动化测试 home，默认不迁移 |
| `.venv`、`node_modules`、缓存、pytest 临时 | 大量 | 不迁移，镜像内重建 |

> 说明：`Question Core/runs` 24 GB 和 `Preprocessing/original` 140 GB 的冷归档需要较长传输时间；它们不影响首版服务上线，建议安排在切换完成后执行，或在维护窗口之外单独安排。`Question Core/runs` 中如果有需在线访问的内容，必须先用清单确认；不要直接整目录挂成运行数据。

### 5.3 明确测试/临时数据（不迁移或只做本地保留）

- `DeepTutor/data_e2e`
- `Knowledge Intelligence/tests`（15.43 GiB）
- 各项目 `tests/`、`.pytest_cache`、pytest 临时目录
- `node_modules`、`.venv`、构建缓存
- 数据库名中明确带 `_test`、`_pgtest`、`_migrate` 的测试库
- `Preprocessing/_archive`/历史测试临时文件（若 Owner 要求整体留存，可纳入冷归档）

`qcore_dev_test` **不是测试库**：它是 DeepTutor LML 运行时库，必须迁移。

### 5.4 当前 PostgreSQL 数据库清单（只读核对）

运行时：

- `qcore_six_subject_accept_01`（3,776 MB）— QCore Student API、QCore 资产、`aitutors_library`
- `qcore_dev_test`（55 MB）— LML 教学材料（`learning_materials` schema）

历史/验证库（不默认恢复到 NAS 运行实例，全部进入冷归档）：

- `qcore_exact_restore_check_20261211` 3,723 MB
- `qcore_upgrade_restore_check_20261210` 3,722 MB
- `qcore_relation_restore_check_20261211` 3,716 MB
- `qcore_g10_pilot_01` 690 MB
- `qcore_semantic_expansion_01` 32 MB
- `qcore_d9_drill_01` 16 MB
- `qcore_qiqi_rereocr_01` 15 MB
- `qcore_qiqi_repair_01` 15 MB
- `qcore_english_repair_01` 14 MB
- `qcore_g4_final_01` 13 MB
- `qcore_prebulk_accept_01` 11 MB
- `mytutor_annotation` 10 MB
- `qcore_student_integration_01` 9.5 MB
- `aitutor_rewrite` 9.1 MB
- `qcore_answer_fidelity_03_pgtest_migrate` 9.3 MB
- `qcore_answer_fidelity_03_pgtest` 8.8 MB
- `postgres` 7.5 MB
- `qcore_ge01_test` 7.4 MB

实施前会再次查询完整列表和实际写入状态，以最终清单为准；任何数据库在删除/不迁移前必须先归档。

---

## 6. 数据迁移详细步骤

### 6.1 迁移总原则

1. **先备份，后变更**：停止 Windows 写入后做最终备份/快照；旧数据保持原样；
2. **先热数据，后冷归档**：首版上线只依赖第 5.1 节热数据；第 5.2 节冷归档不阻塞切换；
3. **写前停旧栈**：最终迁移期间停止 Windows 生产栈所有写入服务，避免 SQLite WAL、PostgreSQL、MinIO 不一致；
4. **单向复制**：Windows → NAS；验收前不反写；
5. **数量、校验和、业务接口三重验证**；
6. **不在生产写入期间复制 SQLite 或 MinIO 变更数据**；
7. 任何删除/覆盖操作先输出目标路径并确认，不删除 `BaiduSyncdisk`。

### 6.2 阶段 A：准备与预检（不改生产）

1. 确认并记录 NAS 最终参数：
   - `AITutor` 共享真实路径 `/volume1/AITutor`；
   - PUID/PGID：`1026:100`（`kurt:users`）；
   - 8686 未被占用；
   - 外网 `kurtcloud.cn:8686` 映射/HTTPS（需实际外网验证）；
   - 冷归档是否包含 `Preprocessing/original`（140 GiB）和 `Question Core/runs`（24 GiB），以及可接受时间/空间；
2. 确认迁移窗口（需停止 Windows 生产的预计时长：建议 30–90 分钟，视 MinIO 8.2 GB 和 DB 迁移速度）；
3. 准备 NAS 目录、Compose、env、镜像。此时可先构建/传输镜像，但不启动写入；
4. 准备备份脚本与校验脚本；
5. 确认 SSH key 登录和 Docker 临时权限；实施结束后删除 `/etc/sudoers.d/aitutor-docker`（若不再需要）。

### 6.3 阶段 B：Windows 旧栈停止与最终备份

按顺序：

1. 停止 Windows 用户访问入口（nginx/LAN），提示维护；
2. 停止 DeepTutor frontend/backend、QCore Student API、TSC、Retrieval、asset server、Interactive Lesson；确认 18010/3782/8810/8811/8812/8820/8821 不再有写入；
3. 停止旧 MinIO（避免 8.2 GB volume 在复制过程中变化）；旧 PostgreSQL 保持可读，停止应用连接；
4. 在旧环境执行：
   - 活跃 PostgreSQL 库：`pg_dump -Fc` 输出 `qcore_six_subject_accept_01`、`qcore_dev_test`；
   - 全集群/历史库：逐库 `pg_dump -Fc` 或 `pg_dumpall` 输出到冷归档目录；
   - MinIO：停止后复制 `/data` 整个 volume 到 NAS `backups`/`data/minio`；
   - `DeepTutor/data`、`TSC/data`、`Retrieval/.index`、活跃 QCore 资产：停止写入后复制；
5. 记录每个文件/归档的大小、SHA256、文件数、时间；保留 Windows 原数据。

### 6.4 阶段 C：NAS 基础设施初始化

1. 部署 `postgres:16.15` 和 MinIO 固定版本；MinIO 镜像从 PC 传输（NAS 对 quay 拉取未授权）；
2. Compose 项目名 `aitutor`，网络 `aitutor`；PostgreSQL 创建角色 `qcore_app`（新强密码）和两个 runtime DB；
3. 数据库初始化脚本只在空数据目录第一次启动执行；
4. MinIO 使用新 root 凭据，创建/恢复 `aitutors-learning-materials`、`aitutors-papers` 两个 bucket；
5. 将 env 写入 `/volume1/AITutor/deploy/env/aitutor.env`（权限 600，目录不对公网/普通用户开放）；
6. 启动 PostgreSQL/MinIO，等待 health；此时不启动 app 或先保持无流量状态。

### 6.5 阶段 D：热数据恢复

1. 将活跃 DB dump 复制到 NAS 容器/主机；在 NAS PostgreSQL 中：
   - 创建/确认 `qcore_app` owner；
   - 以 `pg_restore` 恢复两个库；
   - 检查 owner、sequence、schema、`alembic_version`、索引；
2. 核对：
   - `qcore_six_subject_accept_01`：`qcore_questions=228506`、`qcore_revisions=246164`、`qcore_asset_refs=56276`、`qcore_evidence_records=614311`、`qcore_state_history=750831`、`paper=2`；
   - `qcore_dev_test`：`material=159`、`material_unit=12973`、`material_chunk=19225`、`material_ocr_run=31`、`material_kfc_link=8`；
3. 恢复 MinIO：
   - 复制两个 bucket 的全部对象和 `.minio.sys` 元数据（整体 volume 复制或 `mc mirror`）；
   - 核对对象数量、总大小、抽样对象 SHA256；
4. 复制 DeepTutor data 到 `/volume1/AITutor/data/deep-tutor`；保留文件权限；对关键 SQLite 执行 `PRAGMA integrity_check`；
5. 复制 Retrieval 活跃 `.index/rag.sqlite3` + `manifest.json`；`PRAGMA integrity_check`；
6. 复制 TSC data 到 `/volume1/AITutor/data/tsc`；
7. 复制 QCore 资产：
   - `execution/asset_allowlist_175.json`
   - `production/ocr/`
   - 抽样验证 allowlist 资产 HTTP 200；
8. 修改 NAS 迁移后的配置（仅 NAS 副本）：
   - `auth.json.private_login_hosts` 加入 `192.168.0.100`、`kurtcloud`、`kurtcloud.local`、`kurtcloud.cn`；
   - 检查 `system.json` 的 backend/frontend 端口为 18010/3782、`next_public_api_base` 为空；
   - `TSC` 配置更新 NAS 公共 URL；
   - 保留模型 API Key / OCR Token 原值；
   - 新 DB/MinIO/TSC secrets 与新基础设施一致；
   - 不修改 `BaiduSyncdisk`。

### 6.6 阶段 E：启动 NAS 服务与验证

1. 传输/加载 `aitutor-nas:<tag>` 镜像（PC 构建 `linux/amd64`，不依赖 NAS 构建）；
2. `docker compose --env-file ... up -d`；
3. 检查：
   - 仅 `8686` 被发布到宿主；
   - `docker compose ps` 全部 healthy；app 容器内 18010/3782/8810/8811/8812/8820 正常；
   - `http://127.0.0.1:18010/health/ready` 200；`http://127.0.0.1:8686/api/health` 200；Next 页面可打开；
   - 日志无致命错误；无权限/路径/SQLite 错误；
4. 通过局域网另一台设备访问 `http://192.168.0.100:8686`，执行第 8 节验收；
5. 对外网入口 `kurtcloud.cn` 单独验证（若需要）：确认 8686 映射或安装 HTTPS 反代；外网访问需认证，不能裸露内部端口。

### 6.7 阶段 F：切换完成

1. 验收通过后，将用户链接/书签切换到 `http://192.168.0.100:8686`；
2. 保持 Windows 旧栈停止但数据与磁盘完整保留（回滚基线）；
3. 保留旧栈至少一个观察期（建议 7–14 天）后再决定归档/清理；
4. 清理临时 `aitutor-docker` sudoers 配置；
5. 启动 NAS 数据备份计划；
6. 另行执行冷归档和 BaiduSyncdisk 导入。

---

## 7. BaiduSyncdisk 接入与全量导入计划（部署成功后启动）

### 7.1 前置状态

- `\\kurtcloud\AITutor\BaiduSyncdisk` 当前 76,814 文件、127.09 GB：
  - PDF 45,716、DOCX 30,841、DOC 206、`.downloading` 21、zip 8、dotx 5、pptx 4、pst 等
  - 高一 37.83 GB、高二 35.64 GB、高三 53.62 GB
  - 目录结构含年份、教材、教辅、五三资料、未知年份等；
- 首版应用不读取该目录；仅后续 ingest worker 以只读方式挂载 `/mnt/BaiduSyncdisk:ro`。

### 7.2 分阶段

1. **L0 清单（只读）**
   - 扫描 76k 文件，记录相对路径、大小、mtime、SHA256、扩展名；
   - 跳过 `.downloading`、`desktop.ini`、临时文件；分类 PDF/DOCX/DOC/zip；
   - 统计页数、扫描件比例、重复文件、损坏文件；
   - 输出清单到 `/volume1/AITutor/work/ingest/inventory/`，不写 `BaiduSyncdisk`。
2. **L1 转换与解析**
   - DOCX 文本/结构抽取；DOC 用 LibreOffice headless 转换；PDF 保留原件；
   - 转换产物写入 `/volume1/AITutor/work/ingest/`，记录源文件 SHA256 与页码映射；
   - 不修改原源文件，不绕过内容审计/Admission。
3. **L2 小批试点**
   - 建议先选一个年级/学科/年份（例如 2026 高一某一学科，或 100–300 份）；
   - 试卷类走 Preprocessing → Manifest → Strict Adapter → **新的导入库**（不直接写现有 `qcore_six_subject_accept_01`，除非 Owner 批准）；
   - 教材/教辅/五三/知识清单走 LML → MinIO + `learning_materials` → Retrieval 索引；
   - 核对题目完整性、答案/解析、图片、来源页、引用准确性；记录 OCR 消耗/耗时/存储增长；
4. **L3 分批全量**
   - 通过试点验收后，按年级/年份/学科分批，支持断点续跑、幂等去重、失败重试/限速；
   - 每批核对数量、哈希、抽样来源；先导入试卷、再导入教材/教辅；最后重建/验证 Retrieval；
   - 任何失败保留报告，不静默丢弃，不修改源文件。

### 7.3 入库前必须完成的代码改造

- `Preprocessing/exam_import/pdf_only_pipeline.py`、`batch.py`：移除 `D:\Project\AITutors`、`Preprocessing/original/高一` 硬编码；源路径参数化；支持 2016–2026、多学科、DOC/DOCX；
- 移除 PowerShell 读取 `OCR_API_TOKEN` 依赖，改为容器环境变量；
- `Knowledge Intelligence/Retrieval/material_ingest.py`：将 `win_ocr_pages.ps1` 替换为 Linux/PaddleOCR API 客户端；
- 所有导入必须保留源路径/SHA256/页码定位；不得绕过 Content Audit/Admission Gate；
- 为 BaiduSyncdisk 单独建立 ingest 容器/profile，不把源目录挂进主应用容器。

### 7.4 预估资源

- 127 GB 原文件 + 76k 文件；OCR 页数、费用、时间必须先做试点实测；
- 先优先使用可抽取文本层 DOCX/PDF，减少 OCR 调用；
- 派生 OCR/图片/索引数据需设置配额与监控；NAS 可用约 5.3 TB，需为增长预留；
- 全量导入不应阻塞首版上线；首版只提供只读挂载和导入准备。

---

## 8. 验收检查清单

### 8.1 基础设施

- [ ] NAS 只发布 8686；5432/6379/9000/8810/8811/8812/8820/8821/18010/3782 未发布到 LAN；
- [ ] Compose 全部服务 healthy；`/health/ready` 返回 200；
- [ ] `/api/auth/status` 正常；WebSocket `/ws` 握手成功；SSE `/api/calendar/stream` 正常；
- [ ] 重启容器、`docker compose down/up`、NAS 重启后服务和数据仍在；
- [ ] 日志轮转、磁盘监控、密钥无泄露；
- [ ] 从 NAS 本机和外网分别测试 8686（外网按实际映射/HTTPS 方案）。

### 8.2 功能与数据

- [ ] 通过 `http://192.168.0.100:8686` 登录 Admin/Jojo（或迁移后账号）；
- [ ] 浏览器 Network 无 `127.0.0.1` 的 API/资产/讲题请求；
- [ ] Chat 流式正常，DeepSeek Flash 不生成冗长 COT，首 token 正常；
- [ ] QCore 题目列表/详情/提交/复查正常；题目计数与迁移前一致；
- [ ] `/qcore-assets/` 图片加载 200，allowlist 外资产仍被拒绝；
- [ ] LML 材料 159 份、单元/chunk 与数据库计数一致，Retrieval 证据页码正确；
- [ ] TSC 搜索/lesson access/teaching bundle 正常；`/lesson/` iframe 可加载；
- [ ] MinIO `aitutors-papers`、`aitutors-learning-materials` 对象可读取，Paper Library 正常；
- [ ] 文件上传、附件、workspace 产物持久化；
- [ ] 所有关键 SQLite/索引完整性通过；冷归档 SHA256 记录完整；
- [ ] 完成一次隔离恢复演练。

### 8.3 安全

- [ ] `auth.enabled=true`；`private_login_hosts` 包含 NAS/域名；
- [ ] 仅 LAN/HTTPS 可访问入口；外网不暴露内部服务；
- [ ] 不把 `.env`、`model_catalog.json`、TSC secret 放入镜像或 Git；
- [ ] sandbox/exec 边界有明确决策（是否启用 runner；当前默认 `sandbox_allow_subprocess=true` 需评估）。

---

## 9. 回滚与应急方案

### 9.1 切换前

- Windows 旧环境不删、不改配置、不清理数据库；
- NAS 镜像 tag、迁移前备份、当前 Windows DB dump 保留；
- 若 NAS 准备失败：不停止 Windows，直接修复后重试。

### 9.2 切换后故障

1. 停止 NAS `aitutor` 容器（确保没有写入）；
2. 旧 Windows 栈重新启动（先确认 NAS 不再写业务库）；
3. 用户入口恢复到 Windows 8668；
4. 排查 NAS 日志/数据；必要时从 NAS 备份恢复后重新切换；
5. 禁止 Windows 与 NAS 同时写同一业务库；回滚前确认写入方唯一。

### 9.3 数据回滚点

- 迁移前全量备份（DB、MinIO、DeepTutor data、检索/TSC、资产、历史归档）；
- 每个备份记录路径、日期、SHA256、文件数、恢复命令；
- 备份保留策略：至少保留切换前版本 + 最近 7 天每日 + 最近 4 周每周。

---

## 10. 时间、交付与决策点

### 10.1 建议阶段与时间估算

| 阶段 | 内容 | 预计 |
|---|---|---:|
| P0 | 确认外网映射、冷归档范围、迁移窗口 | 0.5 天 |
| P1 | 编写 NAS 部署文件、代码/URL 改造、构建并传输镜像 | 1 天 |
| P2 | NAS 目录/基础设施/staging 还原热数据 | 0.5 天 |
| P3 | 停止 Windows + 最终增量/迁移 + 切换 + 验收 | 0.5–1 天 |
| P4 | 冷归档历史数据（Question Core/runs、Preprocessing 处理产物等） | 0.5 天以上，视范围 |
| P5 | BaiduSyncdisk 清单→试点→全量（另行排期） | 试点 1–2 天，全量按实测 |

### 10.2 需要 Owner 确认的事项

1. **外网入口**：`kurtcloud.cn:8686` 当前从本环境无法确认；是否已由花生壳映射到 NAS 8686，是否需要 HTTPS/反向代理；
2. **冷归档范围**：
   - `Question Core/runs` 24.03 GiB（654k 文件）是否全量冷归档；
   - `Preprocessing/original` 140.45 GiB 与 `BaiduSyncdisk` 的关系：是否先做去重核对，默认不重复复制；若必须完整归档需额外传输时间；
   - `Knowledge Intelligence/tests` 15.43 GiB 是否按“明确测试数据”不迁移；
3. **迁移窗口**：何时允许停止 Windows 生产栈进行最终同步与切换（预计停机 30–90 分钟，视 MinIO/DB 速度）；
4. **镜像/运行安全**：是否启用独立 `sandbox-runner`；当前首版是否接受主容器内受限子进程；
5. **密钥策略**：模型 API Key / OCR Token 原样迁移已确认；PostgreSQL/MinIO/TSC service/signing secret 是否可重新生成（推荐）；
6. **旧栈处置**：切换后 Windows 旧栈保留多久、何时归档/下线；
7. **TSC 拍照 OCR**：NAS 无 `127.0.0.1:58182` 代理，需确认 OCR API 可达性/代理方案。

---

## 11. 与已清理状态的衔接

2026-12-18 在 Owner 发出“只核对调研，先不要动手”后，已回滚前次临时动作：

- NAS `/volume1/AITutor` 已恢复为原始 `@eaDir` + `BaiduSyncdisk`；
- 测试容器、网络和临时镜像已删除；
- Windows 生产栈仍运行，数据库和用户数据未修改；
- 保留的接入变更：临时 SSH 端口 99、`kurt` 公钥、`@fake_home_link` 修复、`/etc/sudoers.d/aitutor-docker`；
- 本计划批准后，实施从 P0/P1 重新开始，不会引用已删除的临时文件或临时环境。

> 本计划为**待批准实施版**；在 Owner 明确批准前，不创建/修改 NAS 容器、文件或服务，不停止 Windows 生产栈。
