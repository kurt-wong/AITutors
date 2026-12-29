# AITutors NAS 部署、数据结构与升级维护计划（修订版 v2）

- 日期：2026-12-18
- 状态：**调研完成，待 Owner 批准后实施**
- 目标：HP GEN8 NAS（`192.168.0.100`）；内网入口 `http://192.168.0.100:8686`；外网域名 `kurtcloud.cn`
- 本版重点修订：
  1. `BaiduSyncdisk` 是**实时更新、唯一权威的源文件库**；
  2. 明确区分“运行数据 / 备份 / 可重建派生数据 / 历史运行产物”；
  3. 取消“冷归档”这个容易混淆的词，给出直白的保留策略；
  4. 加入长期系统更新、升级、回滚与维护方式；
  5. 明确“源文件变化不会自动覆盖已发布题目/索引”的安全边界。

> 本计划只做规划，尚未在 NAS 上执行任何变更。

---

## 1. 先解释：源文件、运行数据、备份、派生数据

### 1.1 `BaiduSyncdisk` 是唯一权威源

`\\kurtcloud\AITutor\BaiduSyncdisk` 会实时更新，因此项目不能再保存一份“权威副本”：

- `BaiduSyncdisk` = **源文件唯一事实源**，以它为准；
- 项目中的 `Preprocessing/original` 等历史副本不能作为权威源；其中与 `BaiduSyncdisk` 不重复的独有文件按 4.3 节查重后单独保存到 NAS 归档区；
- 应用运行服务和入库程序对 `BaiduSyncdisk` **只读**；
- 所有从源文件派生的内容（OCR 文本、Markdown、页图、切题结果、向量索引等）必须可追溯到源文件的路径 + SHA256；
- 源文件变化时，用增量同步/新版本处理；不能直接修改源目录，也不能静默删除已发布的数据。

### 1.2 四类数据，避免再混淆

| 类别 | 含义 | 例子 | 是否需要迁移到 NAS 运行区 | 是否备份 |
|---|---|---|---|---|
| **A. 运行数据** | 系统正在读写、丢失会影响用户或业务的状态 | PostgreSQL 业务库、DeepTutor 用户/会话/工作区、配置和密钥、已发布的 LML 材料对象、TSC 缓存、检索索引、活跃资产 | **必须迁移** | **必须备份** |
| **B. 备份** | 平时不参与运行，只在升级/故障/误删时恢复用 | 数据库 dump、压缩包、旧版本 tar | 不当作业务数据运行 | 本身是备份 |
| **C. 可重建派生数据** | 可由权威源和代码重新生成的中间产物 | OCR 输出、Markdown、页图、切题 Manifest、派生检索索引、转换后的 DOCX/PDF 等 | **原则上不需要长期保留** | 可不备份，重建即可 |
| **D. 历史运行产物/测试产物** | 过去任务的中间结果或测试文件，不参与当前服务 | `Question Core/runs` 中的历史 run、`Knowledge Intelligence/tests`、pytest 缓存、`data_e2e` | **不进入运行区** | 如确有留档价值，单独备份一次 |

### 1.3 “冷归档”是什么意思，为什么本版不再用这个词

“冷归档”原本只是指：**把不再参与线上运行的数据放到一边长期保存，需要时再恢复**，类似把旧文件装箱收起来。它不是本项目必须使用的新系统或新架构。

之前把它写进计划，容易让人误解为“所有旧文件都要搬到 NAS”。结合你的说明，本版改为更清楚的规则：

- **需要长期保留的**：用户数据、配置/密钥、已发布业务数据、必要的运行备份；
- **不需要重复搬的**：
  - `Preprocessing/original`（140.45 GiB）——先与 `BaiduSyncdisk` 做内容哈希查重；重复的不迁移，**不重复的独有文件按原目录补入 `BaiduSyncdisk`，由百度云自动同步**；
  - `Question Core/runs`（24.03 GiB，654k 文件）——历史运行/测试产物，**不放进 NAS 在线运行区，也不因为部署重新跑切片入库**；已有入库结果以运行数据库和活跃资产的形式迁移；为保留溯源证据，另行做一次性审计归档（见 4.4）；
  - `Knowledge Intelligence/tests`（15.43 GiB）——明确测试数据；
  - `BaiduSyncdisk` 本身不需要复制到项目数据区；
- **旧 Windows 机器上的数据在验收切换前先不删除**，作为回滚和临时历史留底；是否做一次性压缩备份由你决定，不阻塞 NAS 上线。

### 1.4 2026-12-18 追加确认

1. `Preprocessing/original` 与 `BaiduSyncdisk` 做内容去重：重复的不迁移；仅把 `Preprocessing/original` 中 `BaiduSyncdisk` 没有的独有文件**直接补入 `BaiduSyncdisk` 对应目录**，由百度云自动同步；
2. `Question Core/runs` 不进入在线运行区；也不需要基于 `BaiduSyncdisk` 再重新执行一遍历史切片/入库流程。已发布的结果已经保存在 PostgreSQL、MinIO、活跃资产和 LML 数据中，部署时迁移这些运行数据即可；只有后续新增/变化的源文件进入增量入库；为满足溯源审计要求，在切换后把 `Question Core/runs` 做一次性压缩归档保存到 NAS `backups/audit/`；
3. 基础设施/服务密钥：PostgreSQL、MinIO、TSC service token、TSC signing secret 等重新生成；**模型 API Key / OCR Token 原样迁移**；
4. 外网实测：花生壳当前映射为 **`http://kurtcloud.cn:11051` → NAS 内网 8686**；`kurtcloud.cn:8686` 不通。外网端口是动态端口，因此部署不能把 11051 写死到镜像/配置中；应使用浏览器同源相对路径（见 3.3），端口变化时外部书签/链接更新即可，不需要重建应用。

---

## 2. 目标项目结构与 NAS 目录

### 2.1 逻辑分层

项目划分为五个职责清晰的部分：

```text
1. 源文件层
   BaiduSyncdisk/          实时更新；唯一权威源；所有程序只读

2. 派生层（可重建）
   derived/                 OCR、Markdown、页图、转换文件、Manifest、向量/检索派生缓存

3. 运行数据层
   data/                    数据库、MinIO 对象、DeepTutor 用户数据、TSC、Retrieval、活跃资产

4. 部署与配置层
   deploy/                  Dockerfile、Compose、nginx、supervisord、脚本、env（密钥不入库）

5. 备份与运维层
   backups/                 升级前/定期备份
   logs/                    日志
   work/ingest/             入库任务队列、状态、临时工作区
```

### 2.2 NAS 实际目录建议

```text
/volume1/AITutor/
├── BaiduSyncdisk/                     # 现有；实时源文件；容器只读挂载
├── deploy/
│   ├── docker-compose.yml
│   ├── Dockerfile.app
│   ├── supervisord.conf
│   ├── nginx/nginx.conf
│   ├── postgres-init/
│   ├── env/aitutor.env                # 实际密钥，权限 600
│   ├── images/                        # 镜像 tar / 版本包
│   └── scripts/                       # 构建、发布、备份、恢复脚本
├── data/
│   ├── postgres/                      # PostgreSQL 数据目录
│   ├── minio/                         # MinIO 数据（两个 bucket）
│   ├── deep-tutor/                    # DeepTutor/data（用户、会话、配置、工作区）
│   ├── workspace/                     # 内容工作区（app/runner 统一挂载为 /workspace）
│   ├── cli-apps/                      # CLI apps（runner 只读挂载）
│   ├── tsc/                           # Teaching Script Compiler/data
│   ├── retrieval-index/               # 活跃 rag.sqlite3 + manifest
│   ├── qcore-assets/                  # execution/allowlist + production/ocr
│   └── tmp/                           # SQLite/Docker 临时文件
├── derived/                           # 可重建；按源文件 SHA/版本分目录
│   └── library/                       # 后续 BaiduSyncdisk 导入产物
├── work/
│   └── ingest/                        # 增量扫描状态、任务队列、失败重试
├── backups/
│   ├── db/                            # 定时/升级前数据库备份
│   ├── data/                          # 配置与用户数据快照
│   ├── audit/                         # 可选：历史 Question Core/runs 等审计归档
│   └── manifest/                      # 备份清单与校验值
└── logs/
```

### 2.3 项目代码职责划分（仓库层）

| 目录 | 职责 | 是否进入运行镜像 |
|---|---|---|
| `DeepTutor/` | 学习应用前端、后端、用户/会话/工作区 | 是 |
| `Question Core/` | QCore Student API、题目契约/持久化/资产白名单 | 是（运行所需部分） |
| `Knowledge Intelligence/Retrieval/` | 统一检索服务与索引 | 是 |
| `Teaching Script Compiler/` | 讲题脚本/拍照检索/lesson access | 是 |
| `Interactive Lesson/` | 讲题播放器（构建为静态 `/lesson/`） | 是 |
| `Preprocessing/` | 试卷 OCR/切题/入库工具 | **否**（仅入库 worker 使用） |
| `Infrastructure/` | Windows 本地 nginx/PG/MinIO/Redis 参考 | 否（NAS 使用 `deploy/nas`） |
| `deploy/nas/` | NAS 部署、升级、备份、迁移脚本 | 否（构建/运维用） |

---

## 3. 推荐 NAS 部署架构

### 3.1 第一版：单应用容器 + 独立基础设施

```text
浏览器 / 花生壳
  http(s)://192.168.0.100:8686  (外网 kurtcloud.cn)
        │
        ▼
┌──────────────────────────────────────────────────────────┐
│ aitutor-app（只发布 8686；运行用户 1026:100 kurt:users） │
│                                                          │
│  nginx :8686                                             │
│   ├─ /                → Next.js :3782                    │
│   ├─ /qcore-assets/   → QCore asset :8812                │
│   ├─ /tsc/            → TSC :8820                         │
│   └─ /lesson/         → lesson-dist 静态文件              │
│                                                          │
│  Next.js :3782 → /api/*,/ws/* → DeepTutor :18010         │
│  DeepTutor :18010 → QCore :8811 / Retrieval :8810 / TSC  │
│  QCore :8811 → qcore_six_subject_accept_01               │
│  Retrieval :8810 → rag.sqlite3（只读）                     │
│  TSC :8820 → PostgreSQL + data/tsc                       │
│  asset :8812 → data/qcore-assets                         │
│  supervisord 管理以上进程                                 │
└──────────────────────────────────────────────────────────┘
        │ Docker 内部网络，不发布宿主端口
        ▼
┌──────────────┐   ┌──────────────┐
│ postgres     │   │ minio        │
│ :5432        │   │ :9000        │
└──────────────┘   └──────────────┘
        │
        └─ sandbox-runner :8900（独立容器，内部网络，不发布端口）
             模型生成的代码/执行/Office 工具在隔离容器中运行，
             只读 /workspace + 可写 /workspace/outputs，
             不接触 data/、账号、API Key、数据库配置
```

- 首版不启用 Redis：当前 DeepTutor `turn_coordination=memory`，单实例不需要；
- `sandbox-runner` 是 DeepTutor 的独立隔离执行容器：
  - 模型生成的 shell 命令、代码执行、部分 Office 工具由 runner 容器执行，而不是在主应用容器内执行；
  - runner 只挂载内容工作区（只读）和 `outputs/`（可写），**不挂载** `data/`、`data/system`、API Key、用户账号等敏感数据；
  - 通过 `DEEPTUTOR_SANDBOX_RUNNER_URL=http://sandbox-runner:8900` 在 Docker 内部调用，不发布端口；
  - **按 Owner 要求首版纳入 `sandbox-runner`，不省略**：使用 `DeepTutor/Dockerfile.runner` 构建同版本 runner 镜像 `aitutor-runner:<tag>`，在 compose 中增加 `sandbox-runner` 服务；设置 `DEEPTUTOR_SANDBOX_RUNNER_URL=http://sandbox-runner:8900`，并验证执行能力实际走 runner 而非主容器子进程；
  - 资源/安全建议：`mem_limit: 1g`、`pids_limit: 256`、`read_only: true`、`cap_drop: ALL`、`no-new-privileges`，只挂载工作区只读 + `outputs` 可写 + CLI apps 只读；app 容器依赖 runner healthy；
  - 工作区路径对齐：镜像统一使用 `/workspace` 挂载（现有 `DeepTutor/data/user/workspace` 迁移到独立 `data/workspace` 并同时挂给 app/runner），`DEEPTUTOR_WORKSPACE_ROOT=/workspace`、`DEEPTUTOR_WORKSPACE_ALLOWED_ROOTS=/workspace`；
  - 若不做路径对齐，runner 可能看不到 app 工作区文件，属于部署验收失败项；
- 后续如需拆分服务，保持数据目录和公共 URL 不变即可。

### 3.2 端口与路由

| 入口/路径 | 目标 | 说明 |
|---|---|---|
| `8686` | nginx | 唯一对外发布端口 |
| `/` | Next.js `127.0.0.1:3782` | 页面；Next 代理 `/api`、`/ws` 到 18010 |
| `/qcore-assets/` | QCore asset `127.0.0.1:8812` | allowlist 图片 |
| `/tsc/` | TSC `127.0.0.1:8820` | 讲题 API |
| `/lesson/` | `/app/lesson-dist/` | Interactive Lesson 静态播放器 |
| 内部 | 18010 / 3782 / 8810 / 8811 / 8812 / 8820 | 不发布宿主端口 |
| 基础设施 | 5432 / 9000 | Docker 内部网络，不发布宿主端口 |

### 3.3 浏览器公共地址

```text
NEXT_PUBLIC_QCORE_ASSET_BASE=/qcore-assets        # 构建时
NEXT_PUBLIC_TSC_BASE=/tsc                         # 构建/运行时
LESSON_BASE_URL=/lesson                           # Next 运行时（需改造为支持相对地址）
TSC_ASSET_BASE=/qcore-assets                      # TSC 生成同源相对资源 URL
```

使用同源相对地址的原因：花生壳免费版外网端口是动态端口，当前是 **`kurtcloud.cn:11051`**，以后可能变化；内网是 `192.168.0.100:8686`。如果构建/配置写死某个主机和端口，外网换端口后图片、TSC、Lesson 都会失效。采用相对地址后：

- 浏览器从哪个 origin 打开页面，`/qcore-assets/`、`/tsc/`、`/lesson/` 就自动走同一个 origin；
- 内网和外网、端口变化都不需要重新构建镜像；
- 需要确认/改造：
  1. `web/app/api/qcore-teach/bundle/route.ts`：`lesson_url` 不能依赖写死的绝对 `lessonBaseUrl`，应使用请求的 origin + `/lesson/`，或支持 `LESSON_BASE_URL=/lesson` 相对地址；
  2. `TSC` 生成的教学脚本资源 URL 使用相对 `/qcore-assets/...`；
  3. 如果某些场景必须使用绝对 URL，则通过独立配置项（如 `PUBLIC_ORIGIN`）在运行时注入，不放进镜像构建参数；
- 外网当前使用 HTTP `http://kurtcloud.cn:11051`；如以后改为 HTTPS，还需同步 `cookie_secure=true` 及相关认证/代理配置。

### 3.3.1 固定外网 80 端口（花生壳 → NAS 4998）的使用方案

当前花生壳实际配置（2026-12-18 截图确认）：

```text
映射协议  http
外网域名  kurtcloud.cn
外网端口  80（固定）
内网主机  192.168.0.100
内网端口  4998（当前为 DSM HTTP，DSM 会跳转 4999 HTTPS）
```

因此当前有两条外网路径：

- `http://kurtcloud.cn`（固定 80）→ NAS `4998` → 当前是 DSM；
- `http://kurtcloud.cn:11051`（花生壳动态端口）→ NAS `8686` → 当前是 AITutor 预留入口。

要把固定 80 用于 AITutor，有且只有两类干净做法：

| 方案 | 做法 | 优点 | 代价/注意 |
|---|---|---|---|
| **A（推荐，最简单）** | 在花生壳现有映射中，把**内网端口 4998 改为 8686**；外网仍固定 80 | `http://kurtcloud.cn` 直接到 AITutor 的内嵌 nginx；不需要额外 nginx；内网 DSM 仍用 `192.168.0.100:4998/4999` | 外网 `http://kurtcloud.cn` 不再进入 DSM；如仍需外网 DSM，需另建映射或路径分流；需确认花生壳允许修改内网端口且固定 80 保持绑定 |
| **B（保留 4998→DSM，加 nginx 反代）** | 先把 DSM 的 HTTP 端口从 4998 移走（例如改到一个空闲端口，需先在 DSM 确认），再让 AITutor 的 nginx 监听/发布 4998，反代到内部 8686；必要时用路径 `/dsm` 转发 DSM | 保留 4998 原有"NAS 入口"语义；可在 nginx 做路径分流 | 必须先腾出 4998；需要修改 DSM 端口；多一层配置；如果 DSM 外网入口仍需保留 80，会与 AITutor 冲突，只能选一个或按路径分流 |

**不能在 DSM 仍占用 4998 时再让另一个 nginx 绑定 4998**，端口会冲突。AITutor 镜像内已包含 nginx，方案 A/B 都不需要再部署第三套 nginx；方案 B 只是把入口发布到 4998。

安全提醒：当前花生壳映射协议是 HTTP；若把固定 80 直接用于外网，登录口令、Cookie、聊天内容会以明文经过公网。建议至少确认花生壳访问保护/验证；长期应使用 HTTPS 入口（或 VPN/受控通道）。如果暂时只能 HTTP，必须保持 `auth.enabled=true`，并复核 `/qcore-assets/`、`/tsc/`、`/lesson/` 等路由的外网访问边界。

### 3.4 认证与安全配置

- `auth.json` 的 `private_login_hosts` 增加：
  - `192.168.0.100`、`kurtcloud`、`kurtcloud.local`、`kurtcloud.cn`；
- HTTP 访问保持 `cookie_secure=false`；如果启用 HTTPS 则改为 `true`；
- 只发布 8686；数据库、MinIO、TSC、Retrieval、QCore API、资产服务都不暴露到 LAN/公网；
- 不把模型 API Key、OCR Token、数据库/对象存储密码写入镜像、Git 或日志；
- 保持 `auth.enabled=true`；外网访问必须经过认证；当前若仍用 HTTP+动态端口，建议至少确认花生壳访问限制/验证，长期建议升级为 HTTPS 入口或仅通过受控通道访问。

---

## 4. `BaiduSyncdisk` 实时更新下的数据规则

### 4.1 不变式

1. `BaiduSyncdisk` 只读；任何服务都不能修改、移动、删除其中文件；
2. 源文件以路径 + 文件内容 SHA256 作为识别依据；不把文件名或 mtime 当作唯一身份；
3. 派生数据按内容哈希/版本存放，源文件变化产生新版本，不覆盖旧版本证据；
4. 已发布到 Question Core / LML 并经过审核的内容，**不会因为源文件变化而自动改写或删除**；
5. 源文件删除/重命名只标记“源不可用/待复核”，由明确的人工/任务策略决定后续处理；
6. 扫描时跳过 `.downloading`、`desktop.ini`、缓存临时文件；损坏/正在同步的文件进入失败清单，不中断其他文件。

### 4.2 增量入库方式

- 独立 `ingest` 容器/任务（不在主应用容器内）只读挂载 `/mnt/BaiduSyncdisk:ro`；
- 维护源文件清单表：

  ```text
  source_path, size, mtime, sha256, kind, grade, year, subject,
  status, last_seen_at, derived_key
  ```

- 定时/手动扫描（不要求实时秒级；先按可接受频率，例如夜间或每 N 小时）：
  - 新增/改变的文件进入待处理队列；
  - 哈希未变则跳过；
  - `.downloading` 跳过并等下一轮；
  - 新版本写入 `derived/` 与 staging 数据，不直接修改线上已审核数据；
  - 处理结果经过 Content Audit/Admission 后，由明确流程发布。
- 试卷类 → Preprocessing/Manifest/Strict Adapter → 新的 staging/导入库；
- 教材/教辅/五三/知识清单 → LML → MinIO + `learning_materials` → Retrieval；
- `derived/` 是可重建缓存：丢失可由源文件重新生成；不需要和源目录一样永久备份；
- `data/minio` 中现有对象是当前线上材料/试卷的引用对象，仍属于**运行数据**，迁移时保留；未来可逐步让新派生对象按哈希存储并保留来源引用。

### 4.3 对“全部数据迁移”的修订

结合“源文件实时更新”，不搬运以下重复/派生内容：

- `Preprocessing/original` 140.45 GiB：先与 `BaiduSyncdisk` 做内容查重，**重复文件不迁移，独有文件直接补入 `BaiduSyncdisk` 对应目录**（见下）；
- `Question Core/runs` 24.03 GiB / 654k 文件：历史运行/测试产物，不是在线必需；**不进入在线运行区，也不因为部署重新跑历史切片/入库**；活跃资产单独迁移；溯源审计归档策略见 4.4；
- `Knowledge Intelligence/tests` 15.43 GiB：明确测试数据；
- `Preprocessing` 由 `BaiduSyncdisk` 可重新生成的 OCR/Markdown/切题中间产物：默认不搬；如有经人工确认、无法重建的特殊产物，单独列清单再决定；
- 旧 Windows 盘暂时保留作为回滚与历史留底；验收稳定后再决定是否做一次性压缩备份或清理。

仍然必须迁移的是第 5 节列出的运行数据。

#### `Preprocessing/original` 对 `BaiduSyncdisk` 去重方案

1. 分别生成两边文件清单：相对路径、大小、修改时间、内容 SHA256；
2. 先按大小+哈希建立索引；**以 SHA256 相同判定内容重复**，不要求文件名/目录一致；
3. 已存在于 `BaiduSyncdisk` 的重复文件：不迁移（`BaiduSyncdisk` 继续作为权威源）；
4. 仅在 `Preprocessing/original` 中存在、且 `BaiduSyncdisk` 没有的独有文件：
   - 按原相对路径**直接补入 NAS `/volume1/AITutor/BaiduSyncdisk/` 对应目录**，由百度云自动同步；
   - 复制时先写临时文件、校验 SHA256 后再原子改名；目标路径不存在才写入；
   - 如果目标路径已存在但内容不同：**不覆盖**，放入 `BaiduSyncdisk/_incoming_conflicts/<date>/` 或同级冲突文件，并记录待人工确认；
   - 同步生成 `manifest.jsonl`（源相对路径、目标路径、大小、SHA256、与 BaiduSyncdisk 比对结果、迁移时间）；
   - 不修改/不删除任何已存在的 `BaiduSyncdisk` 文件；由百度云负责同步到云端；
5. 输出统计：本地文件数、重复数、独有数、独有总大小、哈希失败/读取失败清单；
6. 该查重可以放在首版部署后独立执行（267 GB 左右读取与哈希需要时间），不阻塞运行服务迁移；执行时避开正在被入库扫描的时段，复制完成后等待百度云同步并再次校验。

#### `Question Core/runs` 与“是否需要重新切片入库”

- **明确不需要重新执行历史切片/入库流程**：
  - 已经验收并发布的题目在 `qcore_six_subject_accept_01` 数据库；
  - 已发布的 LML 材料在 `qcore_dev_test` + MinIO；
  - 题目图片在活跃资产目录；
  - 题目/材料与来源定位信息已在数据库中；
- `Question Core/runs` 中的历史 run 是过程产物，迁移这些文件既不会提高线上结果，也不会自动更新数据库；重新基于源 PDF 再跑一遍全量切片反而会带来重新 OCR/LLM 成本、时间和结果漂移风险；
- 但**溯源审计**有独立价值：
  - 在线页面回答“这道题来自哪一页/哪个版本”时，主要依赖 PostgreSQL 中的 `qcore_evidence_records`、`qcore_asset_refs`、revision/state history，以及活跃资产和 MinIO 原件；
  - `Question Core/runs` 中的 OCR/Markdown、Manifest、Content Audit、导入记录等可作为离线审计证据（核对当时如何识别、切题、准入和发布）；
  - 这些文件不应被公开服务直接访问，也不需要被在线加载；但不应在未经确认时删除。
- 因此建议：
  1. 迁移现有已发布结果（运行数据库 + 活跃资产 + MinIO + 检索/TSC 运行数据）；
  2. `Question Core/runs` 不进入 NAS 在线运行区、不挂载给应用；
  3. 首版验收后，做一次**审计归档**：将 `Question Core/runs` 打包压缩（可按日期/项目，建议整体或至少保留所有已发布题目/版本对应的 run）保存到 `backups/audit/question-core-runs-<date>.tar.zst`（或等价压缩包），记录 SHA256 和清单；如空间/时间有限，至少保留所有与线上已发布 revision 有关联的 run；
  4. 旧 Windows 磁盘保留至验收稳定，作为回滚/历史留底；
  5. 后续仅对新/变化的 `BaiduSyncdisk` 文件做增量入库，不自动重跑历史 run；
  6. 无需为了部署把 `Question Core/runs` 恢复到 NAS 数据库或重新入库。

### 4.4 溯源审计保留原则

| 需要在线/运行 | 需要备份/审计留存 | 不要求在线或长期保留 |
|---|---|---|
| PostgreSQL 题目/版本/证据记录、asset refs、state history | `Question Core/runs` 中与已发布题目/版本对应的 OCR、Manifest、Content Audit、导入记录（压缩归档） | `Knowledge Intelligence/tests`、pytest 临时、`data_e2e` |
| 活跃 QCore 资产 allowlist + production/ocr | 历史 PostgreSQL 库 dump（如需） | 文档转换临时文件、重复源文件副本 |
| MinIO 中现有材料/试卷对象 | `Preprocessing/original` 中与 BaiduSyncdisk 去重后的独有文件（补入 BaiduSyncdisk） | `Preprocessing` 可重建的派生缓存 |
| DeepTutor 用户/会话/工作区/账号/配置 | `TSC/data`、Retrieval index、配置文件升级前快照 | 旧版本镜像之外可重建的构建缓存 |

> 结论：`Question Core/runs` **不作为在线运行数据迁移**，但如有溯源/审计要求，应在 NAS 的 `backups/audit/` 中保留一份压缩归档，并与数据库中的 revision/evidence 记录可对应；不需要重跑切片入库。

---

## 5. 需要迁移的运行数据（切换前完成）

| 数据 | 当前规模 | 迁移到 NAS | 迁移后用途 |
|---|---:|---|---|
| PostgreSQL `qcore_six_subject_accept_01` | 3,776 MB；228,506 题、246,164 revisions、614,311 evidence、paper 2 行 | `data/postgres` | QCore Student API、练习、QCore 资产 |
| PostgreSQL `qcore_dev_test` | 55 MB；159 材料、12,973 单元、19,225 chunks、31 OCR run | `data/postgres` | DeepTutor LML 与检索 |
| MinIO buckets | 8.2 GB：`aitutors-learning-materials`、`aitutors-papers` | `data/minio` | 现有材料 PDF、试卷对象引用 |
| `DeepTutor/data` | 0.77 GiB；chat/session、workspaces、users、system、settings | `data/deep-tutor` → `/app/DeepTutor/data` | 用户数据、账号、配置、模型目录 |
| `DeepTutor/data/user/workspace` | 内容工作区（当前较小） | 迁入 `data/workspace` → app/runner 统一 `/workspace` | 工作区内容、runner 共享读写边界 |
| `DeepTutor/data/cli-apps`（如存在） | CLI apps 数据 | `data/cli-apps` → runner 只读 `/app/data/cli-apps` | 已安装 CLI 应用 |
| Retrieval 活跃索引 | `rag.sqlite3` 约 742 MB + manifest | `data/retrieval-index` → 只读挂载 | 在线检索 |
| TSC data | 0.10 GB；qcore/scripts/photo | `data/tsc` → `/app/data/tsc` | 讲题缓存/照片检索 |
| QCore 活跃资产 | `execution/asset_allowlist_175.json` + `production/ocr` 3,614 文件 / 0.08 GiB | `data/qcore-assets` → 只读挂载 | 题目图片 |
| 配置与密钥 | `DeepTutor/data/user/settings/*`、TSC env、MinIO/DB 凭据、模型 API Key、OCR Token | `data/deep-tutor` + `deploy/env/aitutor.env` | 保持登录、模型、OCR 能力 |

### 5.1 其他 PostgreSQL 库怎么处理

当前还检测到多个历史/验证库，例如：

- `qcore_exact_restore_check_20261211`、`qcore_upgrade_restore_check_20261210`、`qcore_relation_restore_check_20261211`（各约 3.7 GB）
- `qcore_g10_pilot_01`（约 690 MB）及多个较小的 pilot/repair/test 库

处理原则：

- **`qcore_dev_test` 必须迁移**（它是 LML 运行时库，不是测试库）；
- 上述历史/验证库不放进 NAS 线上 PostgreSQL；如在清理旧 Windows 前需要留档，做一次 `pg_dump` 到 `backups/db/historical/` 即可，不恢复为在线库；
- 明确测试库不迁移；
- 所有删除/不迁移决定以最终数据库清单核对后为准，Windows 旧库在验收前不删。

---

## 6. 迁移与切换步骤

### 6.1 阶段 0：确认与准备（不动生产）

1. 确认外网入口：当前花生壳为动态端口 `http://kurtcloud.cn:11051` → NAS 8686；确认该端口是否会在重连后变化，以及是否启用 HTTPS；应用公共资源使用同源相对路径，不依赖该端口写死；
2. 确认是否保留历史库/旧 Windows 数据备份及保留期限；
3. 确认切换窗口（预计 30–90 分钟，视 8.2 GB MinIO 与数据库复制速度）；
4. 准备 NAS 目录、Compose、env、镜像；镜像在 PC 构建并传输，不在 NAS 上构建；
5. 准备备份/校验/恢复脚本。

### 6.2 阶段 1：NAS 基础设施准备

1. 创建 `/volume1/AITutor/deploy`、`data`、`derived`、`work`、`backups`、`logs`；
2. 启动 `postgres`（16.15）与 `minio`（固定版本；镜像由 PC 传输，NAS 拉 quay 会 unauthorized）；
3. 初始化 `qcore_app` 角色与两个 runtime DB；env 文件权限 600；
4. 验证端口只有未来 8686 对 LAN 开放。

### 6.3 阶段 2：最终备份与热数据迁移

1. 公告维护窗口；停止 Windows 旧栈所有写入进程（DeepTutor backend/frontend、QCore、Retrieval、TSC、asset、Lesson）；停止旧 MinIO；保留旧 PostgreSQL 仅用于导出；
2. 导出活跃库 `qcore_six_subject_accept_01`、`qcore_dev_test`（`pg_dump -Fc`）；如需留档历史库，一并导出到 `backups/db/historical/`；
3. 复制 `DeepTutor/data`、`TSC/data`、活跃 Retrieval 索引、活跃 QCore 资产；
4. 停止后复制 MinIO 8.2 GB（`aitutors-learning-materials`、`aitutors-papers`）；
5. 记录所有备份的大小、文件数、SHA256；
6. 在 NAS 恢复两个 DB，核对计数：
   - `qcore_questions=228506`、`qcore_revisions=246164`、`qcore_asset_refs=56276`、`qcore_evidence_records=614311`、`qcore_state_history=750831`；
   - LML：`material=159`、`material_unit=12973`、`material_chunk=19225`、`material_ocr_run=31`；
7. 校验 SQLite `PRAGMA integrity_check`、MinIO 对象数量/抽样哈希、allowlist 资产文件存在。

### 6.4 阶段 3：配置与启动

1. 在 NAS 副本修改 `auth.json` 的 `private_login_hosts`；保持 `auth.enabled=true`；
2. 检查 `system.json`（backend_port=18010、frontend_port=3782、next_public_api_base 为空）；
3. `TSC` 使用 NAS 环境变量：`TSC_DATA_DIR=/app/data/tsc`、`TSC_ASSET_BASE=/qcore-assets`（同源相对路径）、`TSC_QCORE_ROOT=/app/Question Core`；
4. **已决定**：保留模型 API Key 与 OCR Token 原值；PostgreSQL/MinIO/TSC service token/TSC signing secret 重新生成并写入 NAS env；容器用户 `1026:100`；
5. 加载 `aitutor-nas:<tag>` 与 `aitutor-runner:<tag>` 镜像，启动 app 与 sandbox-runner；检查：
   - `docker compose ps` healthy（含 sandbox-runner）；
   - `http://127.0.0.1:18010/health/ready` 200；`http://127.0.0.1:8686/api/health` 200；
   - 日志无权限、路径、SQLite、数据库错误；
   - 宿主只监听 8686，不暴露内部端口。

### 6.5 阶段 4：验收、切换、留回滚

1. 在另一台 LAN 设备访问 `http://192.168.0.100:8686`，执行第 8 节验收；
2. 外网验证当前动态入口 `http://kurtcloud.cn:11051`（或后续稳定/HTTPS 入口）；必须在浏览器 Network 中确认 `/qcore-assets/`、`/tsc/`、`/lesson/` 仍为当前 origin 的相对路径，没有写死内网 IP/端口；
3. 验收通过后，用户改用 8686；Windows 旧栈保持停止、数据保留，至少观察 7–14 天；
4. 清理临时 `/etc/sudoers.d/aitutor-docker`；保留 SSH key 访问方式由 Owner 决定；
5. 建立 NAS 定时备份与监控。

### 6.6 回滚

- 任何切换失败：停止 NAS app，确认 NAS 不写库；恢复旧 Windows 栈与 8668 入口；
- 旧 Windows 数据、旧镜像、迁移前 dump/备份至少保留到验收稳定；
- 禁止 Windows 与 NAS 同时写入同一业务库。

### 6.7 `Preprocessing/original` 独有文件查重与迁移（可后置）

- 该步骤不阻塞首版上线；在部署验收后或维护之外执行；
- 用 SHA256 对比本地 `Preprocessing/original` 与 NAS `BaiduSyncdisk`：
  - 重复文件不迁移；
  - 仅本地存在、NAS 没有的独有文件**直接补入 `/volume1/AITutor/BaiduSyncdisk/` 对应相对路径目录**，由百度云自动同步；
  - 写入前用临时文件 + SHA256 校验后原子改名；目标已存在且内容不同则不覆盖，写入冲突清单/冲突目录待人工确认；
  - 生成 `manifest.jsonl` 与统计报告；
  - 这是额外的一次性源文件补全任务，不是应用/入库 worker 的常规写路径；执行期间避免与入库扫描并发，完成后等待百度云同步并抽查校验；
- 若本地源文件集合已由 `BaiduSyncdisk` 完整覆盖（核对结果为 0 个独有文件），则无需迁移任何 `Preprocessing/original` 文件；
- 旧 Windows 文件仍保留到验收稳定，再按结果处理。

---

## 7. BaiduSyncdisk 全量导入计划（首版成功后另行启动）

1. **只读挂载**：`/volume1/AITutor/BaiduSyncdisk:/mnt/BaiduSyncdisk:ro` 仅挂给 ingest worker；
2. **清单扫描**：76,814 文件 / 127.09 GB（PDF 45,716、DOCX 30,841、DOC 206 及临时/压缩文件）；记录路径、大小、mtime、SHA256、年级/年份/学科线索；
3. **过滤**：跳过 `.downloading`、`desktop.ini`、缓存图片等；zip 单独解包到临时区；
4. **格式处理**：
   - PDF 保留原件；文本层可提取者优先直接解析，扫描件走 OCR；
   - DOCX 文本/结构抽取；DOC 使用 Linux LibreOffice headless 转换；
   - 转换结果写入 `derived/`，不写 `BaiduSyncdisk`；
5. **分流**：
   - 试卷 → Preprocessing/Manifest/Strict Adapter → 新 staging 导入库（不直接覆盖现有 `qcore_six_subject_accept_01`）；
   - 教材/教辅/五三/清单 → LML → MinIO + `learning_materials` → Retrieval；
6. **试点**：先取 100–300 份或一个年级/学科完整范围，核对题干/选项/答案/解析/图片/来源页及 citation；记录 OCR Token 消耗、耗时、存储增长；
7. **全量分批**：通过试点后再分批，支持断点续跑、幂等、失败重试、限速；每批核对数量和抽样 SHA；
8. **源文件更新处理**：后续增量扫描只处理新增/变化文件；已发布版本不自动改动；源删除只标记，待明确审核；
9. **前置代码改造**：现有 `Preprocessing/exam_import` 硬编码 `D:\Project\AITutors`、`Preprocessing/original/高一` 和 PowerShell 读取 OCR Token；`material_ingest.py` 使用 `win_ocr_pages.ps1`。必须先做 Linux/参数化，不能在 NAS 上直接运行旧脚本。

---

## 8. 系统更新与升级方式（长期维护）

### 8.1 原则

1. **代码、镜像、数据、配置分离**：应用升级换镜像；数据不放进镜像；密钥不提交 Git；
2. **固定版本**：镜像标签使用日期/版本（如 `aitutor-nas:20261218-1`），不使用漂浮 `latest`；PostgreSQL/MinIO 固定版本；
3. **所有变更走版本化脚本**：升级前备份，升级后健康检查和冒烟测试；失败可回滚上一镜像/备份；
4. **不手工进容器改文件**：容器内临时修改不持久，也不可复现；
5. **源文件更新与应用升级解耦**：BaiduSyncdisk 扫描与入库 worker 独立运行；应用升级不自动触发全量重导入；
6. **数据格式变更必须有迁移脚本**：数据库 schema/索引/derived 格式升级先在 staging 验证，再上线；
7. **回滚总是保留上一版本**：至少保留上一个稳定镜像 tag、升级前 DB dump 和数据快照。

### 8.2 目录与版本管理

- 仓库提交部署文件到 `deploy/nas/`；每次发布固定源码 commit/tag；
- NAS 上不放源码 `node_modules`/`.venv`；只放部署脚本、env、镜像 tar、数据；
- 构建（PC/CI）：

  ```text
  代码 commit/tag → 前端构建 → Lesson 构建 → 准备 secret-free 上下文
  → docker build linux/amd64（aitutor-nas:<tag> 与 aitutor-runner:<tag>）
  → 保存 tar/推送本地 registry
  → NAS docker load → 更新 compose 中 AITUTOR_IMAGE / AITUTOR_RUNNER_IMAGE → 启动
  ```

- 构建上下文必须排除：`data/`、`.env*`、`model_catalog.json`、`runs/`、`tests/`、`.venv`、`node_modules`、缓存及 `BaiduSyncdisk`。

### 8.3 一次发布的推荐流程

```text
1. 阅读发布说明，确认无破坏性数据变更；在 staging 验证（如涉及 DB/索引）
2. 在 NAS 做升级前备份：pg_dump 两个 runtime DB、tar 用户数据、保存当前 env 与镜像 tag
3. 在 PC 构建新镜像（app + sandbox-runner），传到 NAS deploy/images/，docker load
4. 修改 deploy/env/aitutor.env 的 AITUTOR_IMAGE / AITUTOR_RUNNER_IMAGE（只在需要时改配置）
5. docker compose ... up -d aitutor sandbox-runner（PostgreSQL/MinIO 数据卷不动）
6. 观察 docker compose ps、容器日志、http://127.0.0.1:18010/health/ready、/api/health
7. 跑冒烟测试：登录、Chat、QCore 题目/图片、Retrieval、TSC、Lesson、上传，以及一次 runner 隔离执行测试
8. 保留上一版镜像和本次备份，至少保留 2 个稳定版本
9. 失败时：切回上一 AITUTOR_IMAGE，必要时恢复升级前 DB/data 备份
```

若变更涉及数据库 schema：必须在独立 staging 库执行迁移脚本、核对行数与关键查询，确认后再在维护窗口执行正式升级；禁止无备份直接升级。

### 8.4 配置与密钥更新

- 修改 env：编辑 `/volume1/AITutor/deploy/env/aitutor.env`（权限 600）→ `docker compose ... up -d aitutor` 重建容器；
- 修改 DeepTutor settings（auth 主机、模型等）：修改 `data/deep-tutor/data/user/settings/*.json` → 重启 aitutor；变更 auth/模型后执行登录和模型冒烟；
- 已确定的密钥策略：**模型 API Key / OCR Token 原样迁移；PostgreSQL/MinIO/TSC service token/TSC signing secret 在 NAS 重新生成**；
- 后续轮换（模型 Key、OCR Token、DB/MinIO 密码）：先备份，再更新 env/settings，滚动重启，验证；旧密钥在回滚窗口内保留；
- 不重建镜像也能改配置；涉及前端 `NEXT_PUBLIC_*` 公共路径的变更必须重新构建镜像。

### 8.5 备份与恢复

| 对象 | 频率/时机 | 方式 | 保留 |
|---|---|---|---|
| PostgreSQL 两个 runtime DB | 每日 + 升级前 | `pg_dump -Fc` | 7 日每日 + 升级前快照 |
| `DeepTutor/data`、`data/workspace`、`TSC/data` | 每日/升级前 | tar/rsync（停写或一致性快照） | 7 日 + 升级前 |
| MinIO 两个 bucket | 每周/升级前 | volume/对象镜像 | 至少保留 4 周 |
| 配置与 env | 每次变更前 | 加密/权限 600 保存 | 最近 10 个版本 |
| 派生 `derived/` | 不强制备份 | 可由源重建 | 不需要长期 |
| 历史 Windows 旧数据 | 切换前 | 旧盘保留 + 可选一次性压缩备份 | 验收稳定后再决定 |

备份必须做一次**恢复演练**；备份文件在 `backups/manifest/` 记录时间、大小、SHA256、恢复命令。由 DSM Task Scheduler 或独立 backup 容器执行，不能只依赖人工。

### 8.6 监控与日志

- Docker 日志 `json-file` 限制 `max-size: 10m, max-file: 3`；
- 定期检查 `/api/health`、`/health/ready`、`docker compose ps`、磁盘剩余、PostgreSQL/MinIO 健康；
- 8686 入口和登录可用性检查；
- 告警/日志位置：NAS `logs/` + Docker logs；出现权限/磁盘/SQLite 错误立即停止发布。

---

## 9. 验收清单

### 9.1 基础设施

- [ ] 只发布 8686；内部端口未暴露；
- [ ] PostgreSQL/MinIO/app/sandbox-runner healthy；`/health/ready`、`/api/health` 200；
- [ ] WebSocket `/ws`、SSE `/api/calendar/stream` 正常；
- [ ] 容器/Compose 重启与 NAS 重启后数据保持；
- [ ] 一次代码/Office 执行实际经由 `sandbox-runner` 完成，且 runner 看不到账号/API Key/数据库数据；
- [ ] 升级/回滚流程演练一次。

### 9.2 业务与数据

- [ ] 登录 Admin/Jojo；浏览器无 `127.0.0.1` 请求；
- [ ] Chat 流式正常；DeepSeek Flash 不生成冗长 COT；
- [ ] QCore 题目计数、练习、资产图片（`/qcore-assets/`）正常；
- [ ] LML 159 份材料、19,225 chunks、Retrieval 引用正常；
- [ ] TSC 文本/拍照/lesson access 与 `/lesson/` iframe 正常；
- [ ] MinIO 两个 bucket 对象可读；Paper Library 正常；
- [ ] 上传、附件、workspace、账号登录保持；
- [ ] SQLite/索引完整性检查通过；关键备份可恢复；
- [ ] `BaiduSyncdisk` 只读挂载，无任何写入；
- [ ] `Question Core/runs` 审计归档已生成并可校验（不挂载给在线应用）；
- [ ] 后续入库增加/修改源文件后，旧发布数据未被无审核覆盖。

---

## 10. 阶段与待确认事项

### 10.1 阶段估算

| 阶段 | 内容 | 预计 |
|---|---|---:|
| P0 | 确认外网映射、切换窗口（密钥策略已确定） | 0.5 天 |
| P1 | 编写部署/升级脚本、公共 URL 改造、PC 构建 app + runner 镜像 | 1 天 |
| P2 | NAS 目录/基础设施/热数据 staging 验证 | 0.5 天 |
| P3 | 停 Windows、最终迁移、验收切换 | 0.5–1 天 |
| P4 | 备份/恢复演练、监控配置；`Preprocessing/original` 去重并补入 BaiduSyncdisk；`Question Core/runs` 审计归档（可后置） | 0.5 天以上 |
| P5 | BaiduSyncdisk 清单与试点（另行排期） | 试点 1–2 天 |

### 10.2 需 Owner 确认

1. 外网入口请确认方案 A/B：
   - 当前 `http://kurtcloud.cn` 固定 80 → NAS 4998（DSM）；`kurtcloud.cn:11051` 动态端口 → NAS 8686（实测可用）；
   - 方案 A：花生壳映射内网端口 4998 → 8686，固定 `http://kurtcloud.cn` 给 AITutor，最简单；
   - 方案 B：保留 4998 给 DSM，先把 DSM HTTP 移走，再用 AITutor nginx 监听 4998；
   - 应用配置使用同源相对地址，不把 11051/80 写死；
2. 是否保留历史 PostgreSQL 库/旧 Windows 机器作为多长期限的回滚/历史数据（本版推荐：不搬到运行区，旧 Windows 保留至验收稳定）；
3. `Preprocessing/original` 按去重结果把独有文件补入 `BaiduSyncdisk`（重复不迁移）；`Question Core/runs` 不进入在线运行区、不重新跑历史切片，但会另做审计归档；
4. 切换窗口（预计停机 30–90 分钟）；
5. sandbox-runner 已确定为**首版纳入**（见 3.1）；确认是否接受额外约 1 GB 内存占用和镜像构建传输成本；
6. 密钥策略已确定：PostgreSQL/MinIO/TSC service/signing secret 新生成；模型 API Key / OCR Token 原样迁移；
7. TSC 拍照 OCR 的代理/API 可达性确认；
8. BaiduSyncdisk 增量扫描频率与试点范围（部署成功后再定）。
