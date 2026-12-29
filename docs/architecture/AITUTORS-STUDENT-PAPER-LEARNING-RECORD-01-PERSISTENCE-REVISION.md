# AITUTORS-STUDENT-PAPER-LEARNING-RECORD-01 — 落库口径修订与写入结果

- 日期：2026-12-13
- 执行：DSH；复核：MIMO（只读）
- 状态：**draft + store 已按 Owner 表修订，测试通过；Owner 放行后已写入 Jojo 学习记录并只读核对通过**
- 前置：PILOT DRAFT（ACCEPTED WITH DOCUMENTED LIMITATIONS）；本令只改「怎么落库」
- 写入命令：`store <draft> --user u_e02297ea16394d7a96f3adf051ade093 --apply`（见 §6 的偏离说明）

## 1. 口径落地（18 题）

plan 输出（原文见 §5）：**13 correct（1–10、11、13、17）+ 5 错（12、14、15、16、18）= 18**。

| 题 | draft（修订后） | plan 结果 | 进错题本 | 备注 |
| --- | --- | --- | --- | --- |
| Q1–Q10 | grade=correct，basis=`section_check_inferred`，needs_review=**false** | correct | 否 | 整段勾=全对；notes 写明 Owner ruling |
| Q11、Q13、Q17 | correct，`human_review` | correct | 否 | 不变 |
| Q12、Q18 | incorrect，`human_review` | incorrect | 是 | 明确错 |
| Q16 | **partial**（`human_review`，score_delta=-2） | partial | 是 | Owner 允许「等价半错」；有扣分即重练，未记 correct |
| Q14、Q15 | **incorrect**，basis=**`red_mark_unreadable`**，needs_review=false | incorrect | 是 | 备注：`red mark unreadable; recorded as needs-practice per Owner rule (2026-12-13); not a teacher fail mark` |

错题本 = **12、14、15、16、18 共 5 题**（按勘误钉死，未拆第 6 条）。

## 2. 代码改动（仅 `student_paper` 落库层）

| 文件 | 改动 |
| --- | --- |
| `deeptutor/services/student_paper/store.py` | 删除 `_is_storable` 与 ungraded 分支；新增 `resolve_grade()` 实现 Owner 表；`_record_question` 对所有题写 QuizAttempt+Evidence+SRS，错/半错/看不清/未确认都写 ErrorRecord；`visual_context` 增加 `unreadable`/`needs_practice`/`review_note`；feedback 按 basis 分流，`red_mark_unreadable` 不再出现「teacher red pen」措辞；新增 `StudentPaperStore.planning()`（不打开记录即可 plan/干跑）与 `database_path()`；`RecordPlan` 增加 `needs_practice` |
| `deeptutor/services/student_paper/models.py` | Grade / `grade_basis` / `needs_review` 文档字符串改为「draft 状态，store 一律落库」的口径 |
| `deeptutor/services/student_paper/__main__.py` | 新增 `--user <account id>`；`plan` 打印目标库路径并在缺省时提示会落 admin；`store --apply` **缺少 `--user` 时拒绝执行（exit 2）**；`plan`/干跑不再构造 store |

`resolve_grade` 的优先级（为什么这样排）：

1. `grade_basis∈{no_readable_mark, red_mark_unreadable}` 或 `grade=needs_review` → **incorrect + 不可辨认备注 + ErrorRecord**；
2. `grade_basis` 以 `section_check` 开头 → 按 draft 的 grade 落（整段勾已由 Owner 裁为全对，不再是「未确认推断」）；
3. 其他 `needs_review=true`（如 `auto_hint:*`）→ **incorrect + 未确认备注 + ErrorRecord**（不再产生 ungraded 行）；
4. 普通 grade → 原样落库。

由此**不存在**「看不清 → ungraded 且不进错题本」的路径（这正是本令第 2 条要求的收窄）。

### 2.1 一处必要偏离，请 Owner 知悉

`store --apply` 现在**必须**带 `--user`。原因：`StudentPaperStore()` 用 `LearningStore()`，无请求上下文时 scope 解析到 **admin** 库
（`data/user/workspace/learning/mastery/mastery.sqlite3`）。若照原命令 `store <draft> --apply` 执行，会写进 admin 而不是 Jojo。
实测：无 `--user` 时 exit 2、两个 mastery 库 SHA 均未变。

放行后的命令因此是：

```powershell
cd D:\Project\AITutors\DeepTutor
.\.venv\Scripts\python.exe -m deeptutor.services.student_paper store `
  "..\Question Core\runs\jojo_student_paper_01\draft\math_draft.json" `
  --user u_e02297ea16394d7a96f3adf051ade093 --apply
```

## 3. draft 改动（就地修订，不重跑 OCR/红笔）

脚本：`Question Core/runs/jojo_student_paper_01/draft/revise_owner_ruling.py`（幂等；二次运行 `changed: 0`）。
修订前副本：`draft/math_draft.pre-owner-ruling.json`（原 51,349 B，2026-12-12 17:00）。

**共 12 处变更：**

| 范围 | 前 | 后 |
| --- | --- | --- |
| Q1–Q10（10 处） | grade=correct，`section_check_inferred`，needs_review=**true**，note「inferred from a section-level red tick; confirm per question」 | needs_review=**false**，note 改为「section-level red tick covers the whole block (Owner ruling 2026-12-13: entire-block tick = all 10 correct)」 |
| Q14、Q15（2 处） | grade=**needs_review**，basis=`no_readable_mark`，needs_review=true | grade=**incorrect**，basis=**`red_mark_unreadable`**，needs_review=**false**，notes 增加不可辨认备注 |

未改：Q11–13、Q16–18 的 grade/basis；`grade_counts` 由 `{correct:13, incorrect:2, needs_review:2, partial:1}` 更新为 `{correct:13, incorrect:4, partial:1}`。
`pipeline.py` 未改（本令不重做 draft 生成）；即使将来重新 `build`，`resolve_grade` 的 `section_check*` 分支仍会把整段勾落为 correct，不会回退。

## 4. 测试

```
pytest tests/services/test_student_paper_*.py -q   → 42 passed（原 37）
pytest tests/services -k "student_paper or mastery" → 179 passed, 1 skipped
```

**新增 5 个**：整段勾 10 题全对且无错题；Q14/Q15 形态（incorrect+ErrorRecord+非教师判错备注）；18 题全部有记录（attempt/evidence/SRS 各 18）；错题本恰为 12/14/15/16/18；二次 apply 幂等（18 skipped、attempts 18、errors 5）。

**因口径变更而修改的既有断言（4 个用例，逐条列明）：**

| 用例 | 原断言 → 新断言 | 原因 |
| --- | --- | --- |
| `test_record_paper_writes_attempt_evidence_error_and_review_state` | graded 3→4、ungraded 1→0、errors 2→3；Q4 `is_correct None→False`、`result None→"incorrect"`；evidence[4] `ungraded→incorrect`、`quality None→0.0`；Q4「不进 SRS」→「进 SRS」 | needs_review 不再产生 ungraded 行（本令第 2 条） |
| `test_dry_run_writes_nothing` | graded 1→2、ungraded 1→0；新增 errors=1、needs_practice=1 | 同上 |
| `test_plan_lists_each_question_without_touching_the_store` | `plan[1]["graded"] False→True`，并新增 result/needs_practice/error 断言 | 同上 |
| `test_unconfirmed_hint_is_stored_as_ungraded` → 重命名 `test_unconfirmed_hint_is_recorded_as_needs_practice` | graded 0→1、ungraded 1→0、errors 0→1、needs_practice 0→1；`is_correct None→False`；「无错题」→「1 条错题」；「不进 SRS」→「进 SRS」 | 同上 |

没有为了让测试变绿而放宽任何与 Owner 表无关的断言。

## 5. plan 输出（18 行，未写库）

```
target: D:\Project\AITutors\DeepTutor\data\users\u_e02297ea16394d7a96f3adf051ade093\user\workspace\learning\mastery\mastery.sqlite3
Q1   correct    error=False needs_practice=False intended=correct   basis=section_check_inferred   id=jojo-math-2026-09-23:q1
Q2   correct    error=False needs_practice=False intended=correct   basis=section_check_inferred   id=jojo-math-2026-09-23:q2
Q3   correct    error=False needs_practice=False intended=correct   basis=section_check_inferred   id=jojo-math-2026-09-23:q3
Q4   correct    error=False needs_practice=False intended=correct   basis=section_check_inferred   id=jojo-math-2026-09-23:q4
Q5   correct    error=False needs_practice=False intended=correct   basis=section_check_inferred   id=jojo-math-2026-09-23:q5
Q6   correct    error=False needs_practice=False intended=correct   basis=section_check_inferred   id=jojo-math-2026-09-23:q6
Q7   correct    error=False needs_practice=False intended=correct   basis=section_check_inferred   id=jojo-math-2026-09-23:q7
Q8   correct    error=False needs_practice=False intended=correct   basis=section_check_inferred   id=jojo-math-2026-09-23:q8
Q9   correct    error=False needs_practice=False intended=correct   basis=section_check_inferred   id=jojo-math-2026-09-23:q9
Q10  correct    error=False needs_practice=False intended=correct   basis=section_check_inferred   id=jojo-math-2026-09-23:q10
Q11  correct    error=False needs_practice=False intended=correct   basis=human_review             id=jojo-math-2026-09-23:q11
Q12  incorrect  error=True  needs_practice=False intended=incorrect basis=human_review             id=jojo-math-2026-09-23:q12
Q13  correct    error=False needs_practice=False intended=correct   basis=human_review             id=jojo-math-2026-09-23:q13
Q14  incorrect  error=True  needs_practice=True  intended=incorrect basis=red_mark_unreadable      id=jojo-math-2026-09-23:q14  note='red mark unreadable; recorded as needs-practice per Owner rule (2026-12-13); not a teacher fail mark'
Q15  incorrect  error=True  needs_practice=True  intended=incorrect basis=red_mark_unreadable      id=jojo-math-2026-09-23:q15  note='red mark unreadable; recorded as needs-practice per Owner rule (2026-12-13); not a teacher fail mark'
Q16  partial    error=True  needs_practice=False intended=partial   basis=human_review             id=jojo-math-2026-09-23:q16
Q17  correct    error=False needs_practice=False intended=correct   basis=human_review             id=jojo-math-2026-09-23:q17
Q18  incorrect  error=True  needs_practice=False intended=incorrect basis=human_review             id=jojo-math-2026-09-23:q18

18 questions: correct=13, incorrect=4, partial=1
errors (error book): 5  needs_practice: 2
```

干跑结果：`{"graded": 18, "ungraded": 0, "errors": 5, "needs_practice": 2, "skipped": 0, "conflicts": []}`。

## 6. apply 执行结果（Owner 已放行，2026-12-13）

### 6.1 写入前

| 检查 | 结果 |
| --- | --- |
| 一致性备份 | `backup_database` → `D:\AITutors-backups\deeptutor\sqlite-reliability-20261212\student-paper-apply-20261213\jojo-mastery-pre-apply.db`；`verified=true`、`quick/integrity=ok`、`mastery_paths=3`、`journal_mode=delete`、SHA256 `8e4879d6…` |
| draft 副本 | 同目录保存 `math_draft.applied-source.json` 与 `math_draft.pre-owner-ruling.json` |
| Jojo `mastery.sqlite3` | SHA256 `387141d3…`，mtime 2026-12-12 15:14:23；`mastery_paths` 3 行（全 `topic_*`），attempts/evidence/errors 均为 0 |
| admin `mastery.sqlite3` | `a9045bc8…`（与 T4 备份一致），未参与 |
| 无 `--user` 的 `--apply` | exit 2 拒绝执行，两库 SHA 未变 |

### 6.2 写入

```
target: ...\u_e02297ea16394d7a96f3adf051ade093\user\workspace\learning\mastery\mastery.sqlite3
{"graded": 18, "ungraded": 0, "errors": 5, "needs_practice": 2, "skipped": 0, "conflicts": []}
```

### 6.3 写入后只读核对（`verify_after_apply.py`，12/12 项通过）

| 检查 | 结果 |
| --- | --- |
| QuizAttempt | **18**（1–18 全部有记录） |
| LearningEvidence | **18** |
| ErrorRecord | **5** — 恰为 q12、q14、q15、q16、q18 |
| repetition_states | **18** |
| correct 集合 | 1–11、13、17 ✅ |
| Q14/Q15 | `result=incorrect`、`grade_basis=red_mark_unreadable`、`unreadable=true`、feedback 含 `not a teacher fail mark` |
| Q16 | `partial`（未记 correct），进错题本 |
| `mastery_paths` 行 | 3 → **4**（新增 `student-papers`，原 `topic_*` 3 行保留） |
| `mastery_learning_evidence` 表 | **18**（其余既有 topic 行不受影响） |
| `mastery_topic_meta` | 3 → 4（新路径的元数据行；既有 topic 不变） |
| `mastery_events` | 17 → 20（事件流：路径创建 + 两次 `evidence.recorded`，非重复记录） |
| 文件大小 | 245,760 → 368,640 B（18 条 evidence + 新路径行） |

### 6.4 幂等复核

同一条 `store … --apply` 再执行一次：`{"graded": 0, "skipped": 18, "errors": 0, "needs_practice": 0}`；再次只读核对仍是 18 attempts / 18 evidence / 5 errors / 18 SRS，**无重复写入**。
`mastery_events` 由 17 → 20（事件日志多出两条 `evidence.recorded` 与一条路径创建事件），属于事件流，不是重复记录。

### 6.5 未受影响

- admin `mastery.sqlite3` SHA256 仍为 `a9045bc8…`（写入前后一致）。
- 未写 PostgreSQL / QCore；未改 Question Core 任何数据。
- 运行中的正式后端写入前后 `/api/health` 均为 `200 ready`，三项检查 ok。
- 未 commit、未 push。

## 7. 限制与说明

- `RecordPlan.ungraded`、`records()["assessment_status"]` 等字段保留以兼容既有调用方，但本口径下 `ungraded` 恒为 0。
- Q16 以 `partial` 落库（Owner 允许「等价半错」），因此结果分布是 `correct=13 / incorrect=4 / partial=1`，错题本 5 条。
- `grade_basis` 保留 `section_check_inferred` 而不改写为 `section_check`：保留「当年是推断」的事实，同时由 needs_review=false + Owner ruling note 表达「现已裁定」。
- 未 commit / 未 push；未触碰 OCR、红笔参数、layout、QCore、mastery 路径结构、T0–T4 与运行环境整理。
