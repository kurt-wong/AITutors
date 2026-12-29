# AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01 — 生产重导方案（待授权）

- 日期：2026-12-08
- 状态：**PLAN ONLY — 未执行，等待 Owner 明确授权**
- 目标库：`qcore_six_subject_accept_01`（生产）
- 范围：隔离库已验证的 **22,718 units / 3,568 卷**（数学 15,997 / 语文 2,566 / 化学 4,216，unit 行口径）

---

## 1. 前置结论（已完成，只读）

| 检查 | 结果 |
|---|---|
| 与生产 Candidate 身份键冲突（`idempotency_key`） | **0** |
| 与生产 Instance 冲突（paper+题号+question_numbers，含/不含 section） | **0** |
| 隔离库恢复批 L2 | 56,056 块，block_fail 1、answer_fail 25（0.11%） |
| Student API（pilot） | 抽样 60/60 正常；恢复批选择题 0 选项 = 0 |
| 答案/选项 fail-closed | 全部 pending 有明确状态，不伪造 |

证据：`recon/production_conflicts.json`、`recon/recovered_fidelity.json`、`pilot` 库状态。

## 2. 风险与边界

1. 本次只**新增**题目，不修改任何既有 Question/Revision/State；不使用 SQL 直写业务表。
2. 图片/表格资产：本批 Manifest `image_assets` 为空（仅文本题）；不影响既有资产。
3. 16 卷会被 OCR↔PDF 截断门跳过（与 pilot 一致），跳过有日志。
4. 发布走既有 `approve_revision + publish_revision + append_state_snapshot`；失败即 fail-closed。
5. 回滚：新题可经状态机 `withdraw_publication` 撤回（保留历史，不删除）；灾难回滚用 `pg_dump` 恢复。

## 3. 执行步骤（授权后）

### Step 0 — 授权与备份
- Owner 明确授权本次生产写入与范围。
- `pg_dump -Fc qcore_six_subject_accept_01` 到 `Question Core/runs/grade10_exam_import_01/backups/`，记录 SHA256。
- 记录执行前 DELTA 基线：Questions / Revisions / Instances / Published（以 `qcore_state_history` 最新 snapshot 为准）。

### Step 1 — 生产 dry-run（不写库）
```powershell
$env:QCORE_DATABASE_URL = <生产 DSN>
python -m strict_adapter.generic_executor `
  --papers-file "Question Core/runs/grade10_exam_import_01/arch_nc_probe/papers.json" `
  --target-db qcore_six_subject_accept_01 `
  --out-dir ".../arch_nc_probe/out_prod_dryrun" `
  --dry-run
```
预期：`units_in 22,805 / mapped 22,805 / admitted 22,718 / map_failed 0 / ocr_source_defect 16 卷`（与 pilot 完全一致；任何偏差停止）。
注意：`generic_executor` 的禁写名单不含 `qcore_six_subject_accept_01`，但执行前必须再次人工确认 DSN 与 `--target-db` 一致。

### Step 2 — 正式 persist（只新增）
```powershell
python -m strict_adapter.generic_executor `
  --papers-file ".../papers.json" `
  --target-db qcore_six_subject_accept_01 `
  --out-dir ".../arch_nc_probe/out_prod_persist"
```
预期：`persist_committed ≈ 22,718`，`skipped_duplicate 0`（若出现重复，立即停止并审计，不继续发布）。
每 unit 通过 Candidate → Revision → Instance → State 链路；不使用直接 SQL。

### Step 3 — 发布（按 question_id 精确集合）
- 工具：`runs/grade10_exam_import_01/tools/publish_recovered.py`
  - 强制 `--expected-db` 与 `QCORE_DATABASE_URL` 的库名完全一致，否则拒绝；
  - 默认 dry-run，只有 `--execute` 才写；只发布 persist run 中 admitted 的 question_id；
  - `--rollback --execute` 走状态机撤回（不删除）。
- 生产命令（授权后）：
```powershell
python tools/publish_recovered.py `
  --persist-run ".../out_prod_persist/run_summary.json" `
  --expected-db qcore_six_subject_accept_01 --execute
```
- 已在 pilot 做过 dry-run 验证：`units 22,718 / published_before 22,716 / not_published 2`。

### Step 4 — 校验
1. DELTA：Questions +22,718、Revisions +22,718、Instances +22,718、Published +22,718（允许少量 revision 追加差异，逐条解释）。
2. 状态：抽样 50 题 latest snapshot = approved/published/complete；`qcore_state_history` 有完整快照链。
3. Student API：抽样九科各 5 题，题干/答案/解析可见；选择题 OptionItem 非空。
4. L2：抽样 50 题 Revision 文本块 ↔ canonical source；无静默丢字。
5. 既有 109,155 published 的状态快照在导入前后无变化（除本批新增）。

### Step 5 — 收尾
- 生成生产 DELTA 报告与失败清单（含原因），写入 `docs/architecture/`。
- 若发现异常：`withdraw_publication` 撤回本批新增；必要时 `pg_restore` 备份。

## 4. 不在本方案内

- 已发布 29,799 道图片选项题的表达修正（需契约决策 + 新 Revision）。
- 4,081 道无答案区题（需教师版配对）。
- DOCX 无配对 PDF 1,619 / DOC 361（需转换方案）。
- 扫描 PDF（当前环境网络不可达）。

## 5. 待 Owner 确认

1. 是否批准上述范围与步骤（22,718 新增、0 冲突、0 既有改动）。
2. 执行窗口（是否需暂停 Student API 写入；本方案为增量新增，理论上可在线执行）。
3. 失败处理口径（单题失败继续 vs 遇错即停；建议：单题失败记录并继续，整批异常即停）。
