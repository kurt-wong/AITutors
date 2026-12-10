# Identity Remediation — Test Evidence

- 日期：2026-12-10
- 测试数据库：`qcore_answer_fidelity_03_pgtest`（隔离）
- 迁移测试数据库：`qcore_answer_fidelity_03_pgtest_migrate`（隔离）
- 正式数据库：未连接写操作

## 1. 相关测试集

命令（密码由环境变量注入，未记录）：

```text
pytest -q \
  tests/test_question_identity.py \
  tests/persistence/integration/test_question_occurrence_identity.py \
  tests/strict_adapter/test_admission_identity.py \
  tests/persistence/integration/test_pg_migration.py \
  tests/persistence/integration/test_safety.py \
  tests/strict_adapter/test_student_api.py \
  tests/test_idempotency.py \
  tests/test_question_revision.py
```

结果：

```text
69 passed
```

覆盖：

- canonical question fingerprint；
- occurrence fingerprint；
- 跨来源 Question 复用；
- 多 Instance；
- 同来源同位置幂等；
- 同来源不同位置；
- 不同内容/选项/图片不合并；
- 答案变化不新建 Question；
- 真实双线程 Question 并发创建；
- Instance 唯一冲突和 ID 回填；
- Admission 真实 Manifest；
- migration upgrade/downgrade；
- test target allowlist；
- Student API 只读回归。

## 2. D9 既有失败

```text
tests/persistence/integration/test_d9_reimport.py
4 passed / 5 failed
```

失败点在：

```text
_publish_revision()
  → append_state_snapshot()
  → "initial state must be not_ready/pending_review and unpublished"
```

测试设备的 synthetic aggregate 没有初始 state history，却在测试中直接发布；该路径不经过 Question/Occurrence identity 修改。保留原失败，不修改断言。

## 3. Invariants 既有失败

```text
tests/test_invariants.py
2 failed

TestN9GoldenAggregateDigest::test_aggregate_digest_is_stable
TestF2MultiTypeDeclaredValueMatching::test_composite_missing_sub_answer_rejected
```

`TestN9` 的差分为既有 `answer_status` / `explanation_status` 字段与新 golden 不一致；不是 identity 字段导致。
`TestF2` 是既有多类型 declared value 校验基线。均未修改断言。

## 4. 迁移

```text
tests/persistence/integration/test_pg_migration.py
7 passed
```

演练：

```text
downgrade base
upgrade head
inspect new columns/indexes
downgrade 7e8f9a0b1c2d
upgrade head
```

正式数据库：

```text
alembic_version = 7e8f9a0b1c2d
```

未执行正式迁移。

## 5. Test target safety

```text
tests/persistence/integration/test_safety.py
6 passed
```

拒绝了：

```text
qcore_dev_test
qcore_g4_final_01
qcore_six_subject_accept_01
port 5432
非 localhost host
expected database mismatch
```

当前 shell 的用户环境变量仍为：

```text
QCORE_TEST_DATABASE_URL=qcore_dev_test
```

但本任务所有写测试均显式覆盖到 allowlist 数据库；该变量不是仓库 `.env`/pytest 配置写入，未找到仓库脚本来源。保留原环境，不修改。

## 6. Student API 只读冒烟

```text
GET http://127.0.0.1:8811/student/questions?limit=1&offset=0          200
GET http://127.0.0.1:18010/api/.../qcore/proxy/student/questions        200
GET http://127.0.0.1:8811/student/questions/000030bd-...               200
```

未修改 API 契约。

## 7. 生产隔离

```text
Questions          228,506
Revisions          246,164
QuestionInstances  228,506
```

服务进程未重启。
