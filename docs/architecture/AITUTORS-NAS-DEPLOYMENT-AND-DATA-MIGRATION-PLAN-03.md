# AITutors NAS 部署、数据结构与升级维护计划（修订版 v3）

- 日期：2026-12-18
- 状态：**规划评审修订版，待 Owner 批准后实施**
- 本版变更：
  1. **放弃单应用容器，改为多容器统一 Compose Stack**；
  2. 吸收 MIMO 独立审核意见（仓库清洁规则、回滚数据策略、schema 限定 SQL、磁盘预算、外网安全、镜像校验、Redis、时区）；
  3. 明确 `BaiduSyncdisk` 为实时权威源、独有文件补入同步目录、`Question Core/runs` 仅做审计归档、不重跑历史切片；
  4. 保留固定外网 80 / 动态外网端口两种入口的适应性（同源相对 URL）。

> 本文只做规划；没有在 NAS 上执行部署、迁移或写入，也没有修改 Windows 生产栈。

---

## 1. 已确认现状

### 1.1 NAS

| 项目 | 实测 |
|---|---|
| 主机 | HP GEN8 |
| CPU | Intel Xeon E3-1220 V2 @ 3.10GHz，4 核，x86_64 |
| 内存 | 16,021 MB（约 16 GB），Swap 约 11.7 GB |
| 系统 | DSM 7.2.1-69057（smallfix 5） |
| Docker | 24.0.2；Compose v2.20.1-6047-g6817716 |
| 存储 | `/volume1` 22 TB，已用 17 TB，剩余约 5.3 TB |
| `/volume1/AITutor` | 初始仅含 `@eaDir`、`BaiduSyncdisk`；无部署目录 |
| 已有容器 | `anythingllm`（3001）、`teslamate`（4000/3000）等，不与 AITutor 网络混用 |
| 8686 | 当前未监听 |
| SSH | 端口 99，`kurt` 公钥登录可用；SSH 家目录链接已修复 |
| Docker 权限 | socket `root:root 660`，Docker 需要 root 权限；临时 sudoers 规则待实施结束后清理 |
| 镜像拉取 | `postgres:16.15` 可从 NAS 拉取；MinIO 镜像需从 PC 传输 |
| 备注 | KI 侧 MinIO 脚本默认指向 `127.0.0.1:59000`，而现网 MinIO 宿主端口未发布；迁移前需改为读取 `MINIO_ENDPOINT`（见 §6、§7.5） |

### 1.2 当前 Windows 生产栈

入口 `Infrastructure/scripts/start-aitutors-lan.ps1`（8668）：

- DeepTutor backend 18010 / frontend 3782
- QCore Student API 8811 / Retrieval 8810 / TSC 8820 / asset 8812
- Interactive Lesson 当前是 `Interactive Lesson/dist` 静态构建产物，现网无常驻 8821 监听；NAS 由 gateway 的 `/lesson/` 提供
- PostgreSQL（宿主 55432）、MinIO（宿主未发布 59000）、Redis（56379，当前未被 DeepTutor 使用）
- 当前生产数据：`DeepTutor/data` 0.77 GiB、QCore 两个运行库、MinIO 8.2 GB、检索索引、TSC data、活跃资产等

### 1.3 外部入口

- 内网：`http://192.168.0.100:8686`（规划入口）
- 花生壳当前：
  - 固定外网 `http://kurtcloud.cn:80` → NAS `192.168.0.100:4998`（DSM HTTP）
  - 动态外网 `http://kurtcloud.cn:11051` → NAS `8686`（实测可用）
- **本阶段确定采用花生壳当前动态外网端口转发到 NAS 8686 的方案**：目前为 `http://kurtcloud.cn:11051` → NAS `192.168.0.100:8686`。固定 80→4998 仍保留给 DSM，不改造、不作为本阶段目标。
- 外网端口由花生壳侧管理：以后花生壳分配新的外网端口时，Owner 只需在花生壳把新外网端口映射到 NAS **8686**；AITutor 内网端口固定 8686，公共资源使用同源相对路径，因此不需要改镜像、不需要重建应用，也不需要修改应用内部端口配置。外部书签/链接随之更新即可。
- 仅当以后需要固定 HTTPS/固定域名入口时，再考虑付费固定端口或群晖/独立反向代理；本阶段不做 nginx 占 80/4998 的额外反代。
- 外网协议当前为 HTTP，安全性不足；长期应使用 HTTPS 或受控通道；`auth.enabled=true`；`private_login_hosts` 需加入 `192.168.0.100`、`kurtcloud`、`kurtcloud.local`、`kurtcloud.cn`。
- 因为外网端口会由花生壳侧变更，浏览器公共路径必须**同源相对**，不能把 11051/80 写死到镜像或应用配置。

---

## 2. 架构决策：多容器统一 Stack

### 2.1 结论

采用多容器统一 Compose 管理，不再使用单个 `aitutor-app` 大容器：

```text
                        LAN / 外网入口 8686
                               │
                        ┌──────▼──────┐
                        │ gateway     │  nginx:1.27-alpine（只发布 8686）
                        │ :8686       │
                        └──────┬──────┘
                /            /qcore-assets/   /tsc/   /lesson/
               │                 │              │          │
               ▼                 ▼              ▼          ▼
        ┌──────────────┐  ┌──────────────────────────┐  ┌───────────┐
        │ deeptutor    │  │ core                     │  │ lesson    │
        │ :18010/:3782 │  │ QCore API :8811          │  │ static    │
        │ FastAPI+Next │  │ Retrieval :8810          │  │ (gateway  │
        └──────┬───────┘  │ TSC :8820                │  │  静态目录)│
               │          │ asset :8812              │  └───────────┘
               │          └───────┬──────────────────┘
               │                  │
               ▼                  ▼
        ┌────────────┐     ┌────────────┐     ┌────────────┐
        │ postgres   │     │ minio      │     │ redis      │
        │ :5432      │     │ :9000      │     │ :6379      │
        └────────────┘     └────────────┘     └────────────┘
               │
               └─ sandbox-runner :8900（独立隔离执行容器）
```

### 2.2 服务职责

| Compose 服务 | 镜像/构建 | 职责 | 是否发布端口 |
|---|---|---|---|
| `gateway` | `nginx:1.27-alpine` + 配置卷 | 唯一 8686 入口；反代 `/`、`/qcore-assets/`、`/tsc/`、`/lesson/` | 宿主 **8686** |
| `deeptutor` | `aitutor-deeptutor:<tag>` | DeepTutor FastAPI 18010 + Next.js 3782 | 仅内部 |
| `core` | `aitutor-core:<tag>` | QCore Student API 8811、Retrieval 8810、TSC 8820、asset 8812 | 仅内部 |
| `sandbox-runner` | 独立镜像 `aitutor-runner:<tag>`（来自 `Dockerfile.runner`） | 执行模型生成代码/Office 工具；内部 8900；最小权限镜像 | 仅内部 |
| `postgres` | `postgres:16.15` | 两个运行库 | 仅内部 |
| `minio` | 固定 `RELEASE.2025-09-07T16-13-09Z` | 材料/试卷对象 | 仅内部 |
| `redis` | `redis:8.10.1-alpine` | 保留 Redis 组件；当前 DeepTutor `turn_coordination=memory`，不强制使用 | 仅内部 |
| `ingest`（profile） | 后续 ingest 镜像 | 只读 `BaiduSyncdisk`、增量入库 | 不发布，不随默认栈启动 |

> 说明：`core` 容器内仍用 supervisord 管理 4 个 Python 服务，但与 DeepTutor 解耦。DT 重启不影响 QCore/TSC/资产，core 重启不拖垮整个 Web 入口；gateway 独立于应用容器。

### 2.2.1 容器与 Stack 命名规范（NAS）

为便于在 Synology Container Manager 中识别，NAS 上本 Stack 的所有容器统一使用 `Aitutor-` 前缀，并写入自定义 label：

| Compose 服务 | 固定 container_name |
|---|---|
| gateway | `Aitutor-gateway` |
| core | `Aitutor-core` |
| deeptutor | `Aitutor-deeptutor` |
| per-user runner | `Aitutor-runner-<user-slug>`（按用户生成，不共享一个 runner） |
| postgres | `Aitutor-postgres` |
| minio | `Aitutor-minio` |
| redis | `Aitutor-redis` |
| ingest（profile） | `Aitutor-ingest` |

- Compose 项目名/Stack 标识：`aitutor`（`COMPOSE_PROJECT_NAME=aitutor` 或 compose 顶层 `name: aitutor`）；
- 内部网络名：`aitutor-net`；
- 每个容器增加 label：
  ```yaml
  labels:
    aitutor.stack: aitutor
    aitutor.component: gateway|core|deeptutor|runner|postgres|minio|redis|ingest
    aitutor.managed-by: compose
  ```
- 运维脚本用 `label=aitutor.stack=aitutor` 识别本 Stack，不依赖容器名猜测；`Aitutor-` 前缀仅用于 Container Manager 中的人眼识别；
- 现有 Windows 旧栈/其他项目的容器不改名；NAS 新 Stack 才使用该规范。

### 2.3 为什么比单容器更适合本项目

- **故障隔离**：core 的 QCore/TSC/Retrieval/asset 与 DT 前后端分属不同容器；single crash-loop 不阻塞整个 8686 入口；
- **独立更新**：可单独发布 core 或 deeptutor；runner 与 app 同步版本但仍可独立重启；gateway 只需 nginx 配置；
- **安全边界**：core 只持有 QCore/TSC 所需配置；DT 只持有 DeepTutor 配置；runner 不挂载敏感数据；gateway 不持有任何业务密钥；
- **资源管理**：可分别限制内存/CPU（GEN8 4 核 16GB 上更有余地）；
- **更清晰的“单一成品容器”**：每个容器职责单一，日志、健康检查、重启、滚动升级更直接。

代价：需要把内部服务地址从 `127.0.0.1` 改为 Docker 服务名；QCore/Retrieval/TSC/asset 需要监听容器网络可达地址；代码/环境变量要做一次清理。

### 2.4 必要的网络/环境配置

```text
gateway:
  upstream deeptutor: http://deeptutor:3782
  /qcore-assets/ → http://core:8812/
  /tsc/          → http://core:8820/
  /lesson/       → 挂载的 lesson-dist 静态目录

deeptutor:
  DEEPTUTOR_API_BASE_URL=http://deeptutor:18010  # Next 内部到 FastAPI（或同容器 localhost）
  QCORE_STUDENT_API_BASE=http://core:8811       # practice.py/qcore_context.py/qc_answer_key.py 实际读取
  QCORE_STUDENT_API_URL=http://core:8811   # 代码默认是 8801，必须显式覆盖为 core:8811，不能依赖默认值
  AITUTORS_RETRIEVAL_URL=http://core:8810/retrieve
  TSC_BASE_URL=http://core:8820
  QCORE_ASSET_BASE=/qcore-assets        # 返回给浏览器的相对地址
  MINIO_ENDPOINT=http://minio:9000
  # DeepTutor 不持有 QCORE_DATABASE_URL；Paper Library 元数据通过 core 的 /internal/paper-library API 读取
  # LML 是独立运行库读取链路，单独保留并核验：
  LEARNING_MATERIAL_DB_URL=postgresql://qcore_app:<pw>@postgres:5432/qcore_dev_test
  AITUTORS_INTERNAL_TOKEN=<必配：生成的内部服务 token，不得留空>
  # 多用户不得使用共享 workspace 的单一 runner；P1 代码已支持
  # DEEPTUTOR_SANDBOX_RUNNER_URLS=<JSON: {"<uid>":"http://runner-<uid>:8900"}>
  # （未配置用户/匿名用户 fail-closed；不会回退到共享 runner 或 subprocess）

core:
  QCORE_STUDENT_API_HOST=0.0.0.0
  QCORE_STUDENT_API_PORT=8811
  QCORE_DATABASE_URL=...@postgres:5432/qcore_six_subject_accept_01
  AITUTORS_INTERNAL_TOKEN=<必配：与 deeptutor 相同的内部服务 token>
  # Paper Library 元数据 API 也由 core 持有 QCore DB 连接；/internal/* 不通过 gateway 暴露
  QCORE_ASSET_BASE=/qcore-assets
  TSC_QCORE_ROOT=/app/Question Core
  TSC_DATA_DIR=/app/data/tsc
  TSC_BASE_URL=http://core:8820
  TSC_ASSET_BASE=/qcore-assets
```

必须改造：

1. `Retrieval/server.py` 绑定 `0.0.0.0`（或 host 环境变量）；
2. QCore Student API / asset server 监听 `0.0.0.0`（仅在 Docker 内网）；
3. `DeepTutor/services/chat_orchestrator.py` 的 QCore URL 默认对齐 `8811`/读取 env；
4. `DeepTutor/services/unified_retrieval.py` 支持 `AITUTORS_RETRIEVAL_URL`；
5. 前端/Next 的 Lesson 与资产 URL 使用同源相对路径：
   - `NEXT_PUBLIC_QCORE_ASSET_BASE=/qcore-assets`
   - `NEXT_PUBLIC_TSC_BASE=/tsc`
   - `LESSON_BASE_URL=/lesson`（或由请求 origin 构造）
   - TSC 的 `TSC_ASSET_BASE=/qcore-assets`
6. `bundle/route.ts` 的 `lesson_url` 必须根据请求 origin 构造（或支持 `/lesson` 相对配置），不能写死内网地址；
7. `auth.json.private_login_hosts` 加入 NAS 与域名；
8. **多用户工作区与 runner 隔离是 P1 实施阻断项**：现网工作区不是单一目录：
   - 默认/admin：`data/user/workspace`；
   - 非 admin 用户：`data/users/<uid>/user/workspace`（`multi_user/paths.py` 以 `data/users/<uid>/` 实例化，Jojo 等真实用户目录在这里）；
   - 因此**不能**靠设置全局 `DEEPTUTOR_WORKSPACE_ROOT=/workspace` 或迁移一个默认 `/workspace` 就认为工作区完整/隔离；
   - runner 不能挂载整个 `data/users/`，也不能与所有用户共享同一个 `/workspace`；
   - P1 必须选定并验证一种隔离方式：per-user runner（每个 runner 只挂当前用户工作区，DeepTutor 按 user_id 路由，未知用户 fail-closed）或 task-scoped ephemeral runner（每次任务只挂当前用户当前任务目录）；使用两个测试用户验证 A 不能读/写 B；
   - 全局 `/workspace` 仅允许在明确单用户模式使用，不作为本 NAS 多用户部署方案；
   - **P1 已确定沿用现网目录布局**：不设置全局 `DEEPTUTOR_WORKSPACE_ROOT=/workspace`，不拆分独立 `data/workspace`；DeepTutor data 整树保持在 `/app/DeepTutor/data`，admin 与各用户 workspace 位于原相对路径；每个 per-user runner 以相同绝对路径只读挂载该用户 workspace、单独可写挂载其 `outputs`。`data/workspace` 拆分推迟或取消，P1 不再采用。
9. 工作区外，runner 只读挂载 CLI apps；不挂载 `Docker socket`、`data/`、`data/users/`、账号、API Key、数据库配置；不 privileged、不用 host network、不挂载宿主根目录；
10. gateway nginx 必须显式配置 WebSocket `proxy_http_version 1.1`、`Upgrade`/`Connection` 头、长读超时及 SSE 禁止缓冲；否则 `/ws` 验收必失败。
11. **QCore DB 边界**：DeepTutor 移除 `QCORE_DATABASE_URL`；Paper Library 元数据改由 `core` 的 `/internal/paper-library` API 提供（`papers_router` 不发布到 gateway）；`lml.py`/`teaching_material.py` 删除从 QCore URL 推导 LML URL 的 fallback；`LEARNING_MATERIAL_DB_URL` 仍为 LML 必需。
12. **Runner 路由配置 fail-closed**：`DEEPTUTOR_SANDBOX_RUNNER_URLS` 只要非空，就视为启用了 per-user 隔离；JSON 非法、非对象、含空 key/value 时不得回退共享 runner/subprocess，所有执行拒绝并报配置错误。P1 代码与测试必须覆盖“坏配置全部拒绝”。
13. **`/internal/*` 防护**：gateway 明确不转发 `/internal/`；QCore 8811 永不发布到宿主/LAN；`/internal/paper-library` 校验 `X-Aitutors-Internal-Token`。**`AITUTORS_INTERNAL_TOKEN` 是 NAS env 必配项（非可选），core 与 deeptutor 必须一致；P2 启动检查必须确认已设置且两端一致**；token 缺失/不一致时不得启动生产栈。

### 2.5 公共入口与外网端口

- gateway 发布 `8686:8686`，容器内监听 8686；内网访问 `http://192.168.0.100:8686`。
- 外网当前通过花生壳动态端口转发到 NAS 8686；外网端口由花生壳侧调整。
- 所有前端公共资源使用同源相对路径（`/qcore-assets/`、`/tsc/`、`/lesson/`），外网端口变化时只更新花生壳映射/用户书签，不需要改应用、重建镜像或改内部配置。
- 本阶段不使用固定 80/4998 方案，也不额外部署占 80/4998 的 nginx。
- **安全门禁**：内网 LAN 验证可用 HTTP；公网正式给学生使用时必须 HTTPS 或 VPN/受控通道；仅 `auth.enabled=true`、限速、`private_login_hosts` 不能替代传输加密；若 HTTPS/VPN 未完成，公网入口不得用于真实学生账号与生产业务。

---

## 3. 数据分层与源文件规则

### 3.1 四类数据

| 类型 | 含义 | 例子 | 处理 |
|---|---|---|---|
| **A 运行数据** | 线上运行必需 | PG 两个运行库、DeepTutor data、MinIO、检索索引、TSC data、活跃 QCore 资产、配置/密钥 | 切换前迁移；必须备份 |
| **B 备份** | 故障/升级恢复用 | pg_dump、数据 tar、配置快照、审计归档 | 保留策略；不参与运行 |
| **C 可重建派生数据** | 由源/代码重新生成 | OCR 文本、Markdown、页图、Manifest、派生索引 | 可删除/重建；不长期备份 |
| **D 历史/测试产物** | 过去任务或测试 | `Question Core/runs`、tests、data_e2e、pytest 临时 | 不进入在线运行区；审计需要时单独归档 |

### 3.2 `BaiduSyncdisk` 实时源

- 唯一权威源；所有应用/ingest 进程只读挂载；
- 文件身份 = 相对路径 + 内容 SHA256；源变化产生新版本；
- 已发布数据不自动改写/删除；源删除只标记待复核；
- 扫描跳过 `.downloading`、`desktop.ini`、临时文件；
- 增量扫描维护 manifest：路径、大小、mtime、SHA256、年级/年份/学科、处理状态、derived key；
- `derived/` 保存可重建产物，不写入源目录；新内容先入 staging/新导入库，经 Content Audit/Admission 后再发布。
- **“唯一权威”只指原始源文件层**：`BaiduSyncdisk` 是原始/教辅文件的唯一权威源；MinIO 对象、`learning_materials`、检索索引、PG 题目/证据链仍是独立运行态数据，按运行数据备份策略保护；源文件迁移或去重**不会自动删除/改写运行态数据**。

### 3.3 `Preprocessing/original` 及全部教辅类文档去重并补入 `BaiduSyncdisk`

按 Owner 指示执行：

1. 生成双方文件清单：相对路径、大小、mtime、SHA256；对象包括 `Preprocessing/original` 与现有教辅散落副本（MinIO 导出件、KI 侧副本、旧 Windows 盘）；**MinIO 内对象在去重完成前不删除**；
2. 以 SHA256 判断重复；重复文件不迁移；
3. `BaiduSyncdisk` 没有的独有文件：
   - **直接补入 `/volume1/AITutor/BaiduSyncdisk/` 对应相对目录**，由百度云自动同步；
   - 先写临时文件，SHA256 校验后原子改名；
   - 目标路径已存在且内容不同：**不覆盖**，放冲突目录并记录，待人工确认；
   - 生成 `manifest.jsonl` 和统计报告；
4. 这是额外的一次性源文件补全任务，不是应用/ingest 的常规写路径；执行时避开入库扫描，复制完成后等待百度云同步并抽查；
5. 267 GB 左右的读取/哈希可放在首版上线后执行，不阻塞切换；旧 Windows 文件保留到验收稳定；
6. 百度云同步边界试点：先做 100 个教辅文件的往返一致性测试（SHA256 双向核对、中文路径/括号、断点/半成品 `.downloading`、单文件大小限制），通过后再批量补入；教辅上云的版权/隐私边界由 Owner 确认，技术流程只保证只读挂载与运行数据不被误删。

### 3.4 `Question Core/runs` 与溯源

- 不进入在线运行区、不挂载给应用、**不重新跑历史切片入库**；已有结果以 PG + 活跃资产 + MinIO 为准；
- 但 `Question Core/runs` 中的 OCR/Markdown、Manifest、Content Audit、导入记录是重要审计证据：
  - 首版验收后，将 `Question Core/runs` 压缩归档到 `/volume1/AITutor/backups/audit/question-core-runs-<date>.tar.zst`（或等价压缩包）；
  - 至少保留与线上已发布 revision 关联的 run；记录 SHA256 与文件清单；
  - 旧 Windows 磁盘保留至验收稳定；
- 在线溯源依赖：PG 的 `qcore_evidence_records`、`qcore_asset_refs`、revision/state history、活跃 allowlist 资产和 MinIO 原件；审计归档用于离线复核。

---

## 4. 运行数据盘点（切换前迁移）

| 数据 | 当前规模 | 迁移目标/方式 |
|---|---:|---|
| `qcore_six_subject_accept_01` | 3,776 MB；228,506 题、246,164 revisions、56,276 asset refs、614,311 evidence、750,831 state history | NAS `postgres`；停写后 `pg_dump -Fc` → `pg_restore` |
| `qcore_dev_test` | 55 MB；159 材料、12,973 单元、19,225 chunks、31 OCR run | NAS `postgres`；同上；**注意是 LML 运行库** |
| MinIO | 8.2 GB；`aitutors-learning-materials`、`aitutors-papers` | NAS `minio`；停写后优先在 staging 用 `mc mirror` 复制并核对对象数/抽样哈希/元数据，记录 8.2 GB 全量耗时 |
| `DeepTutor/data` | 0.77 GiB；chat/session、workspaces、users、system、settings | `/volume1/AITutor/data/deep-tutor` → deeptutor 容器 |
| `DeepTutor/data` 内的 `user/workspace` | admin 工作区 | 保留在 `DeepTutor/data` 整树；P1 不拆分 `data/workspace`，不设置全局 `/workspace` |
| `DeepTutor/data` 内的 `users/<uid>/user/workspace` | 非 admin 工作区（Jojo 等真实用户） | 随 `DeepTutor/data` 整树迁移；per-user runner 只挂对应路径 |
| `DeepTutor/data/cli-apps`（如存在） | CLI apps | 同路径挂给 runner 只读 `/app/data/cli-apps`（由 Compose 显式挂载） |
| Retrieval 活跃索引 | `rag.sqlite3` 约 742 MB + manifest | `data/retrieval-index` → core 只读 |
| TSC data | 约 101 MB | `data/tsc` → core `/app/data/tsc` |
| 活跃 QCore 资产 | allowlist + `production/ocr` 3,614 文件 / 0.08 GiB | `data/qcore-assets` → core 只读 |
| 配置/密钥 | DeepTutor settings、TSC env、MinIO/DB 凭据、模型 API Key、OCR Token | NAS env（600）+ `data/deep-tutor`；不入镜像 |

### 4.1 历史/其他 PostgreSQL 库

- 历史/验证库（`qcore_*_restore_check_*`、`qcore_g10_pilot_01` 等）不进入 NAS 在线库；可在清理旧 Windows 前用 `pg_dump -Fc` 归档到 `backups/db/historical/`；
- 明确测试库不迁移；
- 旧 Windows 数据库在验收稳定前不删除；
- 实施前再次生成完整 DB 清单。
- **恢复核对 SQL 必须带 schema**：
  - `public.qcore_questions` 等；
  - `learning_materials.material`、`learning_materials.material_unit`、`learning_materials.material_chunk`、`learning_materials.material_ocr_run`；
  - 不能依赖默认 `search_path=public`。

### 4.2 磁盘容量预算

- 当前 `/volume1` 可用约 5.3 TB；
- 初始一次性占用估算：
  - 运行热数据约 14–20 GB（含恢复后的 PG、MinIO 8.2 GB、DeepTutor、检索、TSC、资产）；
  - 镜像/镜像 tar/旧版本保留约 15–25 GB（core、deeptutor、runner、nginx、postgres、minio、redis）；
  - 首轮备份 + 审计归档（Question Core/runs 压缩后暂按 15–25 GB）+ 历史 DB dump 约 30–60 GB；
  - derived/OCR/pilot 入库产物另计，先预留 ≥100 GB；
- 建议：
  - **开工最低可用空间 ≥ 200 GB**（硬门槛）；
  - **推荐保持 ≥ 500 GB 可用空间**，为 derived、备份轮转和后续全量导入留余量；
  - 低于 500 GB 告警，低于 200 GB 停止入库/大备份；
- 实施 P2 前用 `df -h /volume1` 实测并记录；BaiduSyncdisk 源文件不纳入占用重复计算。

---

## 5. 迁移与切换步骤

### 5.1 阶段 0：确认与准备（不动生产）

1. 确认外网入口：按当前方案使用花生壳动态外网端口 → NAS 8686（现为 `kurtcloud.cn:11051`）；外网端口变化时由 Owner 在花生壳改映射到 8686；不写死端口；是否启用 HTTPS 由 Owner 后续决定；
2. 确认历史 DB/旧 Windows 保留期限、回滚窗口和镜像校验流程；
3. 确认切换窗口（预计 30–90 分钟，视 8.2 GB MinIO 与数据库迁移速度）；
4. 在 PC 构建 `aitutor-core`、`aitutor-deeptutor`、`aitutor-runner` 镜像及 `gateway` 配置；记录镜像 SHA256；
5. 准备备份、校验、恢复、反向迁移脚本；做一次 staging 影子验收（测试账号，不写入真实生产）。

### 5.2 阶段 1：NAS 基础设施准备

1. 创建 `/volume1/AITutor/deploy`、`data`、`derived`、`work`、`backups`、`logs`；
2. 启动 `postgres`（16.15）、`minio`（固定版本；从 PC 传镜像）、`redis`（可选/内部）；
3. 初始化 `qcore_app` 角色、两个 runtime DB；env 权限 600；
4. 验证仅 gateway 8686 对 LAN 发布，内部端口不发布；
5. 关键 env 启动检查：`AITUTORS_INTERNAL_TOKEN` 已设置、非空，且 `core` 与 `deeptutor` 取值一致；不满足不得启动服务；
6. 实测可用空间满足 4.2 门槛。

### 5.3 阶段 2：最终备份与热数据迁移

1. 公告维护窗口；停止 Windows 旧栈所有写入进程（DeepTutor backend/frontend、QCore、Retrieval、TSC、asset、旧 MinIO）；Lesson 是静态产物，不在停写进程清单；旧 PostgreSQL 只用于导出；
2. 导出活跃库（`pg_dump -Fc`）；历史库按需导出到 `backups/db/historical/`；
3. 复制 `DeepTutor/data`、`TSC/data`、活跃 Retrieval 索引、活跃 QCore 资产、workspace/cli-apps；
4. 停止后复制 MinIO 8.2 GB 两 bucket；优先在 P2 staging 用 `mc mirror` 做一次全量演练并记录耗时，核对对象数量、抽样 SHA256 和必要元数据；切换时按已演练方式执行；
5. 记录大小、文件数、SHA256；
6. 在 NAS 恢复两个 DB，使用 schema 限定 SQL 核对：
   - `public.qcore_questions=228506`、`public.qcore_revisions=246164`、`public.qcore_asset_refs=56276`、`public.qcore_evidence_records=614311`、`public.qcore_state_history=750831`（均在 `qcore_six_subject_accept_01`）；`aitutors_library.paper=2`（同在 `qcore_six_subject_accept_01`，不在 `qcore_dev_test`）；
   - `learning_materials.material=159`、`learning_materials.material_unit=12973`、`learning_materials.material_chunk=19225`、`learning_materials.material_ocr_run=31`、`material_kfc_link=8`；
7. 校验 SQLite `PRAGMA integrity_check`、MinIO 对象数/抽样哈希、allowlist 资产存在。
8. 增加 Jojo 学习记录完整性验收（迁移前后对比）：`notebook_entries=834`、`practice_review_state=86`（`is_mistake` 1 为 80）、`mastery` 的 `student-papers revision` 与 `state_sha` 与迁移前一致；`chat_history.db`、`mastery.sqlite3` 的 `PRAGMA integrity_check=ok`。

### 5.4 阶段 3：配置与启动

1. 修改 NAS 副本 `auth.json`：`private_login_hosts` 加入 `192.168.0.100`、`kurtcloud`、`kurtcloud.local`、`kurtcloud.cn`；保持 `auth.enabled=true`；
2. `system.json`：backend_port=18010、frontend_port=3782、next_public_api_base 为空；
3. `TSC_DATA_DIR=/app/data/tsc`、`TSC_QCORE_ROOT=/app/Question Core`、`TSC_ASSET_BASE=/qcore-assets`；
4. 密钥策略：保留模型 API Key / OCR Token；重新生成 PostgreSQL、MinIO、TSC service token、TSC signing secret；写 NAS env；容器用户 `1026:100`；
5. 核对镜像 SHA256 后 `docker load`；
6. `docker compose up -d`；检查：
   - 所有服务 healthy（含 gateway、core、deeptutor、sandbox-runner、postgres、minio、redis）；
   - `/health/ready`、`/api/health` 200；
   - 仅 8686 发布；其余端口内部不可从 LAN 访问；
   - 日志无权限/路径/SQLite/DB 错误。

### 5.5 阶段 4：验收、切换、观察

1. 另一台 LAN 设备访问 `http://192.168.0.100:8686`，执行第 9 节验收；
2. 外网验证当前动态入口 `http://kurtcloud.cn:<当前端口>`（当前 11051）；确认浏览器 Network 中 `/qcore-assets/`、`/tsc/`、`/lesson/` 都是同源相对路径；外网端口更新时仅需改花生壳映射到 NAS 8686；
3. 验收通过后切换用户入口；
4. Windows 旧栈保持停止、数据保留；观察期建议 7–14 天；
5. 清理临时 `/etc/sudoers.d/aitutor-docker`；建立备份/监控。

### 5.6 回滚策略（必须包含数据写入处理）

**切换前/影子阶段**：NAS 只使用测试账号和只读/副本数据，真实生产仍在 Windows；此阶段失败直接停 NAS，不影响生产。

**正式切换后的回滚**：

1. 设置明确 **回滚窗口**（建议 24 小时）和 **责任判定点**：
   - 窗口内、真实用户尚未产生写入：停止 NAS，直接恢复旧 Windows 快照与 8668 入口；
   - 一旦真实用户已经在 NAS 写入会话/上传/课程数据，**不能只重启旧 Windows 而丢失 NAS 期间数据**；
2. 有写入后的回滚采用**反向迁移**：
   - 停止 NAS 应用容器（保持 NAS 数据只读）；
   - 导出 NAS 当前 PostgreSQL 两个运行库、MinIO、DeepTutor data/workspaces、TSC、活跃资产和配置到 `backups/rollback/`；
   - 停止 NAS 写入后，将上述数据按同一迁移脚本恢复到 Windows 旧栈（Windows 旧数据先做快照）；
   - 启动 Windows 旧栈并核对数据；如反向迁移失败，优先修复 NAS 前向运行，不静默回退到旧快照；
3. 切换前做一次反向迁移演练，确认脚本可用；反向迁移脚本纳入版本化部署资产；
4. 任何时候禁止 Windows 和 NAS 同时写同一业务库。

---

## 6. BaiduSyncdisk 增量导入（部署成功后另行启动）

1. 只读挂载 `/volume1/AITutor/BaiduSyncdisk:/mnt/BaiduSyncdisk:ro` 仅给 `ingest` worker；
2. 单独 `ingest` image/compose profile，不进入默认栈；产出写 `derived/`，状态写 `work/ingest/`；
3. 源清单：路径、大小、mtime、SHA256、年级/年份/学科；跳过 `.downloading`、`desktop.ini`、缓存；
4. 格式分流：PDF 文本层可读优先抽取、扫描件走 OCR；DOCX 抽取；DOC 用 Linux LibreOffice；zip 解压到临时区；
5. 试卷 → Preprocessing/Manifest/Strict Adapter → 新 staging 导入库（不直接覆盖当前 `qcore_six_subject_accept_01`）；教材/教辅/五三/清单 → LML → MinIO + `learning_materials` → Retrieval；
6. 试点 100–300 份或一个年级/学科，核对题目/答案/解析/图片/来源页与 citation，记录 OCR 消耗/耗时/存储增长；
7. 全量分批，断点续跑、幂等、失败重试、限速；源变化仅增量处理，已发布数据不自动改动，源删除只标记待复核；
8. 入库前改造现有 Windows 硬编码脚本：`exam_import` 的 `D:\Project\AITutors`/PowerShell OCR token、`material_ingest` 的 `win_ocr_pages.ps1`，以及 KI 侧 `material_library.py`、`add_text_books_to_lml.py` 等默认 `http://127.0.0.1:59000` 的 MinIO 地址，统一改为读取 `MINIO_ENDPOINT` 环境变量。

---

## 7. 系统更新、升级与备份维护

### 7.1 镜像与发布

- 固定版本 tag：`aitutor-core:<date-ver>`、`aitutor-deeptutor:<date-ver>`、`aitutor-runner:<date-ver>`；gateway 使用固定版本 `nginx`；基础设施使用固定版本；
- 构建在 PC/CI 完成，生成 `linux/amd64` 镜像；不在 NAS 上构建大镜像；
- **NAS 无 VPN，不能依赖 NAS 拉取公网镜像**：所有镜像都必须在 PC 上构建/拉取，导出离线 tar，再上传 NAS；NAS 只做 `docker load` + `docker compose up`，不执行 `docker build`、不执行 `docker pull`。服务使用 `pull_policy: never`（或 `--pull never --no-build`），镜像缺失时立即失败而不是尝试联网。
- 离线镜像包至少包含：`aitutor-core`、`aitutor-deeptutor`、`aitutor-runner`、`nginx:1.27-alpine`、`postgres:16.15`、`minio` 固定版本、`redis:8.10.1-alpine`；每个镜像单独的 `.tar`（或 `.tar.gz`）+ `.sha256`，另有一份 `images-manifest.json` 记录 tag、image ID/digest、commit、构建平台。
- 传输路径：PC 构建/导出 → SMB/SSH 上传 `/volume1/AITutor/deploy/images/` → NAS 校验 SHA256 → `docker load` → 检查 `docker image inspect` → `docker compose up -d`。离线包需要按当前 NAS 可用空间预留并记录总大小。
- 部署用的 Compose 不包含 `build:` 指令；Dockerfile 仅保留在仓库供 PC 构建，不上传后在 NAS 构建。`sandbox-runner` 也只加载预构建镜像，NAS 上不安装构建依赖。
- **DeepTutor 镜像采用 NAS 专用多阶段 Dockerfile**（`Infrastructure/deploy/nas/deeptutor/Dockerfile`），保留 `WORKDIR=/app/DeepTutor`、`DEEPTUTOR_HOME=/app/DeepTutor`、数据目录 `/app/DeepTutor/data`；不照搬上游 `/app` 布局，也不修改 Compose 工作区路径。构建阶段分离 frontend-builder / python-builder / runtime；运行时包含 LibreOffice、ffmpeg、CJK 字体的依据是 DeepTutor 主进程确有直接调用（`services/office_preview.py`、`reading/ingestion.py`），这些功能不在 P1 中删除，Runner 的工具链仍独立。runtime home 断言 `get_runtime_data_root() == /app/DeepTutor/data`。
- **镜像供应链校验**：
  - 保存镜像 tar 时生成 `deploy/images/<image>.tar.sha256`；
  - 记录到 `backups/manifest/`；
  - `docker load` 前在 NAS 校验 SHA256，不匹配禁止加载；
  - 记录镜像 ID/digest、git commit、构建平台、基础镜像版本；每个 release 的 core/deeptutor/runner 使用同一 commit/tag，避免版本交叉；
  - 镜像 tar 的 SHA256 仅证明传输完整，不能单独证明来源；发布记录必须能追溯仓库+commit+构建者/平台+基础镜像；
- 发布流程：

```text
1. 确认 release 说明、DB/API/UI 兼容性；在 staging 验证
2. NAS 升级前备份（两个 DB、DeepTutor data、MinIO、配置/镜像 tag）
3. PC 构建并传 core/deeptutor/runner 镜像 tar + SHA256
4. NAS 校验 SHA256 → docker load
5. 更新 Infrastructure/deploy/nas 下的 compose/env 中镜像 tag
6. docker compose up -d
7. 检查 health、日志、8686、登录/Chat/QCore/LML/TSC/Lesson/runner
8. 保留上一版镜像和升级前备份（至少 2 个稳定版本）
9. 失败：切回上一版本镜像；涉及 DB 时恢复升级前备份或执行反向迁移
```

- Compose 使用 `healthcheck` + `depends_on: condition: service_healthy`；网关独立；单个服务重启（`docker compose restart core` 或 `restart deeptutor`）即可，不需要重建整栈；若修改镜像/Compose 配置才重建对应服务。
- schema/索引变更：先 staging 库验证迁移脚本，再维护窗口执行；禁止无备份直接升级。

### 7.2 配置/密钥/时区

- 配置修改：`/volume1/AITutor/deploy/env/aitutor.env`（600）→ recreate 受影响服务；DeepTutor settings 修改后重启 `deeptutor`；
- 密钥：模型 API Key / OCR Token 原样迁移；PG/MinIO/TSC token/signing secret 新生成；轮换前备份；
- PostgreSQL `postgres-init` 只在首次空数据目录执行；之后修改 `QCORE_APP_PASSWORD` 不会自动改数据库角色密码，必须显式执行 `ALTER ROLE qcore_app WITH PASSWORD ...`、更新 env 并验证连接；不要误以为重建容器会轮换密码。
- 所有容器、PostgreSQL、NAS 计划任务统一 `TZ=Asia/Shanghai`，日志/db dump/备份文件名使用同一时区；
- 不手工进容器修改代码/配置；不以临时 `docker exec` 变更作为长期状态。

### 7.3 备份与恢复

| 对象 | 频率/时机 | 方式 | 保留 |
|---|---|---|---|
| PostgreSQL 两个运行库 | 每日 + 升级前 | `pg_dump -Fc`（schema 限定核对） | 7 日 + 升级前 |
| DeepTutor data、workspace、TSC data | 每日/升级前 | tar/一致快照 | 7 日 + 升级前 |
| MinIO 两个 bucket | 每周/升级前 | volume/对象镜像 | ≥4 周 |
| 配置/env/镜像 manifest | 每次变更前 | 600/校验值 | 最近 10 版 |
| 审计归档、历史 DB dump | 切换后一次/按期 | 压缩包 | 长期 |
| derived 缓存 | 不强制 | 可由源重建 | 无需长期 |

- 备份记录：时间、大小、SHA256、恢复命令；由 DSM Task Scheduler/独立 backup 任务执行；
- 至少做一次恢复演练，以及一次反向迁移演练。
- 可选第 0 层保护：若卷为 Btrfs，启用 DSM Snapshot Replication 对 `data/`、`deploy/env` 做定时快照（不是上线前置条件）；保留策略由 DSM 设置。

### 7.4 监控、日志与安全

- Docker `json-file`：`max-size 10m`、`max-file 3`；应用日志集中 `logs/`；
- NAS `logs/` 应用日志按日保留 14–30 天，并设置清理任务，避免无限增长；
- 健康检查：`/api/health`、`/health/ready`、`docker compose ps`、PostgreSQL/MinIO/cpu/内存/磁盘；
- 磁盘告警：可用空间 <500 GB 预警，<200 GB 停止入库和大备份；
- 首版资源限制：runner 已设置 mem 1g/cpus 1/pids 256；core/deeptutor/postgres/minio/redis 首版暂不加硬限制，P2 在 NAS 上实测内存/CPU 后再补，避免未实测就误杀。
- **NAS 真机实测修正**：DSM 当前内核/cgroup 不支持 CPU CFS 配额和 PID 限制（`--cpus` 会直接报错，`pids_limit` 仅警告并丢弃）；Compose 已移除 `cpus`/`pids_limit`，仅保留有效的 `mem_limit: 1g`。Runner 并发/速率由应用侧 `DEEPTUTOR_SANDBOX_MAX_CONCURRENT` / `MAX_PER_MINUTE` 与命令 timeout 控制；P2 不再依赖 NAS 的 CPU/PID cgroup 限制。
- **外网安全门禁**：当前花生壳 HTTP 明文；**LAN 测试可用 HTTP，公网正式使用前必须 HTTPS 或 VPN/受控通道；未完成前公网入口不得用于真实学生账号和生产业务**。同时：
  - 保持 `auth.enabled=true`；`private_login_hosts` 配置正确；
  - 在 gateway nginx 对 `/api/auth/login` 等路径加 `limit_req` 限速；记录并巡检失败登录日志；
  - 开启/评估 DeepTutor `security_guard`（当前 `enabled=false`），配置可信代理/白名单；若不能安全启用，至少网关层限速+访问保护；
  - 建议使用 HTTPS 或仅 VPN/受控通道；不让 `/qcore-assets`、`/tsc`、`/lesson` 成为无边界公网入口，复核其访问策略；
  - 禁止暴露 PostgreSQL/MinIO/Redis/QCore/Retrieval/TSC/asset 内部端口。

### 7.5 Runner 隔离与容器安全约束（P1 阻断项）

- 多用户 workspace：admin 为 `data/user/workspace`，非 admin 为 `data/users/<uid>/user/workspace`（以 `multi_user/paths.py` 为准）；不能只迁默认 workspace，也不能用全局 `/workspace` 覆盖所有用户；
- **不得把 `data/users/` 整体挂载给 runner**；runner 每次任务只能访问当前用户、当前任务所需工作区；优先 task-scoped ephemeral runner；若采用常驻 per-user runner，则每个 runner 只挂该用户工作区，DeepTutor 按 user_id 路由，未知用户 fail-closed；两个测试用户交叉访问测试必须证明 A 无法读/写 B；
- 路径遍历防护：所有挂载、workdir 必须 realpath 校验并限制在允许根内；
- Runner 安全配置：不挂载 Docker Socket、不 privileged、不用 host network、不挂载宿主根目录或其他业务容器数据；`read_only: true`、`cap_drop: ALL`、`no-new-privileges`、pids/mem/cpu/tmpfs/timeout 限制；默认禁止公网，确需依赖时网络白名单；任务结束清理临时文件/环境；执行失败不能影响 DT/QCore/gateway；
- 这些要求必须落实到 `aitutor-runner` 的 Dockerfile、Compose、runner 配置和验收测试，不能只写文档。

---

## 8. 仓库与部署资产位置（合规修订）

根据 `AGENTS.md` §9，仓库根目录不允许新建 `deploy/`。部署资产改放：

```text
Infrastructure/deploy/nas/
├── docker-compose.yml
├── env.example
├── gateway/nginx.conf
├── core/Dockerfile
├── deeptutor/Dockerfile
├── runner/Dockerfile
├── postgres-init/01-init-aitutor.sh
├── supervisord/*.conf
└── scripts/
    ├── build_images.ps1 / build_images.sh
    ├── prepare_build_context.py
    ├── verify_images.sh
    ├── backup.sh / restore.sh / reverse_migrate.sh
    └── preflight.sh
```

- 仓库根目录不新增 `deploy/`；`Infrastructure/` 是既有核心模块目录；
- NAS 运行时仍可使用 `/volume1/AITutor/deploy` 存放从仓库复制/同步的部署文件和实际 env；
- 构建上下文仍排除 `data/`、`.env*`、`model_catalog.json`、`runs/`、`tests/`、`.venv`、`node_modules`、缓存、`BaiduSyncdisk`。

---

## 9. 验收清单

### 9.1 基础设施

- [ ] Stack 名称为 `aitutor`；容器名均以 `Aitutor-` 开头（gateway/core/deeptutor/runner-*/postgres/minio/redis/ingest）；label `aitutor.stack=aitutor` 完整；
- [ ] Compose 全部服务 healthy：gateway/core/deeptutor/sandbox-runner/postgres/minio/redis；
- [ ] 仅 gateway 8686 对 LAN 发布；内部端口不暴露；
- [ ] `/api/health`、`/health/ready` 200；WS `/ws`、SSE `/api/calendar/stream` 正常；
- [ ] core 或 deeptutor 单独重启不影响 gateway；NAS 重启后全部恢复；
- [ ] 镜像 SHA256 校验通过，上一版本可加载回滚；
- [ ] TZ=Asia/Shanghai 生效（日志/db dump 时间一致）。

### 9.2 业务与数据

- [ ] `http://192.168.0.100:8686` 登录 Admin/Jojo；浏览器无 `127.0.0.1` 请求；
- [ ] 外网（当前 `kurtcloud.cn:11051`，端口变化时花生壳重新映射到 NAS 8686）访问正常，公共资源为同源相对 URL；
- [ ] Chat 流式正常；DeepSeek Flash 不生成冗长 COT；
- [ ] QCore 题目计数、练习、`/qcore-assets/` 白名单图片正常；
- [ ] schema 限定核对：public QCore 计数、`learning_materials.*` 计数一致；
- [ ] LML/Retrieval 引用正确；TSC 搜索与 `/lesson/` iframe 正常；
- [ ] MinIO 两个 bucket 对象可读；Paper Library 正常；
- [ ] 上传、附件、workspace、账号登录持久化；
- [ ] `sandbox-runner` 实际执行一次代码/Office 任务，runner 看不到账号/API Key/DB；
- [ ] 两个测试用户交叉验证：A 的任务无法读取/修改 B 的工作区；runner 挂载不包含其他用户目录；runner 不能通过路径遍历访问其他用户目录；
- [ ] Jojo 学习记录完整性：`notebook_entries=834`、`practice_review_state=86`（`is_mistake` 1 为 80）、mastery `student-papers revision` 与 `state_sha` 与迁移前一致；`chat_history.db`、`mastery.sqlite3` `PRAGMA integrity_check=ok`；
- [ ] SQLite/索引完整性通过；备份可恢复；反向迁移/回滚演练通过；
- [ ] `BaiduSyncdisk` 只读无写入；`Question Core/runs` 审计归档可校验；
- [ ] 后续源文件变化不自动改写已发布数据。

### 9.3 安全

- [ ] 登录限速/失败日志巡检/安全守卫配置确认；
- [ ] `AITUTORS_INTERNAL_TOKEN` 已设置且 core/deeptutor 两端一致；`/internal/*` 未通过 gateway 暴露；
- [ ] 公网正式使用前已启用 HTTPS 或 VPN/受控通道；HTTP 仅用于 LAN 测试；`cookie_secure` 与协议一致；
- [ ] 无密钥进入镜像/Git/日志；`private_login_hosts` 正确；
- [ ] `/qcore-assets`、`/tsc`、`/lesson` 外网边界已复核。

---

## 10. 阶段与待确认

### 10.1 阶段估算

| 阶段 | 内容 | 预计 |
|---|---|---:|
| P0 | 确认动态端口方案、HTTPS/公网门禁、保留策略、切换窗口、磁盘实测 | 0.5 天 |
| P1 | 编写 Infrastructure/deploy/nas、多镜像构建、公共 URL/服务地址改造 | 1–1.5 天 |
| P2 | NAS 基础设施 + staging 影子验收（测试账号） | 0.5–1 天 |
| P3 | 停 Windows、最终迁移、切换、验收 | 0.5–1 天 |
| P4 | 备份/恢复/反向迁移演练、监控与安全限速、源文件补全/审计归档 | 0.5 天以上 |
| P5 | BaiduSyncdisk 清单与试点（另行排期） | 1–2 天 |

### 10.2 待 Owner 确认

1. 外网本阶段已按“花生壳动态端口 → NAS 8686”执行（当前 11051）；是否启用 HTTPS/VPN 或以后改用固定入口由 Owner 后续决定；不把外网端口写死到应用配置；
2. 是否接受观察期建议与反向迁移回滚策略（包括回滚窗口/真实写入后的处理）；
3. 历史 PostgreSQL 库/旧 Windows 数据保留期限；
4. `Question Core/runs` 审计归档范围（建议全部或所有已发布 revision 相关 run）；
5. 是否启用 Redis 容器（建议包含但当前不切换 DeepTutor backend，或先保持 profile 可选）——当前无业务依赖；
6. TSC 拍照 OCR 的代理/API 可达性确认；
7. 切换窗口（预计停机 30–90 分钟）。

---

## 11. 本次只读与未执行说明

- 本计划仅更新文档；未在 NAS 创建/删除文件或容器，未改 Windows 生产数据；
- 此前所有临时 NAS 操作已回滚，`/volume1/AITutor` 仅有 `@eaDir` 与 `BaiduSyncdisk`；
- 仍保留的接入配置：SSH 端口 99、`kurt` 公钥登录、`@fake_home_link` 修复、临时 `/etc/sudoers.d/aitutor-docker`（实施结束/不继续时由 Owner 决定是否删除）。

---

## 12. 第三轮审核条件与批准边界（2026-12-18）

### 12.1 当前批准状态

- **P1（部署资产建设、镜像构建、必要代码适配、Runner 隔离设计/验证）**：有条件批准；这是当前可执行范围。
- **P2（NAS 基础设施 + staging 影子验收）**：暂缓，待 P1 通过。
- **P3（停止 Windows 生产栈、迁移真实数据、正式切换）**：暂不批准。
- **P4（恢复/反向迁移演练、安全与监控验收）**：后续批准。
- **P5（BaiduSyncdisk 批量补全/增量导入）**：独立任务，另批。
- Windows 生产栈继续是唯一生产环境；P1 不得顺手修改 Windows 生产数据库、停止生产进程或提前向 NAS 迁移真实数据。

### 12.2 实施前阻断项

1. **多用户工作区与 Runner 隔离**（见 §2.4、§4、§7.5）：
   - 现网 admin 工作区为 `data/user/workspace`，非 admin 为 `data/users/<uid>/user/workspace`；
   - 不得共享单一 `/workspace`、不得挂载整个 `data/users/`；
   - P1 必须选定并验证 per-user runner 或 task-scoped ephemeral runner；两个测试用户交叉隔离测试；未知用户 fail-closed；
   - 不能把应用层路径限制当成容器文件系统隔离。
2. **公网安全门禁**：LAN 可用 HTTP；公网正式使用前必须 HTTPS 或 VPN/受控访问；未完成前不得将公网入口用于真实学生账号和生产业务；`auth.enabled`/限速不能替代传输加密。
3. **Runner 容器安全约束**（§7.5）必须写入 Compose/配置/验收：无 Docker Socket、无 privileged、无 host network、不挂载宿主根目录，资源/超时/网络白名单/清理。
4. **镜像来源可追溯**：记录 tar SHA256、image ID/digest、commit、构建平台、基础镜像版本；core/deeptutor/runner 同 release 使用同一 commit/tag。

### 12.3 对 MIMO “删除 QCORE_STUDENT_API_BASE”的代码核验纠正

经当前代码只读核验：

- `QCORE_STUDENT_API_URL` 被 `DeepTutor/deeptutor/services/chat_orchestrator.py:26` 读取（默认 8801）；
- `QCORE_STUDENT_API_BASE` 被 `DeepTutor/deeptutor/api/routers/practice.py:226`、`DeepTutor/deeptutor/services/qcore_context.py:81`、`DeepTutor/deeptutor/services/practice/qc_answer_key.py:45` 读取（默认 8811）；

因此 `QCORE_STUDENT_API_BASE` **不是未使用变量，不能删除**；NAS 部署必须同时显式设置：

```text
QCORE_STUDENT_API_URL=http://core:8811
QCORE_STUDENT_API_BASE=http://core:8811
```

如后续要把两者统一为一个变量，需作为独立的小型代码兼容改造并补测试，不能在部署配置里删除其中一个。

### 12.4 已吸收的 P2/P3 低风险加固

- KI `material_library.py`、`add_text_books_to_lml.py` 等 MinIO 默认 `59000` 改为 `MINIO_ENDPOINT`；
- Jojo 学习记录验收指标（834/86/80、mastery revision/state_sha、SQLite 完整性）；
- MinIO 优先在 staging 用 `mc mirror` 全量演练并计时/核对对象与哈希；
- Btrfs 卷可启用 DSM 快照作为额外保护层；
- `logs/` 按日保留 14–30 天；
- gateway 配置 `Upgrade`/`Connection` WebSocket 头和 SSE 禁用缓冲；
- sandbox-runner 使用独立 `aitutor-runner:<tag>` 镜像；
- 停写清单移除 Lesson 静态产物；
- 修正 TSC 验收文字；
- `aitutors_library.paper=2` 明确属于 `qcore_six_subject_accept_01`。

### 12.5 目标提醒

本次部署的目标是**把现有 Windows 生产系统完整、可回滚地迁移到 NAS**，不是借迁移重新设计 AITutors 业务。所有容器化改造应限于部署、路径/URL、环境变量、安全与隔离必需项；不得改动 Question Core 业务语义、数据契约或已发布数据。

---

## 13. P1 实施指令（2026-12-18  Owner 确认）

### 13.1 P1 必须落实的五项

1. **QCore 数据库访问边界**：DeepTutor 不持有 `QCORE_DATABASE_URL`；QCore 数据库连接只配置在 `core`/QCore 服务。P1 全面检查 DeepTutor 代码/配置，消除绕过 Student API 的 QCore 直连路径；`LEARNING_MATERIAL_DB_URL` 是现有 LML 读取链路所需，单独保留并核验，不能因移除 QCore 连接而误删。
2. **Runner 生命周期管理**：明确谁创建/管理/销毁 runner；采用 **per-user runner 优先**（当前用户规模小，不引入拥有 Docker 管理权的通用调度平台）；若确有必须的 task-scoped 方案，再单独论证控制组件。不得让 Runner 变成新的通用容器调度平台。
3. **可信用户身份传递**：DeepTutor 从已认证 Session 获取当前用户，服务端完成授权后传递 user_id/任务目录；Runner 只接受可信服务端请求；客户端直接提交 user_id 不被信任；未知用户/无效任务/未授权目录 fail-closed，不得降级到默认用户目录。
4. **完整公共 URL / Origin 审查**：除 `/qcore-assets/`、`/tsc/`、`/lesson/` 外，检查登录/登出/Session Cookie、WebSocket、SSE、CORS、CSRF、登录回调/重定向、Next 服务端生成的绝对 URL、`Host`/`X-Forwarded-Host`/`X-Forwarded-Proto` 代理头；确保动态外网端口变化不会破坏认证和请求来源校验。HTTPS/VPN 的 TLS 终止位置与代理信任配置在 P3 前确定。
5. **Runner 资源限制实测**：CPU、内存、PID、临时空间、超时、网络限制不仅写入 Compose，还要在 NAS 上通过运行时配置和实际使用情况验证；设置最大并发，避免 Office/代码任务占满 4 核 16GB 影响 PostgreSQL/DeepTutor。

### 13.2 P2/P3 追加验收条件

- **SQLite WAL**：停写 → WAL checkpoint → 确认无未合并 WAL → 复制数据库及关联文件 → NAS `integrity_check` → 对比关键业务记录；不得只复制 `.db` 忽略 `-wal`；覆盖 `chat_history.db`、`mastery.sqlite3` 及 Jojo 已有基线（834/86/80、mastery revision/state_sha）。
- **MinIO 元数据完整性**：除 bucket/对象数/大小/抽样 SHA256 外，核对 Content-Type、用户自定义 Metadata、Bucket Policy、Versioning、Lifecycle；优先 staging 用 `mc mirror` 演练并计时。
- **PostgreSQL 完整性**：除记录数外核对版本、Extensions（尤其 `pgvector`）、Schema、Index、FK/约束、Sequence 当前值、用户角色授权、编码/Collation；`material_kfc_link=8` 等 LML 表明确 `learning_materials` schema。
- **备份可靠性**：NAS 为 RAID5 且配置 UPS，已降低设备级风险，不做过高冗余设计；但核心数据（PostgreSQL dump、DeepTutor 用户/配置、必要 MinIO 元数据或对象）应有一份**异机/云同步备份**：
  - 放入 `/volume1/AITutor/BaiduSyncdisk/_aitutor_backups/`，由百度云自动同步；
  - 必须加密（备份内含用户数据/密钥），密钥不放入 BaiduSyncdisk；
  - ingest 扫描显式排除 `_aitutor_backups/`，避免误当源文件入库；
  - 明确备份内容、频率、保留份数、恢复步骤；BaiduSyncdisk 只保护原始源文件，不能替代 DeepTutor/QCore/MinIO 运行数据备份。

### 13.3 实施纪律

- 当前只做 P1：部署资产、镜像构建、必要代码适配、Runner 隔离/资源方案与真实测试；不迁移 NAS 数据、不停止 Windows 生产栈、不切换入口。
- P1 不把 Runner 做成通用容器调度平台；优先 per-user runner；不引入 Docker Socket 给 Runner。
- 后续以部署资产、镜像构建、代码适配、真实测试为主，不再扩写总体规划文档。
