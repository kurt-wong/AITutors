# AITUTORS — QCore Question/Occurrence Identity Production Upgrade Runbook

- 目标版本：`AITUTORS-QCORE-QUESTION-OCCURRENCE-IDENTITY-REMEDIATION-01`
- 迁移：`8d3e5f6a7b21`
- 本文件是升级准备材料，**不是升级授权**。
- 当前正式数据库版本：`7e8f9a0b1c2d`（执行前必须重新确认）。

## 0. 前置条件

- MIMO 复核通过，Owner 明确授权维护窗口。
- 目标代码已由 Owner 单独授权 commit，并记录 target commit hash。
- 正式数据库备份已完成且已恢复到临时库抽查。
- 迁移在隔离库完成 upgrade → downgrade → upgrade 演练。
- `Question Core` 部署 Python 环境已安装 `requirements-persistence.txt`（包含 `alembic`）。
- 数据库 URL 只从安全注入读取，不写入脚本、日志或聊天。

## 1. 升级前检查（只读）

```powershell
cd D:\Project\AITutors\Question Core
git rev-parse HEAD
git status --short
$env:QCORE_DATABASE_URL = '<secure target URL>'
python -m alembic current
```

必须记录：

```text
target_commit = <Owner 授权的 commit>
alembic_current = 7e8f9a0b1c2d
question_count
revision_count
instance_count
published_count (from qcore_state_history latest)
unpublished_count
```

Student API 只读冒烟：

```powershell
curl.exe -sS -o NUL -w '%{http_code}' "http://127.0.0.1:8811/student/questions?limit=1&offset=0"
curl.exe -sS -o NUL -w '%{http_code}' "http://127.0.0.1:18010/api/question-notebook/practice/qcore/proxy/student/questions?limit=1&offset=0"
```

## 2. 备份与可恢复性

```powershell
# 变量从安全环境注入；不要把密码写进命令历史
pg_dump --format=custom --file="D:\Backup\qcore_before_8d3e5f6a7b21.dump" $env:QCORE_DATABASE_URL
```

恢复抽查必须使用**临时数据库**，不得覆盖正式库：

```powershell
# 目标临时库必须使用不同库名，例如 qcore_upgrade_restore_check
pg_restore --dbname $env:QCORE_RESTORE_TEST_URL --clean --if-exists "D:\Backup\qcore_before_8d3e5f6a7b21.dump"
```

在临时库执行计数并与正式库备份前计数比对；不通过则停止升级。

## 3. 停止服务（维护窗口）

按当前启动方式停止写入服务；具体进程以实际部署为准：

```powershell
cd D:\Project\AITutors\DeepTutor
.\.venv\Scripts\python.exe -m deeptutor_cli.main stop --home D:\Project\AITutors\DeepTutor
```

同时停止 QCore Student API、Retrieval、TSC、assets（端口 8811/8810/8820/8812）以及 LAN 入口，避免迁移期间旧代码持续访问。

## 4. 数据库迁移（唯一顺序）

**先 migration，后新代码**。旧代码不读取新列；但新代码读取新列，必须先迁移。

```powershell
cd D:\Project\AITutors\Question Core
$env:QCORE_DATABASE_URL = '<secure target URL>'
python -m alembic upgrade 8d3e5f6a7b21
python -m alembic current
```

期望：

```text
8d3e5f6a7b21 (head)
```

## 5. 部署新代码

将 Owner 授权的 target commit 部署到正式运行目录；不得使用当前未提交工作区直接覆盖正式服务。

启动顺序：

```text
QCore Student API 8811
QCore assets 8812
Retrieval 8810
TSC 8820
DeepTutor backend/frontend
LAN 8668
```

若使用统一脚本：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File D:\Project\AITutors\Infrastructure\scripts\start-aitutors-lan.ps1
```

## 6. 升级后验证

数据库：

```text
alembic current = 8d3e5f6a7b21
questions count unchanged
instances count unchanged for existing data
revisions count unchanged
published/unpublished unchanged
new columns nullable and no historical row rewritten
```

Student API：

```text
GET 8811 /student/questions?limit=1&offset=0       -> 200
GET 18010 proxy .../student/questions               -> 200
question detail                                     -> 200
published question content                          -> readable
```

新机制冒烟（隔离或受控测试来源，不在正式库制造题目）：

- 相同逻辑题跨来源 → 复用 Question、创建 Instance；
- 同来源同位置 → 幂等；
- 同来源不同位置 → 新 Instance；
- 不同题 → 不同 Question。

## 7. 回滚方案

### 7.1 只回滚应用代码

适用：数据库迁移成功，但新代码出现功能问题；尚未产生依赖新列的正式写入。

- 停止新服务；
- 恢复上一个正式应用 commit；
- 启动旧代码；
- 不执行 downgrade。

### 7.2 应用代码 + migration downgrade

适用：迁移本身失败或必须撤销 schema，且**尚未产生新的 fingerprint 数据**。

```powershell
python -m alembic downgrade 7e8f9a0b1c2d
```

downgrade 会删除新列和索引；如果已有新 fingerprint 写入，这些 fingerprint 会丢失。只回滚代码不会删除列，通常优先选择只回滚代码。

### 7.3 数据库备份恢复

适用：迁移或新代码造成业务数据不一致、downgrade 不可逆，或需要回到升级前完整状态。

- 停止服务；
- 从 `qcore_before_8d3e5f6a7b21.dump` 恢复到临时库验证；
- 经 Owner 确认后恢复正式库；
- 恢复后启动旧代码并执行计数/Student API 检查。

不得把 downgrade 和备份恢复混为一谈。

## 8. 成功标准

```text
new columns/indexes exist at alembic 8d3e5f6a7b21
historical rows readable
Student API 200 and contract unchanged
cross-source identity behavior tested in isolation
no duplicate Question
no lost Instance/source relation
Question/Revision/Instance counts recorded
```

## 9. 失败处理

- 迁移失败：保持服务停止，检查 Alembic 版本和事务状态；不要盲目重试。
- 新代码启动失败：先回滚应用代码，数据库可保留新列（旧代码兼容 nullable 列）。
- 数据不一致：立即停止写入，评估备份恢复。
- 任何正式操作必须记录时间、命令、数据库版本、计数和操作者。
