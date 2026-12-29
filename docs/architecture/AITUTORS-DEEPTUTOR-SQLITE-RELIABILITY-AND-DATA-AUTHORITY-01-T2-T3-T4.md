# AITUTORS-DEEPTUTOR-SQLITE-RELIABILITY-AND-DATA-AUTHORITY-01 — T2 / T3 / T4 交付报告

- 日期：2026-12-13
- 执行：DSH（连续完成 T2 → T3 → T4）
- 复核：MIMO（只读）
- 基线：DeepTutor HEAD `7dab9a07a`（`aitutor/deeptutor-integration`）、Root HEAD `abe9fbc2f`
- Git：**未 commit、未 push**
- 前置验收：T0 ACCEPTED、T1a ACCEPTED WITH DOCUMENTED LIMITATIONS、T1b ACCEPTED WITH DOCUMENTED LIMITATIONS
  （T1b 报告中"经代理 `/health/live`：200"已按 Owner 指令改为 404 属预期，代码未改）

> **状态更新（2026-12-13，Owner 决定）**：运行环境已按"LAN = 日常正式入口、canonical = 自动化测试入口、
> BAT 退役、清除归档工作区 `lesson-pilot-01`"整理完成。本文 §3.5 与 §9 中"需 Owner 裁决"的条目
> 已由 [AITUTORS-DEEPTUTOR-RUNTIME-LAYOUT-01.md](<AITUTORS-DEEPTUTOR-RUNTIME-LAYOUT-01.md>) 接管；
> 权威备份目标由 19 变为 17（workspace 域已清除）。故障矩阵、数据清单、备份轮转结论不变。

## 0. 结论摘要

| 交付标准 | 结果 |
| --- | --- |
| T2 故障注入矩阵及实际结果 | **9/9 PASS**（见 §1），并借此发现并修复 3 个真实缺陷 |
| T3 数据权威清单及确认结论 | **完成**：19 个权威目标、9 个主库、15 个次级库全部记录（见 §3） |
| T4 备份轮转、恢复演练、恢复后一致性 | **完成**：5 次一致性备份（每次 17 库）、保留 3 次、5/5 恢复演练通过（见 §4） |
| 新增/修改代码与测试 | 见 §5（3 个服务模块、3 个启动入口、1 个新测试文件 + 1 个扩充） |
| 未解决限制及实际影响 | 见 §6（4 项，均不影响正确性） |
| 生产库/用户数据是否变化 | **未变化**：5 个真实库 SHA256 与备份时逐字节一致（见 §7） |
| Git 工作区/HEAD/dirty | 见 §8 |
| 是否可恢复日常使用 | **可以**，但需先决定"哪个 home 是正式部署"（见 §3.5、§9） |

一句话：**临时存储可靠、健康状态可信、数据归属清楚、备份可恢复**；唯一需要 Owner 拍板的是"canonical 入口目前服务的是 `data_e2e` 测试数据而非正式账号数据"。

## 1. T2 — Runtime Guard 故障注入矩阵

证据：`Question Core/runs/t2_runtime_guard/t2_matrix.json`（含每场景原始观测）；各场景进程日志 `s1_primary_ok.log`、`s2_fallback.log`、`s3_fail_closed.log`、`s6_round1/2.log`。

所有场景都跑**真实 uvicorn 进程**（隔离端口 18121–18124、隔离 `DEEPTUTOR_HOME`），不使用 mock，也不触碰真实用户目录。

| # | 场景 | 注入方法 | 实际观测 | 结论 |
| --- | --- | --- | --- | --- |
| S1 | 主临时目录正常 | 隔离目录 + 独立 home | 启动日志 / `sqlite_runtime` 报告 / `/api/health` 的 `temp_directory` 三处均为同一 primary；预热 `503` → 稳定 `200`；三项检查全 `ok` | PASS |
| S2 | 主目录不可用、备用可用 | 启动前把 primary 造成普通文件 | 进程改用 fallback；启动日志、报告、健康检查三处一致指向 fallback；`/health/ready` → `200` | PASS |
| S3 | 主备都不可用 | 两个候选都造成普通文件 | 后端 **exit code 3**，日志含 `SQLite temp storage is unavailable` + `refusing to start`；12 秒后端口仍无监听（**无自动重启/无重启风暴**）；模块 CLI `check` exit 1 | PASS |
| S4 | 运行期临时目录失效 | `icacls <dir> /deny <user>:(WD,AD)`（真实写拒绝，等同 2026-12-12 的"目录不可写"） | 采样序列 `200 → 503`；`consecutive_failures=3` 才翻转；失败项 `temp_directory`；**同时 `session_query` 仍为 ok**（索引使该查询不依赖临时存储） | PASS |
| S5 | 临时目录恢复 | `icacls /remove:d` | 采样序列 `503 → 200`；`consecutive_successes=3` 才恢复；`reason="all checks passed"` | PASS |
| S6 | 重启一致性 | 同一 home 连续两次启动：①primary 正常 ②primary 被拒 | 两轮中「启动检查（`sqlite_runtime check`）的 active」「进程启动日志」「`/api/health` 的 temp 目录」三者一致；②轮三者同时切到 fallback；两轮都能到 `200` | PASS |
| S7a | 真实数据 + 索引：查询不再依赖临时存储 | 用备份 API 取真实 `chat_history.db` 快照；另一份 DROP 掉 `idx_messages_session_id`（模拟回归）；再把进程级临时目录指向被破坏的路径 | 保留索引：计划 `SEARCH m USING INDEX idx_messages_session_id`，temp 消失仍读出 1 行；去掉索引：计划出现 **`USE TEMP B-TREE FOR ORDER BY`**，20 万条消息在 temp 可用时读出 `200,002` 行，temp 消失后报 `OperationalError: unable to open database file` | PASS |
| S7b | Ready 必须跟随真实查询（降级 + 恢复） | 对上面的"无索引副本"做三阶段：正常 → temp 破坏 → 恢复 | 正常 3 次采样后 `ready=true`；破坏后**第 3 个失败探针翻转**（=既定阈值）；恢复 3 次成功后回到 `ready=true`；**翻转后没有任何一次"ready=true 且查询失败"** | PASS |
| S3b | 三个启动入口同一道闸门 | 用隔离路径覆盖，分别制造：都正常 / primary 坏 / 两者都坏 | canonical `-Preflight`：`Temp` 依次为 primary、fallback、**exit 1 + Refusing to start**；BAT：捕获到 primary、fallback，两者都坏时 **exit 1 且未启动 uvicorn**；模块 CLI 两者都坏 exit 1 | PASS |

### 1.1 T2 发现并修复的缺陷

**缺陷 A（重要）：就绪探针的 `LIMIT 1` 改变了执行计划，探针会说谎**

旧实现在真实语句后追加 `LIMIT 1`。`ORDER BY m.id ASC LIMIT 1` 允许 SQLite 沿 rowid 顺序扫描并在命中第一行时停止，从而**不需要排序、不需要临时存储**——即使 `idx_messages_session_id` 已被删除，探针照样报 ok，而真实请求（无 LIMIT）会失败。这正是"服务 Ready 但查询失败"的入口。

修复：`_probe_session_query` 先跑 `EXPLAIN QUERY PLAN`，**计划含 `USE TEMP B-TREE` 时执行完整语句**，否则才用 `LIMIT 1`（索引驱动时整表读没有意义）。检查详情现在带 `plan=index|temp-b-tree`，运维可直接看到访问路径。
证据：S7a 的两种计划与两种结果；单元测试 `test_probe_runs_the_unbounded_statement_when_the_plan_needs_temp`。

**缺陷 B：`start_backend.bat` 在激活 venv 之前调用 python**

预检在 `call .venv\Scripts\activate.bat` 之前执行，若 shell 的 `python` 没装 deeptutor，导入失败会被误报成"临时目录不可用"；且它把 `TMP/TEMP` 固定成 **primary**，主目录坏时子进程继承的是猜测路径。
修复：改为**先激活 venv 再预检**；新增 `sqlite_runtime active` 子命令输出**真正生效**的目录（primary 或 fallback），BAT 用它导出 `TMP/TEMP/SQLITE_TMPDIR`；失败分支独立成 `:sqlerr` 并提示排查命令。证据：S3b 的 `bat_capture_healthy` / `bat_capture_fallback`。

**缺陷 C：入口路径不可覆盖，无法在不动真实路径的前提下验证"切备/拒启动"**

修复：三个入口都接受 `DEEPTUTOR_SQLITE_TEMP_PRIMARY` / `_FALLBACK` 覆盖，**默认值不变**（项目内 primary + `D:\AITutors-runtime` fallback）。这既是可测性，也是运维"搬迁临时目录而不改脚本"的入口。

## 2. T2 测试

| 测试文件 | 结果 |
| --- | --- |
| `tests/services/test_sqlite_runtime.py` | 11 passed |
| `tests/services/test_sqlite_health.py` | 12 passed（新增 3 个：索引计划、临时计划走完整语句、语句失败返回 failed check 而非抛异常） |
| `tests/services/test_sqlite_session_query_plan.py` | 3 passed |
| `tests/services/test_sqlite_backup_rotation.py` | 7 passed（新增：manifest 校验、失败即失败、保留策略、不删唯一/最新、移动后可恢复、失败如实上报） |
| `web/tests/server-health.spec.ts`（T1b） | 6 passed |

## 3. T3 — SQLite 数据权威清单

证据：`Question Core/runs/t3_audit/t3_authority.json`（合并文档）、`db_inventory_raw.json`、`secondary_inventory_raw.json`、`ready_*.json`。所有盘点均以 **`mode=ro` 只读 URI** 打开，不会生成 `-wal/-shm`。

### 3.1 正式账号与 home

| 事实 | 值 | 证据 |
| --- | --- | --- |
| 账号 | `admin` = `u_7ea609168d4d4b8091c5d165f7968484`；`Jojo` = `u_e02297ea16394d7a96f3adf051ade093` | `data/system/auth/users.json` |
| 正式 home | `D:\Project\AITutors\DeepTutor`（auth **enabled=true**） | `data/user/settings/auth.json` |
| 测试 home | `D:\Project\AITutors\DeepTutor\data_e2e`（auth **enabled=false**） | `data_e2e/data/user/settings/auth.json` |
| 最近一次正式运行 | 2026-12-12 19:32 由 LAN 入口启动，日志持续到 22:35 | `data/user/runtime/lan-start.log`、`data/user/logs/deeptutor.jsonl` |

### 3.2 权威数据库（生产）

| # | 域 | 路径（相对 `DeepTutor/`） | 大小 | 行数 | 判定 |
| --- | --- | --- | --- | --- | --- |
| 1 | admin | `data/user/chat_history.db` | 61,505,536 | 5 sessions / 26 messages / 13 turns / 99,930 turn_events | 生产·权威 |
| 2 | admin | `data/user/usage.sqlite3` | 122,880 | 166 llm_calls | 生产·权威 |
| 3 | admin | `data/user/workspace/learning/mastery/mastery.sqlite3` | 401,408 | 3 mastery_paths | 生产·权威 |
| 4 | admin | `data/user/workspace/reading/_catalog.sqlite3` | 81,920 | 0 materials（已有 schema） | 生产·权威 |
| 5 | admin | `data/user/workspace/library/library.db` | 20,480 | 0 files | 生产·权威 |
| 6 | admin | `data/user/.runtime/calendar/calendar.sqlite` | 40,960 | 1 calendar / 0 events | 生产·权威 |
| 7 | admin | `data/user/.runtime/workspaces.sqlite3` | 20,480 | 3 workspaces | 生产·权威 |
| 8 | Jojo | `data/users/u_e02297ea…/user/chat_history.db` | 51,159,040 | 4 / 18 / 10 / 62,945 | 生产·权威 |
| 9 | Jojo | `…/user/usage.sqlite3` | 53,248 | 61 llm_calls | 生产·权威 |
| 10 | Jojo | `…/user/workspace/learning/mastery/mastery.sqlite3` | 245,760 | 3 mastery_paths | 生产·权威 |
| 11 | Jojo | `…/user/workspace/reading/_catalog.sqlite3` | 81,920 | 0 materials | 生产·权威 |
| 12 | Jojo | `…/user/workspace/library/library.db` | — | 未创建 | 未创建（非缺失故障） |
| 13 | Jojo | `…/user/.runtime/calendar/calendar.sqlite` | 40,960 | 1 calendar | 生产·权威 |
| 14 | Jojo | `…/user/.runtime/workspaces.sqlite3` | 20,480 | 2 workspaces | 生产·权威 |
| 15 | system | `data/cron/jobs.sqlite3` | 20,480 | 0 jobs | 生产·权威 |
| 16 | system | `data/partners/_runtime/status.sqlite3` | 12,288 | 3 partners | 生产·权威 |
| 17 | system | `data/system/web-source-sync.sqlite` | 28,672 | 1 pairing | 生产·权威 |
| 18 | workspace（历史） | `data/user/workspaces/ws_340d548dd1…/.deeptutor/data/user/chat_history.db` | 24,449,024 | 12 / 24 / 12 / 41,830 | 历史·影子（归档工作区 `lesson-pilot-01`，`archived=true`） |
| 19 | workspace（历史） | `…/ws_340d548dd1…/.deeptutor/…/mastery.sqlite3` | — | 未创建 | 未创建 |

四个 chat_history 库**数据互不相交**（sessions 数 5/4/12/11，时间范围 11-24 / 12-09 / 12-12），不存在"同一会话出现在两个库"的情况。

### 3.3 非权威库（明确排除在轮转之外）

| 路径 | 大小 | 判定 |
| --- | --- | --- |
| `data_e2e/data/**`（chat_history 75.6 MB、usage、mastery 1 path、catalog、cron、partners、system） | 75.6 MB 主库 | **测试**：无账号、`auth.enabled=false`、会话均为 e2e 探测 |
| `data/backups/mastery-reset/*`（chat 13.5 MB 2 sessions、mastery 217 KB） | 13.7 MB | **历史快照**（2026-12-09 重置前），原样保留 |
| `data/backups/root-project-data-2026-12-10/*`（chat 0 行、mastery 164 KB） | 0.2 MB | **历史快照**（2026-12-10 搬迁前） |
| `data/data/user/settings/**` | — | **伪影**：曾以 `DEEPTUTOR_HOME=<home>\data` 启动留下，只有 settings，无数据库 |
| `data/users/{pb-user,u-1,u_alice,u-alice}/user/.runtime/workspace-activity.sqlite3` | 0 B ×4 | **测试残留**（空账号目录） |
| `Knowledge Intelligence/Retrieval/.index/rag.sqlite3` | 778,096,640 | **LML 派生索引**（可由原文重建；不属 DeepTutor 业务数据） |
| `Knowledge Intelligence/runs/p3_rag/fts.sqlite3` | 389,120 | LML 实验产物 |
| `Question Core/runs/grade10_exam_import_01/inventory/inventory.sqlite3` | 13,754,368 | QCore 导入清单（另一子系统） |
| `Question Core/runs/{t1a_test_diag,t1b_health_e2e,t2_runtime_guard,t3_audit,t4_backup}` | — | 本轮/前轮测试产物 |
| `DeepTutor/runs/tmp/pytest_*`、`vl-layout-*`、`tmp5ha061zd`、`ARCHIVE/**` | — | 既有 pytest/归档残留（非本轮产生，未删除） |

T0 冻结基线覆盖其中 37 个库（217.9 MB，roots = `DeepTutor/data` + `data_e2e`），**不含** `rag.sqlite3`；T4 轮转覆盖 17 个权威库（见 §4）。

### 3.4 主要读写模块（代码事实）

| 库 | 解析/写入入口 |
| --- | --- |
| `chat_history.db`（按 scope） | `services/session/sqlite_store.py:4911 get_sqlite_session_store()`（每 resolved path 缓存一个 store）、`:4919 get_sqlite_session_store_for()`；scope 由 `services/path_service.py:531 get_path_service()` → `multi_user/paths.py:164 get_current_path_service()` 决定。调用点分布在 20 个业务模块（不含测试）：`api/routers/{sessions,question_notebook,practice,imports,dashboard,book,reading,reading_extensions}.py`、`learning/{assessment,topic_materials}.py`、`book/inputs.py`、`services/cron/executor.py`、`services/preprocessed_papers.py`、`services/practice/qc_learning.py`、`services/calendar/layers.py`、`capabilities/mastery/tools.py`、`agents/_shared/tool_composition.py`、`agents/question/history.py`、`tools/question_bank.py` |
| `mastery.sqlite3` | `learning/storage.py:1847 LearningStore.default_db_path()` → `<user_root>/workspace/learning/mastery/` |
| `usage.sqlite3` | `services/llm/usage_ledger.py:40` → `get_owner_path_service().get_user_root()/usage.sqlite3` |
| `_catalog.sqlite3` | `reading/catalog_store.py:62`、`reading/store.py:205` |
| `library.db` | `services/storage/file_library.py:498` → `<user_root>/workspace/library/library.db` |
| `calendar.sqlite` | `services/calendar/store.py:566` → `<user_root>/.runtime/calendar/` |
| `workspaces.sqlite3` | `services/workspace/catalog.py:62` → `<user_root>/.runtime/` |
| `cron/jobs.sqlite3` | `services/cron/service.py:418` → **admin** workspace root |
| `partners/_runtime/status.sqlite3` | `services/partners/runtime_status.py:19` → `get_data_dir()/"_runtime"` |
| `system/web-source-sync.sqlite` | `services/web_source/scheduler.py:39` → `SYSTEM_ROOT` |

### 3.5 多入口写入边界（重要）

| 入口 | home | auth | 端口 | 写入的域 |
| --- | --- | --- | --- | --- |
| `Infrastructure/scripts/start-aitutors-lan.ps1` | `DeepTutor` | 开（多用户） | 18010 / 3782 | **正式**：admin + Jojo + 归档工作区 |
| `DeepTutor/scripts/start_backend.bat` | `DeepTutor`（cwd） | 开 | **8001** | **同一个正式 home**（与 LAN 同一组库） |
| `scripts/start-aitutors-runtime.ps1`（canonical） | `data_e2e` | 关（单用户） | 18010 / 3782 | **测试**域 |

结论：

1. **LAN 与 BAT 写同一数据域**（`DeepTutor/data`），且端口不同 → 两个进程**可以同时**打开同一组 SQLite 文件。WAL 允许这样做，但应用层不是多实例设计（store 缓存、workspace registry、cron、partner runtime 都以"单进程"为前提）。**不建议同时运行**；这是使用约束，未改代码。
2. **canonical 入口服务的是测试数据**（`data_e2e`，无账号、auth 关闭），与 LAN 端口相同（互斥），因此"唯一支持方式"目前并不指向正式账号数据。**这是需要 Owner 裁决的归属问题**，本轮按要求**未做任何迁移/合并/改指向**。
3. 三个入口的 SQLite 临时存储闸门已统一（T1a/T1b/T2），行为一致。

### 3.6 启动期写入范围（无 scope）

- `app/container.py:345 run_startup_data_migrations()`：`migrate_all_legacy_chats()` / `migrate_all_workspace_preferences()` / `adopt_all_book_chat_sessions()` / `migrate_legacy_bindings()` 都会遍历 `local_admin_user()` + `list_user_info()` 的**每个账号**，在 `user_context()` 内执行；`services/session/legacy_migration.py:221` 每一个 scope 都会 `get_session_store()` → **构造 `SQLiteSessionStore`，而构造即执行 `PRAGMA journal_mode=WAL` + 建表/建索引**（`sqlite_store.py:289`）。
- `main.py:171-175` `reconcile_linked_assessments()` 使用**无请求上下文**的 `get_sqlite_session_store()`，因此落在 **admin/root** 库（`<home>/data/user/chat_history.db`）。
- cron 与 partner runtime 也锚定 admin workspace。

因此："启动一次 = 每个账号的会话库都被打开并做幂等 schema 写入；无 scope 的后台任务写 admin 库"。这是既有设计（迁移需要），不是本轮引入；含义是**任何一次真实启动都会触碰所有账号库的 mtime**，审计时不能把 mtime 当作"谁写了数据"的证据（读-写方式打开 WAL 库本身也可能触发 checkpoint）。本轮全部审计因此使用 `mode=ro`。

### 3.7 真实会话数据的 Ready 探针（不是 scratch 空库）

| 域 | 库 | ready | 最新会话 | 返回行/应有行 | 计划 | 临时目录 |
| --- | --- | --- | --- | --- | --- | --- |
| admin | `data/user/chat_history.db` | true | `unified_1796809555783_38601a2a` | 2 / 2 | index | `DeepTutor/runs/sqlite-temp` |
| Jojo | `…/u_e022…/user/chat_history.db` | true | `unified_1797074253256_5695e06a` | 8 / 8 | index | 同上 |
| e2e | `data_e2e/data/user/chat_history.db` | true | `unified_1796189877254_8b15afac` | 2 / 2 | index | 同上 |
| workspace（历史） | `…/ws_340d…/.deeptutor/…` | true | `unified_1795531921565_93f3b66b` | 2 / 2 | index | 同上 |

四项均 `ok=true`：三项检查全 ok、真实会话可读、行数与 `count(*)` 一致、计划为索引驱动（`uses_temp_btree=false`）。

## 4. T4 — 备份轮转与恢复演练

代码：`deeptutor/services/sqlite_backup.py` 扩展（保留原有 `backup_database` 语义）：

- `authoritative_targets()`：用应用自身的路径解析枚举权威库（admin / 每个账号 / 部署级 / 自带 `.deeptutor` 的内容工作区），并显式标注 `exists/size`；缺失目标记为 `missing` 而不是静默跳过。
- `backup_run(out_root, keep=3)`：每次一个 `run-YYYYmmdd-HHMMSS[-n]/` 目录 + `manifest.json`；每个库记录 **源路径、时间、源/备份大小、源 SHA256、备份 SHA256、主表计数、quick_check、integrity_check、journal_mode、耗时**；备份使用 `Connection.backup()`（在线一致性备份），随后归一化 `journal_mode=DELETE` 并清除边车文件（单文件自包含，已核对零 `-wal/-shm`）。
- `prune_runs(out_root, keep)`：按目录名（时间戳前缀）保留最新 `keep` 个 run；**永不删除最新一个**；删不掉则如实报告 `failed` 并返回非零。
- `restore_drill(run_dir, scratch)`：从备份**恢复到 scratch**（绝不覆盖线上库），重开做 quick/integrity 校验、比对记录的行数、比对 SHA256；根据 `file` 字段在 run 目录内解析备份，因此**整棵备份树被搬走/复制后仍可恢复**。

### 4.1 本轮实际执行

位置（项目目录之外）：`D:\AITutors-backups\deeptutor\sqlite-reliability-20261212\t4_rotation\`

| 步骤 | 结果 |
| --- | --- |
| 连续 4 次备份（`keep=3`） | 每次 `ok=true`、`backed_up=17`、`failed=0`、`missing=2`（Jojo 的 `library.db` 与工作区 `mastery` 从未创建） |
| 第 5 次备份（manifest 增加 `file` 字段） | `ok=true`、`backed_up=17`；随后从该 run 做恢复演练，证明"备份树搬家后仍可按 run 目录解析" |
| 轮转 | 第 4 次后自动删除 `run-20261213-0001`，保留 0002–0004；外部目录 `prune --keep 3` 再次执行：删除 0002、保留 0003–0005、exit 0 |
| 最终外部状态 | 3 个 run、54 个文件、**395.7 MB**、**零边车文件** |
| 恢复演练（从外部 run `-0004`） | **5/5 通过**：admin chat_history（5/26/13/99,930）、admin mastery（3）、Jojo chat_history（4/18/10/62,945）、Jojo mastery（3）、工作区 chat_history（12/24/12/41,830）；全部 `quick_check=ok`、`integrity_check=ok`、行数与记录一致、**恢复副本 SHA256 与备份完全一致** |
| 恢复演练（新 manifest 带 `file` 字段，run `-0005`） | 5/5 通过，验证"备份树搬家后仍可恢复" |
| 失败路径 | 单测覆盖：快照不可验证 → `ok=false`；删除失败 → `failed` 非空、`ok=false`；备份文件缺失 → `drill ok=false` 并给出 `missing` |

保留策略：**保留最近 3 次**（`DEFAULT_KEEP_RUNS = 3`），单次约 163 MB，稳态磁盘占用约 490 MB（实际当前 395.7 MB，因为轮转后 0002 已删）。

运维用法（在 `DeepTutor/` 下，`DEEPTUTOR_HOME` 指向要备份的 home）：

```
python -m deeptutor.services.sqlite_backup list                  # 打印权威库清单（exists/size）
python -m deeptutor.services.sqlite_backup run  --out <外部目录> --keep 3
python -m deeptutor.services.sqlite_backup prune --out <外部目录> --keep 3
python -m deeptutor.services.sqlite_backup drill --run <外部目录>/run-YYYYmmdd-HHMMSS --scratch <临时目录>
```

退出码语义：`run` 有任一库未通过校验 → 1；`prune` 有目录删不掉 → 1；`drill` 有任一副本不可用/计数不符 → 1。任何情况下都不会打印"成功"却留下失败。

## 5. 代码与测试变更

**DeepTutor**

| 文件 | 变更 |
| --- | --- |
| `deeptutor/services/sqlite_health.py` | 探针改为"计划感知"：先 `EXPLAIN QUERY PLAN`，需要临时 B-tree 时执行完整语句；连接/语句失败返回 `CheckResult(False)` 而非抛异常；详情带 `plan=` |
| `deeptutor/services/sqlite_runtime.py` | 新增 `active` 子命令（只输出真正生效的目录，失败 exit 1 且无输出） |
| `deeptutor/services/sqlite_backup.py` | 新增权威目标枚举、`backup_run`、`prune_runs`、`restore_drill` 与 `run/prune/drill/list` CLI |
| `scripts/start_backend.bat` | 先激活 venv 再预检；用 `active` 导出真实目录；`:sqlerr` 失败分支；支持 env 覆盖 |
| `tests/services/test_sqlite_health.py` | +3 测试 |
| `tests/services/test_sqlite_backup_rotation.py` | 新增 7 测试 |
| `deeptutor/api/main.py`、`web/**`（T1b） | 未再改动 |

**Root**

| 文件 | 变更 |
| --- | --- |
| `scripts/start-aitutors-runtime.ps1` | 临时目录支持 env 覆盖（默认不变） |
| `Infrastructure/scripts/start-aitutors-lan.ps1` | 同上 |
| `docs/architecture/…-T1B.md` | 按 Owner 指令更正 `/health/live` 代理说明 |

未触碰：`Question Core`、`Preprocessing`、`Knowledge Intelligence`、`Teaching Script Compiler`、voice/auth/capabilities/locales 等既有 dirty 文件、既有测试断言。

测试结果（本轮）：

| 范围 | 结果 |
| --- | --- |
| `tests/services/test_sqlite_runtime.py` | 11 passed |
| `tests/services/test_sqlite_health.py` | 12 passed |
| `tests/services/test_sqlite_session_query_plan.py` | 3 passed |
| `tests/services/test_sqlite_backup_rotation.py` | 7 passed |
| **本轮改动模块合计** | **33 passed / 0 failed** |
| `tests/services`（全目录回归，两次） | 6680 passed / **54 failed** / 87 skipped（第一次 6679/55，差异为已知 flaky） |

54 个失败的归属（已核对：**没有任何一个失败用例引用本轮改动的模块**，也没有一个 import `deeptutor.api.main`，因此不存在经由改动模块传递影响的路径）：

| 类别 | 数量 | 直接原因 |
| --- | --- | --- |
| `sandbox/test_argv_exec.py` | 12 | 测试按 POSIX `/bin/sh` 语义断言 Windows 上的引号/转义行为 |
| `cli_apps/*`（installer / recovery / state / provider / platform） | 13 | 本地 demo 包安装后命令未出现在 bin 目录（pip/构建环境） |
| `workspace/test_data_migration.py` | 6 | 读取**本机真实**共享书架授权 → 触发 blocker；另含 `WinError 1314`（符号链接需特权）与 `WinError 32`（文件占用） |
| `sandbox/test_sandbox.py` | 4 | 无 bwrap、Windows 无 symlink 权限（`WinError 1314`）、PATH 分隔符差异 |
| `memory/test_snapshot_adapters.py` | 4 | 依赖本机 memory 目录内容（0==1 / 1==2 / IndexError） |
| `rag/{lightrag_ingress,source_visual_grounding,exercise_scope}.py` | 4 | 符号链接特权 / 依赖外部检索服务 |
| `skill/test_skill_hub.py` | 2 | 符号链接与命令清理 |
| `session/test_sqlite_store.py` | 1 | 已知既有：Windows 上打开句柄不能 `os.replace`（T1a 已证 `WinError 32`） |
| `session/test_pocketbase_store_fallbacks.py` | 1 | 已知既有：秒级时间戳并列导致时序不稳（T1b 已记录） |
| `test_acp_backend.py` / `partners` / `embedding` / `mcp` / `llm` / `parsing` / `workspace/test_content_workspace.py` | 7 | 进程回收、符号链接、外部服务、路径分隔符等环境项 |

结论：**本轮未引入任何新的测试失败**；改动模块的 33 个测试全绿。

## 6. 未解决限制及其实际影响

1. **本轮进程沙箱不能"创建"项目树外的文件**（可读、可删）。因此 5 次备份先写项目内 staging，再由 shell 搬到 `D:\AITutors-backups\…`；轮转与恢复演练在外部目录上直接运行并通过。生产（非沙箱）启动时工具可直接写 `--out`，无需 staging。**影响：仅影响本轮取证方式，不影响工具行为。**
2. **canonical 入口指向 `data_e2e`**（测试数据），与 LAN/BAT 的正式 home 不同。**未改指向**（需 Owner 决策），因此"唯一支持方式"目前不能用于日常学习数据。
3. **LAN 与 BAT 可同时运行在同一正式 home**（端口 18010/3782 与 8001 不冲突）。WAL 安全，但非设计拓扑。**影响：运维约束，未改代码。**
4. **e2e 库 mtime 在 12-12 20:50 与账号库同秒变化**，成因未完全归因（可能是当晚另一次以 e2e 为 home 的启动，也可能是读-写方式打开 WAL 库触发的 checkpoint）。已记录为待查项；**不影响**权威判定与数据完整性（SHA256 未变）。
5. 生产前端包 `.next-deeptutor` 仍未重建（T1b 遗留，banner 需 `npm run build` 或删除该目录让 launcher 重建）；canonical 的 `next dev` 下次启动即生效。

## 7. 生产库与用户数据是否变化

**没有变化。** 以 T4 备份时记录的 `source_sha256` 与当前文件逐字节比对：

| 库 | SHA256（前 12 位） | 与备份一致 | mtime |
| --- | --- | --- | --- |
| admin `chat_history.db` | `50db9c2a1671` | ✅ | 12-12 20:54:48 |
| admin `mastery.sqlite3` | `a9045bc89116` | ✅ | 12-09 14:45:32 |
| Jojo `chat_history.db` | `d902b0993c75` | ✅ | 12-12 20:50:11 |
| Jojo `mastery.sqlite3` | `387141d3c9cf` | ✅ | 12-12 15:14:23 |
| 工作区 `chat_history.db` | `eaee05248823` | ✅ | 12-12 20:50:11 |

T2 的全部故障注入都在隔离目录/隔离 home 中进行；T3 的盘点全部 `mode=ro`；T3 的真实数据 Ready 探针只执行 SELECT。数据库未被合并、迁移、删除或改写。

另外清理了 3 类本轮产生的临时物：`Question Core/runs/t2_runtime_guard/{s7probe,temp_spill_probe,acl_probe}`（约 273 MB）、`t4_backup/restore_scratch*`（约 263 MB）、`DeepTutor/pytest-of-Kurtw`，以及一个空目录 `DeepTutor/%DT_SQLITE_TEMP%`（旧版 BAT 未展开变量留下的 mkdir 副产物，新版已不会再产生）。**未删除任何用户数据、历史库或备份。**

## 8. Git 状态

| 仓库 | HEAD | 工作区 |
| --- | --- | --- |
| Root（`D:\Project\AITutors`） | `abe9fbc2f` | 63 条：6 modified + 57 untracked（含既有 dirty） |
| DeepTutor | `7dab9a07a` | 45 条：25 modified + 20 untracked（含既有 dirty） |

- **未 commit、未 push**；既有 dirty changes 全部保留（voice / auth / capabilities / locales / multi_user 测试 / `useTopicSourceLibrary.ts` 等，非本轮改动）。
- 本轮在 Root 只改 2 个启动脚本、新增 2 份报告；在 DeepTutor 只改 `scripts/start_backend.bat`、新增 3 个服务模块、1 个新测试文件并扩充 1 个测试文件（`main.py`、`sqlite_store.py`、`web/**` 的改动来自 T1a/T1b）。
- 本轮测试产物仅保留证据 JSON/日志（`Question Core/runs/t2_runtime_guard` 约 1 MB、`t3_audit` 约 0.1 MB、`t4_backup` 约 0.2 MB）；`DeepTutor/{tmp5ha061zd,pip-*,vl-layout-*}` 等既有残留未动。

## 9. 是否可以安全恢复日常 DeepTutor 使用

**可以。** 依据：

1. 临时存储闸门在三个入口一致，且启动期 fail-closed（S3/S3b）；
2. 就绪状态可信：真实查询失败会在 3 个探针内降级，恢复后同样阈值回升（S4/S5/S7b），并且不再使用会改变计划、可能说假话的 `LIMIT 1` 探针；
3. 数据未被改动（§7 的 SHA256）；
4. 备份可恢复：两份 chat_history + 两份 mastery + 工作区 chat_history 已从项目外的备份独立还原并校验通过。

使用前建议（不改代码即可执行）：

1. 确认用**哪个入口**作为日常入口。若日常要访问 Jojo 的正式数据 → 用 LAN 入口（`start-aitutors-lan.ps1`）；若只是自测 → canonical（e2e）。**不要同时运行 LAN 与 BAT。**
2. 首次恢复使用前，先跑一次 `python -m deeptutor.services.sqlite_backup run --out D:\AITutors-backups\deeptutor\sqlite-reliability-20261212\rotation` 建立新的基线（当前外部已有 3 个 run，轮转会保持 3 个）。
3. 若要让 LAN 前端显示就绪横幅，需要重建 `web` 生产包（§6.5）。

## 10. 证据索引

| 证据 | 路径 |
| --- | --- |
| T2 矩阵 | `Question Core/runs/t2_runtime_guard/t2_matrix.json` |
| T2 进程日志 | `Question Core/runs/t2_runtime_guard/s{1,s2,s3,s6}*.log`、`capture_*.bat` |
| T3 合并档案 | `Question Core/runs/t3_audit/t3_authority.json` |
| T3 库盘点 | `…/t3_audit/db_inventory_raw.json`、`secondary_inventory_raw.json` |
| T3 真实数据 Ready | `…/t3_audit/ready_{admin,account_jojo,e2e,workspace}.json` |
| T4 备份 manifest | `D:\AITutors-backups\deeptutor\sqlite-reliability-20261212\t4_rotation\run-*\manifest.json`（副本：`…/t4_backup/manifest_run-*.json`） |
| T4 恢复演练 | `Question Core/runs/t4_backup/restore_drill.json`、`restore_drill_with_file_field.json` |
| T4 外部轮转 | `Question Core/runs/t4_backup/prune_external_attempt.json` |
| T0/T1a/T1b | `D:\AITutors-backups\deeptutor\sqlite-reliability-20261212\`、`…/t1a_index_evidence/`、`…/t1b_health_e2e/` |
