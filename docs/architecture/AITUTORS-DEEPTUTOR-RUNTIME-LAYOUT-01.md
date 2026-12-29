# AITUTORS DeepTutor 运行环境布局（Owner 决定，2026-12-13）

> 本文是运行环境的**当前唯一口径**，取代
> `AITUTORS-DEEPTUTOR-SQLITE-RELIABILITY-AND-DATA-AUTHORITY-01-T2-T3-T4.md`
> 中 §3.5「canonical 入口服务测试数据」与 §9「使用前建议」里需要 Owner 裁决的条目。
> 那份报告的故障矩阵、数据清单、备份轮转结论不受影响。

## 1. 最终结构：一个日常入口、一个自动测试入口

| | 日常正式使用 | 自动化测试 |
| --- | --- | --- |
| 入口脚本 | `Infrastructure/scripts/start-aitutors-lan.ps1` | `scripts/start-aitutors-runtime.ps1` |
| runtime home | `D:\Project\AITutors\DeepTutor` | `D:\Project\AITutors\DeepTutor\data_e2e` |
| 认证 | **开启**（`data/user/settings/auth.json enabled=true`） | **关闭**（`data_e2e/data/user/settings/auth.json enabled=false`） |
| 端口 | 18010（后端）/ 3782（前端） | 18010 / 3782（**与日常入口相同**） |
| 数据域 | `admin`（本人）+ `Jojo`（独立账号） | e2e 单用户测试数据（无账号目录） |
| 其它进程 | docker infra、QCore 8811、资产 8812、检索 8810、TSC 8820、Lesson 8821 | 同左（同一批端口） |
| 状态 | **日常唯一入口** | **自动测试专用**（不接触正式数据） |

`data_e2e` 长期保留：它是升级/回归时唯一能验证登录、Chat、QCore 命中、LML 检索、
掌握度、上传处理、数据库迁移而不碰真实数据的 home。

已退役：`DeepTutor/scripts/start_backend.bat`（见 §4）。

## 2. 边界规则（必须遵守）

1. **两个栈绝不同时运行。** 它们共用 18010/3782，canonical 端口被占用时会拒绝启动；
   LAN 发现 18010 已被占用时无法判断是哪个 home 在服务，只在 `lan-start.log` 里写警告。
   切换前先停：正式栈 `deeptutor stop --home "D:\Project\AITutors\DeepTutor"`；
   测试栈 `powershell -ExecutionPolicy Bypass -File scripts\start-aitutors-runtime.ps1 -Stop`。
2. **正式 home 只有一个**：`D:\Project\AITutors\DeepTutor\data`。任何自动化测试、脚本、
   临时验证都不得写入它（本轮 T2/T3/T4 的故障注入与探针均在隔离目录或 `mode=ro` 下完成）。
3. **测试 home 只有一个**：`data_e2e`。它没有账号目录、认证关闭，登录/多用户相关验证
   需要走正式栈（用 `Jojo` 账号）。
4. **备份轮转以"当前 home"为单位**：在 `DEEPTUTOR_HOME=D:\Project\AITutors\DeepTutor` 下运行
   `sqlite_backup`，枚举到的是 admin 7 + Jojo 7 + 部署级 3 = 17 个正式目标（`data_e2e` 没有账号，
   即使对它运行也只会得到 e2e 的少数库）。测试数据可重建，不应占用备份容量。
5. SQLite 临时目录闸门（T1a/T1b/T2）在两个入口与后端启动期都生效，测试入口 preflight
   会显式打印 `Role automated verification (test data; stop the daily LAN stack first)`。

## 3. `lesson-pilot-01` 清理记录（已完成）

| 项 | 值 |
| --- | --- |
| workspace id | `ws_340d548dd1f5435995c8537b2c106e38` |
| 显示名 / 状态 | `lesson-pilot-01` / `archived: true`（kind=`workspace`） |
| 删除内容 | `data/user/workspaces/ws_340d548dd1f5435995c8537b2c106e38/`：7 个文件、23.32 MB（`.deeptutor/` 内嵌 home + `outputs/chat/` 12 个会话产物） |
| 元数据 | `data/user/.runtime/workspaces.sqlite3` 中该 workspace 的 1 行（`workspaces.id/payload`） |
| 引用扫描 | admin / Jojo / `data_e2e` 三个 `chat_history.db` 与其 `turn_submissions` 中对该 id 的引用 = **0**；无 presentation、无 data-migration 快照、无 runtime 路径引用 |
| 归档位置（项目外） | `D:\AITutors-backups\deeptutor\sqlite-reliability-20261212\lesson-pilot-01-cleanup-20261213\` |
| 归档内容 | `tree/ws_340d…/`（与原目录逐文件 SHA256 一致）+ `chat_history.consistent-backup.db`（`Connection.backup` 一致性备份，`journal_mode=DELETE`，`quick_check`/`integrity_check` ok）+ `README.md`（恢复步骤） |
| 既有备份 | T0 基线 与 T4 `run-20261213-0005` 都含该库；逻辑计数一致（12 sessions / 24 messages / 12 turns / 41,830 turn_events） |
| 清理后 | 注册表剩 2 行（System、General）；权威备份目标 19 → **17**（workspace 域为 0）；9 个受保护库 SHA256 全部未变；运行中的正式后端 `/api/health` 仍 `200 ready` |

说明：T4 备份记录的 `source_sha256` 是 00:13 的字节；今日 02:03 正式栈启动后，启动期
迁移打开了该工作区内嵌 home，触发 WAL checkpoint，因此**字节**变化而**逻辑计数不变**。
为消除歧义，删除前额外做了一次一致性备份并逐项校验，归档树也做了逐文件哈希比对。
`before.json` / `fresh_backup.json` / `copy_check.json` / `after.json` 记录了全过程。

**恢复**：把 `tree/ws_340d…` 复制回 `data/user/workspaces/` 即恢复文件；注册表行需在应用
停止时按 `Question Core/runs/t5_cleanup/before.json` 的 `registry_before` 写回，或通过
应用的 Workspaces 设置重新登记。详见归档目录的 `README.md`。

## 4. `start_backend.bat` 退役

- **现状**：文件保留但已改为退役提示，`exit /b 1`，不启动任何进程（不会再有第二个写入者
  指向正式 SQLite 数据）。运行后屏幕会打印两个受支持入口。
- **引用检查**（2026-12-13）：
  - 仓库内：仅历史文档提及（T1A/T1B/T2–T4 报告、`RUNTIME-ISOLATION-AUDIT.md`、
    DeepTutor 上游发布说明 `assets/releases/past_releases/ver1-4-5.md`），**无脚本/自动化引用**；
  - 本机：计划任务、桌面/开始菜单/启动目录快捷方式、`HKCU`/`HKLM` Run 键均**无引用**；
  - 因此不存在"删掉就断"的调用方。
- **为何先留 stub 而不是直接删**：仓库外（另一台机器、旧笔记、手工快捷方式）无法穷举；
  stub 会把误调用变成一条明确的指引，而不是静默启动第二套写入者。确认无需回退后，删除
  只需一步：`Remove-Item DeepTutor\scripts\start_backend.bat`（git 历史保留 HEAD 版本）。
- T2 时期对该文件的修复（先激活 venv、导出真正生效的临时目录）随退役一并失效；同样的
  检查仍由两处保证：后端启动期 `deeptutor.services.sqlite_runtime.startup_ensure()`，
  以及两个受支持入口的 preflight。

## 5. `data_e2e` 的长期使用与测试数据重置

保留的是**独立 home 与配置**，不是每次跑出来的历史数据。推荐的重置方式（不需要新代码，
也不需要新框架）：

```powershell
# 1) 先停测试栈
powershell -ExecutionPolicy Bypass -File scripts\start-aitutors-runtime.ps1 -Stop

# 2) 把 e2e 的运行数据移到项目外的归档目录（保留 settings/ 不动）
$home  = 'D:\Project\AITutors\DeepTutor\data_e2e'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$keep  = "D:\AITutors-backups\deeptutor\e2e-runs\$stamp"
New-Item -ItemType Directory -Force -Path $keep | Out-Null
foreach ($rel in @(
    'data\user\chat_history.db',
    'data\user\usage.sqlite3',
    'data\user\workspace\learning\mastery\mastery.sqlite3',
    'data\user\workspace\reading\_catalog.sqlite3',
    'data\user\.runtime\calendar\calendar.sqlite',
    'data\user\.runtime\workspaces.sqlite3')) {
    $src = Join-Path $home $rel
    if (Test-Path -LiteralPath $src) {
        $dst = Join-Path $keep ($rel -replace '\\','_')
        Move-Item -LiteralPath $src -Destination $dst
    }
}

# 3) 重新启动测试栈：schema 会按需重建，settings/ 里的模型配置保留
powershell -ExecutionPolicy Bypass -File scripts\start-aitutors-runtime.ps1 -Preflight
```

需要保留失败证据时，只保留该次运行的报告与失败用例所需的最小数据，不必保留整个 e2e home。
是否每次自动化运行都重置，由 Owner 按测试类型决定（迁移/兼容性验证通常需要连续状态）。

## 6. 本轮验证

| 检查 | 结果 |
| --- | --- |
| `scripts/start-aitutors-runtime.ps1` / `Infrastructure/scripts/start-aitutors-lan.ps1` 语法 | 0 parse errors |
| canonical `-Preflight` | exit 0，打印 `Role automated verification…`、`Home …\data_e2e` |
| `start_backend.bat` | exit 1，不启动任何进程，打印两个受支持入口 |
| `lesson-pilot-01` 删除 | 目录不存在、注册表 2 行、引用 0、受保护库 SHA256 未变（`t5_cleanup/after.json` `ok=true`） |
| 运行中的正式后端 | 清理后 `/api/health` → `200 {"ready": true}`，三项检查 ok，`plan=index` |
| 权威备份目标 | `sqlite_backup list` → 17 个目标（16 存在），workspace 域 0 |
