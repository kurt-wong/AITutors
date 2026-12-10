# AITUTORS — QCore Question / Occurrence Identity Production Upgrade and Activation

- 任务：`AITUTORS-QCORE-QUESTION-OCCURRENCE-IDENTITY-PRODUCTION-UPGRADE-AND-ACTIVATION-01`
- 日期：2026-12-10
- 执行方：DSH
- 状态：**PRODUCTION ACTIVE — MIMO FINAL REVIEW PENDING**

## 1. Git 固化

### 1.1 仓库状态

| 仓库 | branch | before HEAD | after HEAD | remote |
|---|---|---|---|---|
| Root / Question Core | `main` | `e6c5fd2e0` | `53b277251` | `origin/main` = `53b277251` |
| DeepTutor | `aitutor/deeptutor-integration` | `7dab9a07a` | unchanged | fork branch already pushed |
| Preprocessing | `main` | `5c3f4d3` | unchanged | dirty preserved |

### 1.2 本次提交

```text
53b277251 feat(qcore): add question and occurrence identity remediation
```

包含：

- Question Identity / Occurrence Identity。
- Admission / Repository / Mapping 接入。
- Migration `8d3e5f6a7b21`。
- 自动化测试。
- 生产 Runbook、审计和候选材料。

推送：

```text
e6c5fd2e0..53b277251  main -> main
origin/main = 53b27725123c45ecc92cafef799062526d91fb41
```

未 force push；未提交 Preprocessing dirty、`corpus_stats.json`、DeepTutor untracked 工件、密钥、数据库、备份或临时测试数据。

## 2. 备份与恢复

- 备份路径：`D:\QCoreBackups\2026-12-10\qcore_before_8d3e5f6a7b21.dump`
- 文件大小：561,885,513 bytes
- SHA256：

```text
A4E2671C40DC881F534CD8A97587E44CD69E9DF93543A62A67A0F4B0521B4771
```

- `pg_dump` 退出码：0
- 恢复临时库：`qcore_upgrade_restore_check_20261210`
- `pg_restore` 退出码：0
- 恢复库与正式库计数一致：

```text
questions          228,506
revisions          246,164
instances          228,506
state_history      750,831
```

- 发布状态分布一致：

```text
published    228,930
unpublished    1,629
withdrawn     15,603
```

- 恢复演练持续时间约 2 分钟（含备份复制、createdb、pg_restore、计数比对）。

## 3. 正式 Migration

执行前：

```text
alembic_version = 7e8f9a0b1c2d
```

执行：

```text
alembic upgrade 8d3e5f6a7b21
```

结果：

```text
exit code = 0
alembic_version = 8d3e5f6a7b21
```

新增/验证：

```text
qcore_questions.content_fingerprint             present, nullable
qcore_question_instances.occurrence_fingerprint present, nullable
ix_revisions_content_hash                       present
uq_question_content_fingerprint                 present, partial unique
uq_instance_occurrence_fingerprint              present, partial unique
```

迁移后计数：

```text
qcore_questions             228,506
qcore_revisions             246,164
qcore_question_instances    228,506
```

没有历史行删除、ID 改写、内容改写或发布状态变化。历史 fingerprint 仍为 NULL（无批量回填）。

## 4. 部署与服务

- 部署代码 commit：`53b277251`
- QCore Student API 重启：`8811`，pid `38652`
- QCore assets：`8812` 保持运行
- Retrieval：`8810` 保持运行
- TSC：`8820` 保持运行
- DeepTutor backend/frontend：`18010`/`3782` 未重启
- LAN：`8668` 未重启

部署只重启了 QCore Student API（读取新 schema 的服务），没有全量重启整个平台。

状态：

```text
8811 QCore Student API        running
8810 Unified Retrieval        running
8812 QCore assets             running
8820 TSC                      running
8668 LAN                      running
18010 DeepTutor backend       running
3782 frontend                 running
```

## 5. 生产验证

### 5.1 数据完整性

```text
Questions          228,506
Revisions          246,164
QuestionInstances  228,506
orphan instances   0
orphan revisions   0
questions without instance 0
```

历史 fingerprint：

```text
question_fp_nonnull = 0
instance_fp_nonnull = 0
```

这是预期结果：Migration 不回填历史 22 万题；新生产题会写入 fingerprint，历史题走兼容 fallback。

### 5.2 Student API

```text
GET :8811 /student/questions?limit=1&offset=0          200
GET :18010 QCore proxy /student/questions               200
GET :8811 /student/questions/{id}                       200
```

响应契约未改变。

### 5.3 功能验证

身份行为在隔离数据库完成完整验证（69 passed），覆盖：

- 首次导入；
- 跨来源同题复用 Question + 新 Instance；
- 同来源同位置幂等；
- 同来源不同位置新 Instance；
- 内容/选项/图片不同不合并；
- 答案/解释变化不新建 Question；
- Admission 真实 Manifest 两个 fingerprint；
- 真实双线程并发 Question winner；
- Instance 冲突后真实 ID 回填；
- migration upgrade/downgrade；
- test target safety；
- Student API 只读回归。

生产环境不写入测试题目；生产验证主要是 migration、服务读取和历史数据完整性，避免污染题库。

## 6. 回归

最终相关测试集：

```text
69 passed
```

已知基线：

```text
D9 reimport: 4 passed / 5 failed
  root cause: synthetic aggregate lacks initial state history before publish
Invariants: 2 failed
  root cause: existing golden digest / answer-status contract baseline
```

没有新增针对 identity 路径的失败；没有修改断言或 golden digest 掩盖失败。

## 7. 历史候选保护

```text
4,019 groups
8,301 questions
8,324 revisions
4,282 potential diff
```

状态：

```text
CROSS_SOURCE_EQUIVALENCE_CANDIDATE
OWNER_REVIEW_ONLY
```

没有自动合并、删除或迁移任何历史 Question/Instance/Revision。

## 8. 回滚材料

- 升级前备份与 SHA256 已保留。
- 恢复到临时库已验证。
- Migration downgrade 已隔离演练。
- Application rollback 与 DB restore 方案见：
  `docs/operations/AITUTORS-QCORE-QUESTION-OCCURRENCE-IDENTITY-PRODUCTION-UPGRADE-RUNBOOK.md`

注意：downgrade 会丢失升级后新写入的 fingerprint 数据；不得视为无损回滚。

## 9. 最终状态

```text
GIT COMMIT             = PASS
GIT PUSH               = PASS
BACKUP                 = PASS
RESTORE DRILL          = PASS
PRODUCTION MIGRATION   = PASS
CODE DEPLOYMENT        = PASS
DATA INTEGRITY         = PASS
IDENTITY TESTS         = PASS
CONCURRENCY TESTS      = PASS
STUDENT API            = PASS
REGRESSION             = NONE NEW / BASELINE DOCUMENTED
MIMO FINAL REVIEW      = PENDING
PRODUCTION STATUS      = ACTIVE — AWAITING MIMO
```

## 10. 残余限制

1. 历史 fingerprint 全 NULL，历史跨来源同题只能通过 exact content hash fallback 或 source anchor 兼容；不自动归并。
2. 4,019 组历史候选不合并。
3. D9/invariants 既有基线失败保留原证据。
4. 未运行全量 QCore 测试；仅运行本任务相关回归集。
5. 生产并发身份行为未用真实题库做压测；并发测试在隔离库执行。
6. 备份恢复演练未使用完整生产副本做全部历史抽样，但恢复库计数和发布分布已比对一致。
