# AITUTORS-DEEPTUTOR-SQLITE-RELIABILITY-AND-DATA-AUTHORITY-01 — T1a 交付

> 日期：2026-12-12
> 阶段：**T0 + T1a 完成，等待 Owner 验收**（T1b / T2 / T3 / T4 未开始）
> 执行方：DSH　独立复核：MIMO（只读）　最终裁决：Owner
> 基线：DeepTutor HEAD `7dab9a07a`（branch `aitutor/deeptutor-integration`），Root HEAD `abe9fbc2f`
> 本阶段未 commit、未 push。

## 1. 结论速览

| 项 | 结果 |
|---|---|
| T0 紧急备份 | **PASS** — 37 个 SQLite 库，217.9 MB，外部目录，逐库 `quick_check` + `integrity_check` + 计数一致 + 独立恢复演练 |
| T1a 索引修复 | **PASS** — 4 个真实库修复前计划均含 `USE TEMP B-TREE`，修复后均走 `idx_messages_session_id`，无 TEMP B-TREE，消息数与顺序不变 |
| EQP 契约测试 | **PASS** — 生产规模 seed；含"删索引会复现"的对照用例，证明断言非空转 |
| 临时目录主备 | **PASS** — 主 `DeepTutor\runs\sqlite-temp`，备 `D:\AITutors-runtime\sqlite-temp`（项目树外） |
| 故障注入 | **PASS 4/4** — 主可用 / 主被占→切备 / 主备全废→退出码 1 / 主删除→自动重建 |
| 启动 fail-fast | **PASS** — 主备全废时 lifespan 抛 `SQLiteTempUnavailable`，服务不启动 |
| 执行前状态 | 后端 18010 / 前端 3782 在我开始时**已不在运行**（仅 docker 8668 在）。本阶段只做修复与验证，未重启服务 |

## 2. 根因与修复

### 2.1 根因（已闭环）

`GET /api/sessions/{id}` 的查询计划含 `USE TEMP B-TREE FOR ORDER BY`。该语句需要 SQLite 临时文件；进程临时目录不可写时，SQLite 报 `unable to open database file`——**数据库本身完好**。2026-12-12 事故即此。

计划为何需要排序：现有 `idx_messages_session_created(session_id, created_at, id)` 与 `idx_messages_parent(session_id, parent_message_id)` 都无法满足 `ORDER BY m.id`，优化器（且全库无 `sqlite_stat1`，从未 ANALYZE）选了后者，只能临时 B 树排序。

### 2.2 修复

| 改动 | 文件 |
|---|---|
| 新增 `idx_messages_session_id ON messages(session_id, id)`（`CREATE INDEX IF NOT EXISTS`，随 `_initialize()` 在每次 store 构造时幂等执行） | `deeptutor/services/session/sqlite_store.py` |
| `_initialize()` 末尾 `PRAGMA optimize`（统计信息不再长期缺失；失败不致命） | 同上 |
| 把会话消息 SQL 提取为 `MESSAGES_FOR_SESSION_SQL`，使契约测试与生产语句同源 | 同上 |
| 新增 `deeptutor/services/sqlite_runtime.py`：主/备临时目录、目录探针（建/写/读/删）、强制临时排序能力验证、`PRAGMA temp_store_directory` 一次设置、fail-fast | 新文件 |
| lifespan 最前面执行 `startup_ensure()`（在任何 DB 打开之前） | `deeptutor/api/main.py` |
| 启动脚本：主备目录 + 预检 + 按实际 active 目录导出 `TMP/TEMP/SQLITE_TMPDIR`；预检失败 `exit 1` | `Infrastructure/scripts/start-aitutors-lan.ps1` |
| `start_backend.bat` 同样固定临时目录并预检 | `DeepTutor/scripts/start_backend.bat` |

## 3. 证据

### 3.1 T0 备份（`D:\AITutors-backups\deeptutor\sqlite-reliability-20261212\`）

- `manifest.json`（备份时）、`manifest_final.json`（外部目录复验后）、`t0_report.md`
- 37 个库：`chat_history` 6、`mastery` 5、其他 26；含 `data_e2e`（75.6 MB，此前未纳入盘点）
- 每个库：源 SHA256、大小、`quick_check`、`integrity_check`、`sessions/messages/turns/turn_events/mastery_paths` 计数、代表会话读取、以及"备份 → 独立文件"的恢复验证
- 备份文件已 `journal_mode=DELETE` 归一化，单文件自包含（备份目标曾继承 WAL，留有 `-wal/-shm`，已 checkpoint 并清除）
- 说明：本机子进程只能**读**项目树外、不能写，因此备份先生成到工作区暂存，再由 shell 搬到外部目录，并在外部目录重新逐库复验（`manifest_final.json` 的 `RESULT: PASS`）

### 3.2 真实库查询计划（`Question Core\runs\t1a_index_evidence\index_evidence.json`）

| 库 | 修复前 | 修复后 |
|---|---|---|
| root_scope (`data\user`) | TEMP B-TREE | `SEARCH m USING INDEX idx_messages_session_id`，无 TEMP B-TREE，msgs=2 |
| account_scope (Jojo) | TEMP B-TREE | 同上，msgs=8 |
| workspace_scope (嵌套 home) | TEMP B-TREE | 同上，msgs=2 |
| test_e2e (`data_e2e`) | TEMP B-TREE | 同上，msgs=2 |

四库均：`read_ok=True`、`ids_sorted=True`、计数前后一致。索引通过**官方 `SQLiteSessionStore` 初始化路径**创建，不是手工 DDL。`data\backups\**` 归档库刻意不动。

### 3.3 临时目录与故障注入

- `deeptutor.services.sqlite_runtime check`：主目录创建成功、探针 write/read/delete 全真、`temp_btree_exercised=true`（强制排序确实需要临时 B 树）、`pragma_set=true`
- `Question Core\runs\t1a_fault_injection\fault_injection.json`：4/4 PASS
- `startup_fail_fast.json`：`raised=true, started=false`
- 故障模拟不使用 ACL 修改：用"在目录位置放普通文件"让文件系统拒绝，效果等价且不留副作用

### 3.4 测试

| 测试 | 结果 |
|---|---|
| `tests/services/test_sqlite_session_query_plan.py`（新，3） | 3 passed（含"删索引复现 TEMP B-TREE"对照） |
| `tests/services/test_sqlite_runtime.py`（新，11） | 11 passed |
| `tests/services/session/test_sqlite_store.py` + 两个新文件 | 66 passed, 1 failed（见 §5.1） |
| `tests/services/session/` 全量 | **600 passed, 3 failed, 3 skipped**（3 failed 分类见 §5） |

运行规模：Python 3.12 / SQLite 3.45.3；契约测试 seed 20 会话 × 100 消息 × 40 turns。

### 3.5 启动入口一致性

| 入口 | 状态 |
|---|---|
| `Infrastructure/scripts/start-aitutors-lan.ps1` | 已接线：主备候选 → `sqlite_runtime ensure` 预检 → 失败 `exit 1` → 导出 active 目录 |
| `DeepTutor/scripts/start_backend.bat` | 已接线：固定目录 + `ensure` 预检 + 失败退出 |
| 首次启动预检本身 | **未在本阶段实跑**（脚本会拉起服务）；预检逻辑由 `sqlite_runtime ensure` 的等价 CLI 运行验证 |

`start-aitutors-runtime.ps1` 在仓库中不存在（任务书提到它，实测缺失），实际入口只有上面两个。

## 4. 修改清单

**DeepTutor（子模块）**

- `M deeptutor/api/main.py`
- `M deeptutor/services/session/sqlite_store.py`
- `M scripts/start_backend.bat`
- `A deeptutor/services/sqlite_runtime.py`
- `A tests/services/test_sqlite_runtime.py`
- `A tests/services/test_sqlite_session_query_plan.py`

**Root**

- `M Infrastructure/scripts/start-aitutors-lan.ps1`

未触碰：`tests/multi_user/*`、`tests/services/test_mimo_voice.py`、`web/**`、`deeptutor/services/voice/**`、`deeptutor/api/routers/{auth,capabilities}.py`、`deeptutor/multi_user/model_access.py`、`deeptutor/services/config/provider_runtime.py` —— 这些是既有 dirty，保持原样。

## 5. 已知失败（保留原始证据，未改断言）

### 5.1 `test_sqlite_store_migrates_legacy_chat_history_db`（Windows 专属，前置）

- 现象：`assert not legacy_db.exists()` 失败。
- 原因：测试用 `with sqlite3.connect(legacy_db) as conn:` —— 该上下文只提交事务、**不关闭连接**；Windows 上打开句柄的文件不能被 `os.replace` 改名。
- 证明：同一目录下 `os.replace` 对打开句柄的文件报 `[WinError 32]`，关闭后立即成功。产品代码 `_migrate_legacy_db` 本就 `except OSError: pass`（设计为"搬不动就留在原地"），本 diff 未触碰该函数。
- 结论：**POSIX 才能通过的测试，Windows 上必然失败**；非本次改动引入。

### 5.2 `test_pocketbase_store_fallbacks.py::test_get_last_message_reads_only_one_row[None|user]`

- 现象：期望 `pb0002`，得到 `pb0001`。
- 原因：测试内 PocketBase 假实现的排序键是 `msg_created_at`；同一秒内插入的两条消息时间戳相同，Python 稳定排序在并列时保留插入顺序，`-msg_created_at` 因此取到最早而非最新。与 SQLite/store 无关（未改 PocketBase 代码）。
- 证据：整目录跑时 `[None]` 与 `[user]` 失败，单独跑时只有 `[user]` 失败 —— 依赖秒边界的既有时序不稳定。

### 5.3 QCore 基线（任务书点名）

- `Question Core/tests/test_invariants.py`：**2 failed**（与任务书一致），未改动。
- `Question Core/tests/persistence/integration/test_d9_reimport.py`：**9 errors at setup**（任务书记为 5 failed）。原因：会话级 fixture 要求隔离库 `qcore_answer_fidelity_03_pgtest`，而当前 URL 指向 `qcore_dev_test`，fixture 在任何 DDL 前 fail-closed。属环境前置缺失，未创建/未修改任何 QCore 库。

## 6. 未完成（按任务书由 Owner 放行后继续）

- **T1b**：`/health/ready` 真实探针 + 防抖、前端 `/api/health` 路径对齐、Backup API 冒烟
- **T2**：Runtime Guard（检测/重建/切备/验证）与完整故障注入矩阵
- **T3**：Session 数据权威审计（Root/Account/Workspace/E2E）、无 scope 启动期写入、多 Worker 实验
- **T4**：备份轮转与周期恢复演练

## 7. 需要 Owner 注意的两点

1. **服务当前未运行**（18010 / 3782 均无监听，仅 docker 8668）。我到达时即如此，未做启停。索引已在库层面升级完毕，但**代码改动需重启才会生效**。是否现在拉起，请指示。
2. **遗留路径风险（只记录、未处理）**：项目根存在既有 `runs\`（2026-11 产物，且被启动脚本的 QCore 资产服务引用），不符合 AGENTS §9 的根目录清单，但删除会破坏资产服务，属 T3 范围。另外：在未设置 `DEEPTUTOR_HOME` 时导入 API 会在**当前工作目录**下生成 `data\user\settings`；我在验证时产生过一次，已删除，后续验证改用隔离 home。
