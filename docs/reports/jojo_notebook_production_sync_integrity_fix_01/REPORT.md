# AITUTORS-JOJO-NOTEBOOK-PRODUCTION-SYNC-INTEGRITY-FIX-01

日期：2026-12-16
执行：DSH（Root Agent）；独立复核：MIMO；最终裁决：Owner
状态：**COMPLETED — ACCEPTED WITH DOCUMENTED LIMITATIONS**（MIMO 独立复核通过；Owner 终裁 ACCEPTED，2026-12-16）

## 1. 具体缺陷及根因

权威数据源 = `mastery_paths` 中 `path_id='student-papers'` 的 `state_json`
（`LearningStore`，`quiz_attempts` / `learning_evidence` / `error_records`）。
Notebook 投影 = 用户 `chat_history.db` 的 `notebook_entries` 及由其派生的
`practice_review_state`。

定位到 4 个缺陷：

1. **生产同步触发缺失**：`sync_notebook_entries` 原先只在 `grading_worker.run_pending_cli()`
   末尾调用；`record_paper`（`store --apply`）、`resolve_paper`（`resolve --apply`）、
   `apply_visual_result`（`visual-evidence --apply`）等权威写入路径均不触发同步；
   直接修订权威记录后也没有统一的投影校正入口。
2. **离开错题状态时 `practice_review_state` 不回落**：`practice_capture_update`
   触发器只在 `NEW.is_correct=0 AND result != 'ungraded'` 时生效；Notebook 记录
   `incorrect → ungraded(needs_review/ungradable)` 或 `incorrect → correct` 时，
   `is_mistake` 仍保持 1。已在临时库复现（`incorrect → ungraded → correct` 后
   `practice_review_state.is_mistake=1` 残留）。
3. **状态读取被历史字段污染**：`QuizAttempt._legacy_result` 在反序列化时会把
   `result=None` 且 `is_correct` 非空的记录解释成 `correct/incorrect`。live 中恰有
   5 条这样的 needs_review 记录（`高一-数学-国庆练习一:q12`、
   `高一-数学-期中复习热身卷:q12`、`高一-物理-期中复习练习一:q20/q21/q22`）；
   同步若直接读取反序列化后的 `attempt.result`，会把 needs_review 错误投影为
   确定性结果。本次同步改为以显式 `assessment_status` 为准（非 graded/空状态
   一律投影为 `ungraded`）；未改 `QuizAttempt` 模型本身（见第 10 节）。
4. **同步失败静默跳过、缺少恢复入口**：`load_preprocessed_paper` 异常原先被静默
   `continue`；失败不报告；没有可重复执行的生产校正命令。

另有 live 历史投影残留：`notebook_entries.id=2691`
（`高一-数学-期中复习热身卷:U12`）的 `user_answer` 仍为 `[0,)`（权威记录已为
`(0,（右端点未写）`），`confidence` 仍为旧值 0.95（权威 judge 已清空）。本次已校正。

## 2. 修改文件及修改内容

生产代码（未 commit/push；工作区原有 dirty tree 保留）：

- `DeepTutor/deeptutor/services/practice/storage.py`
  - 重建 `practice_capture_insert` / `practice_capture_update` 触发器；
  - 激活条件排除 `ungraded` / `voided`；
  - 更新触发器新增回落分支：结果转为 `correct` / `ungraded` / `voided` 时把
    `practice_review_state.is_mistake` 置 0（保留 PRS 行与历史）；
  - 仅从错误进入错误状态时不重复重置复习进度。
- `DeepTutor/deeptutor/services/session/sqlite_store.py`
  - 增加 `upsert_notebook_entries_sync`（同步写入口）；
  - 支持内部字段 `preserve_score_trend`：投影重复同步且结果未变时保留上次真实
    变化趋势，避免历史 `score_trend` 被压成 `unchanged`；未设置时保持原行为。
- `DeepTutor/deeptutor/services/student_paper/grading_worker.py`
  - 同步投影拆分为 plan + 逐 paper 事务执行，返回
    `{ok, papers, written, failed}`；load/build/upsert 失败均显式记录；
  - 权威结果映射以 `assessment_status` 为准，非 graded 状态一律 `ungraded`；
  - 提供 async / sync 两个等价入口；
  - `grade_pending` 在 attach 了 Notebook store 时自动同步；
  - `run_pending_cli` 以已配置 Notebook store 的 `StudentPaperStore` 运行 worker。
- `DeepTutor/deeptutor/services/student_paper/store.py`
  - `StudentPaperStore(..., notebook_store=...)` 可注入既有 Notebook/SessionStore；
  - `sync_notebook_now()` / `sync_notebook_now_async()`：同步失败只返回
    `ok=false/failed`，不抛出、不破坏已提交权威记录；
  - `record_paper` 提交后自动触发同步。
- `DeepTutor/deeptutor/services/student_paper/judge.py`
  - `resolve_paper` 应用判定后自动同步投影。
- `DeepTutor/deeptutor/services/student_paper/visual_evidence.py`
  - `apply_visual_result` 自动同步（答案补录后 Notebook 答案/状态同步）；
  - `visual-evidence --apply` 生产入口构造带 Notebook store 的 store。
- `DeepTutor/deeptutor/services/student_paper/__main__.py`
  - `store --apply`、`resolve --apply` 生产入口接入自动同步；
  - 新增生产恢复命令 `sync-notebook --user <id>`（幂等、全量重投影校正）。
- `DeepTutor/tests/services/test_student_paper_notebook_sync.py`（新增）
  - 9 个用例覆盖任务要求的真实状态转换与恢复场景。

运行/验收产物（不入库）：
`Question Core/runs/jojo_notebook_production_sync_integrity_fix_01/`

## 3. 修复后的同步机制

- 权威源：`student-papers` `LearningStore` 路径（不新建第二 Store／数据库）。
- 触发路径（生产入口全部接入）：
  - 新答题记录：`store --apply` / `record_paper`
  - 评分完成：`run-pending` / `grade_pending`、`resolve --apply` / `resolve_paper`
  - 答案补录：`visual-evidence --apply` / `apply_visual_result`
  - 权威纠正后的恢复/对账：`sync-notebook --user <id>`
- 投影写入：按 paper 分事务 upsert，identity =
  `(origin_type='external_import', origin_ref='preprocessed:<paper>',
  turn_id='', question_id='<paper>:<unit>')`；重复执行不产生新行。
- 结果映射：`assessment_status in {needs_review, ungradable, pending,
  pending_analysis}` → `ungraded`；否则取 `attempt.result` 的
  `correct/incorrect/partial`，其余 `ungraded`。
- Practice 投影：触发器保证离开错题状态时 `is_mistake=0`；结果是错题时激活并保留
  `first_wrong_at` 语义；回退/恢复测试覆盖。
- 失败语义：权威记录先提交；同步失败记录在返回值 `failed[]`，不破坏权威记录；
  重跑 `sync-notebook` 或下一次触发即可幂等收敛（测试覆盖中途中断后恢复）。

## 4. 自动化测试结果

- 新增测试文件：**9 passed**（`tests/services/test_student_paper_notebook_sync.py`）。
- 相关回归集合：**421 passed, 2 deselected in 59.00s**；
  日志：`Question Core/runs/jojo_notebook_production_sync_integrity_fix_01/pytest_final.log`。
- 2 个被排除、已确认与本轮改动无关的既有 Windows 环境失败（见第 10 节）：
  `test_sqlite_store_migrates_legacy_chat_history_db`、
  `test_old_submission_retry_cannot_overwrite_newer_answer`；失败日志：
  `Question Core/runs/jojo_notebook_production_sync_integrity_fix_01/pytest_known_unrelated_failures.log`。
- 覆盖场景（均基于真实 `LearningRecord`/`SQLiteSessionStore`/Manifest 数据模型）：
  新建记录、needs_review→正式评分、正确→错误、错误→正确、正确/错误→needs_review、
  needs_review→正式评分、状态变为 ungradable、答案补录、权威重评分后同步、
  重复同步幂等、投影失败不破坏权威记录、中断后恢复、CLI 生产入口触发与恢复命令。

## 5. 生产数据校正结果（T2）

- 备份：`Question Core/runs/jojo_notebook_production_sync_integrity_fix_01/backups/20261216-092219/`
  - `mastery-pre-sync-20261216-092219.db` SHA256
    `a381f2f69d36153125e6c6e64d7154ec6d5d836d6a3d8556b6ec83cdaf366562`
  - `chat_history-pre-sync-20261216-092219.db` SHA256
    `18670d1c80eff8670a1bc48b45dec8988187a801b9c6106e1f17879097b3194b`
- 执行生产 CLI（用户范围）：
  `python -m deeptutor.services.student_paper sync-notebook --user u_e02297ea16394d7a96f3adf051ade093`
  → `{"ok": true, "papers": 49, "written": 834, "failed": []}`，exit 0
  （输出保存于 `sync_command_output.txt`）。
- 校正前后差异（排除 upsert 刷新的 `updated_at`）：
  仅 `notebook_entries.id=2691`（`高一-数学-期中复习热身卷:U12`）变化：
  `user_answer` `[0,)` → `(0,（右端点未写）`；`confidence` `0.95` → `null`。
  其余 833 行的答案/结果/状态/趋势字段均未改变；所有 834 行经既有 upsert 语义刷新
  `updated_at`。
- 记录 ID 与关系：834 行全部保留，ID 集合前后一致，无新增/删除行；
  `practice_review_state` 86 行逐行完全一致；`practice_review_events` 0 行、
  `assessment_attempts` 0 行及全表计数均一致。
- 权威记录未修改：`student-papers` revision 623 前后一致，
  `state_json` SHA256 `5d1bbe8ded572d8207fac97ebb2182bafb7ff3806ac07810a39d6745bfddd6bb`
  前后一致；未运行 Judge/OCR/视觉，未改学生答案、评分规则或历史证据。
- 最终状态备份：`backups/20261216-092244/`（mastery 同 SHA；chat_history
  SHA256 `222ea85b9f56168810c029733253c3108796b05ac39884dd84d99f5cc62fa516`）。

## 6. Notebook 与权威数据一致性结果

`verify_after_sync.py` / `post_snapshot.json`：

- 权威期望投影 834 行，Notebook 834 行，**mismatches = {}**（`user_answer` /
  `result` / `is_correct` / question_id 集合全部一致）。
- Notebook 结果：correct 524 / incorrect 80 / ungraded 230。
- `practice_review_state`：86 行（active 80 / off 6）；
  `active_non_incorrect=0`、`incorrect_not_active=0`。
- 权威与投影两侧的 `integrity_check` 均为 `ok`。

## 7. 备份及恢复验证情况

- 生产写入前已创建 mastery 与 chat_history 的 SQLite backup；
- 备份文件 `integrity_check=ok`；
- 已把两个备份复制到独立恢复目录并以只读方式打开、逐表核对：
  `restore_check.chat_matches_pre=true`、`restore_check.mastery_matches_pre=true`；
  逻辑快照（Notebook/PRS/events/attempts/state_json/revision/table counts）均与
  源一致。结果保存于 `pre_snapshot.json` 与 `backups/.../restore_check/`。

## 8. QCore 数据未变的证明

只读查询（`QCORE_DATABASE_URL`，未执行任何写操作）：

| 指标 | 同步前 | 同步后 |
|---|---|---|
| `qcore_questions` | 228,506 | 228,506 |
| `qcore_question_instances` | 228,506 | 228,506 |
| `qcore_revisions` | 246,164 | 246,164 |
| `alembic_version` | `9f4a1c2d3e5b` | `9f4a1c2d3e5b` |

前后完全一致。未触碰 QCore、LML、Preprocessing 及原始 JPG/PDF。

## 9. Git 状态未变的证明

| 仓库 | 分支 | HEAD（前后一致） |
|---|---|---|
| Root | `main` | `abe9fbc2fe852f8297da693511ee8bff938a9989` |
| DeepTutor | `aitutor/deeptutor-integration` | `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654` |
| Preprocessing | `main` | `5c3f4d388b01b38b9a06eafef7ae4cde1dd925f0` |

未 commit / push / reset / clean / stash；原有 dirty working tree 保留。本轮仅新增
上述生产代码/测试改动及报告与 run 产物；因本轮测试临时产生的根目录
`pytest-of-Kurtw`、`tmp2ytciq9n` 已按 AGENTS.md §9 归档到
`ARCHIVE/root-cleanup-2026-12-16/pytest-temp/`。

## 10. 已知限制及最终状态

1. **直接 `LearningStore.mutate` 维护脚本不经自动触发**：生产服务方法与生产 CLI
   已接入自动同步；若绕过它们直接改权威记录，需要显式执行 `sync-notebook --user <id>`
   做幂等重投影（本次 T2 即用该命令）。未新增后台常驻监控/自动重试守护进程
   （按最小范围约束；失败会显式返回 `failed[]`，重跑即恢复）。
2. **`QuizAttempt._legacy_result` 行为未改**：模型在反序列化时仍会把
   `result=None + is_correct 非空` 解释为确定性结果；本次同步已以
   `assessment_status` 为准规避该缺陷。live 中 5 条 needs_review 记录的存储值保持
   `result=None`（state_json SHA 未变）；后续如对该路径做其他权威写入，需注意该
   模型校验器可能把历史 `is_correct` 语义带出，建议另行评估（本轮未扩展范围）。
3. **`resolve_paper` 不重评已判分记录**：既有幂等设计只评分未判分/needs_review 项；
   “重新评分”通过权威纠正后由同步投影反射（测试覆盖）。未新增重评业务能力。
4. **投影刷新 `updated_at`**：既有 upsert 语义会对投影行刷新 `updated_at`；本轮 live
   仅 1 行语义字段变化，其余 833 行语义字段不变。
5. **2 个既有无关测试失败（Windows 环境）**：
   - `test_sqlite_store_migrates_legacy_chat_history_db`：测试内 `with sqlite3.connect(...)`
     未关闭连接，Windows 文件锁导致 `os.replace` 失败（与本轮改动无关）；
   - `test_old_submission_retry_cannot_overwrite_newer_answer`：两条记录默认
     `created_at` 在 Windows 时钟粒度下相同，按 `attempt_id DESC` 决胜时 `old > new`，
     导致 latest 选择错误（与本轮改动无关）。
   已在回归集合中排除并在失败日志中留档；未修改这两个既有测试。

## 验收记录

- MIMO 独立只读复核：通过（独立重建 834 条期望投影，零差异；独立重跑新增测试 9/9 通过）。
- Owner 终裁（2026-12-16）：**ACCEPTED**，任务正式验收通过并关闭；裁决口径为
  `ACCEPTED WITH DOCUMENTED LIMITATIONS`。
- 保留限制如上，不扩大处理：987 条历史 attempt 无 Manifest 投影信息（不纳入 834 全集）、
  `_legacy_result` 模型行为未改（同步侧已规避）、直接 `LearningStore.mutate` 需显式
  `sync-notebook`、834 行 `updated_at` 已刷新、2 个既有 Windows 环境测试失败另档。
- 工作区修改保留，未 commit/push；不再重复审查 Task 03 与 834 条投影。
