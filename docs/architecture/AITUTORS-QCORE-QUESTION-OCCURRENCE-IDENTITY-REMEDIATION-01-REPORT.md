# AITUTORS — QCore Question / Occurrence Identity Remediation

- 任务：`AITUTORS-QCORE-QUESTION-OCCURRENCE-IDENTITY-REMEDIATION-01`
- 日期：2026-12-10
- 范围：未来生产链代码、隔离测试、历史候选分析
- 生产部署：**未部署**
- Git：**未 commit / 未 push**

## A. 最终结论

已完成：

1. Question Identity 与 Occurrence Identity 分离的代码实现。
2. `admission.admit()` 生成并携带 question fingerprint 与 occurrence fingerprint。
3. `persist_mapping()` 接入两阶段解析：跨来源复用 Question，新建/复用 Instance。
4. 已存在 Question 新增 Instance 的正式 Repository 路径。
5. 同一来源同位置幂等、同一来源不同位置新增 Instance。
6. 内容/选项/公式/图片结构不同不自动合并。
7. 历史 qk2 行兼容读取；已有 Question 可通过同 content hash 兼容查找新增 Instance。
8. 迁移代码与隔离测试。
9. 4,019 组历史候选离线分析材料。

未执行：

- 正式 QCore 数据库迁移。
- 正式服务重启或部署。
- 历史 Question 合并。
- Git commit / push。
- 全量历史生产重跑。

当前状态是：**未来生产链代码已具备两阶段身份模型，但尚未部署；历史归并仅分析。**

## B. 原始问题与根因

原 `qk2`：

```text
identity_version
paper_segment_id
section_id
question_numbers
source_hash
```

代码：

```text
question_core/contracts/v1/idempotency.py
  IdentityAnchor
  derive_identity_key()

strict_adapter/mapper.py
  identity_key_scheme = "qk2_source_anchor"
```

`qk2` 是来源出现身份，不是逻辑题目身份。

原 `persist_mapping()`：

```text
repo.list_instance_slots(paper_id, segment)
  → resolve_identity()
  → 仅同 source/segment
```

没有跨来源 Question 查询，也没有生产 `add_instance()` 调用。因此：

- 不同来源同题各自创建 Question；
- Question:Instance 为 1:1；
- 历史 4,019 组同 content hash 题被拆成 8,301 个 Question；
- 112,020 账本中 A=109,499、B=0、C=2,521；不是“Duplicate 删除 Instance”，而是**跨来源身份不可见**。

## C. 新身份模型

### Question Identity

新代码：

```text
question_core/contracts/v1/question_identity.py
  canonical_question_fingerprint()
```

计算范围：

- stem / options / materials；
- text / math / chemical / table blocks；
- image asset content hash（必须存在）；
- composite parent/child 结构；
- question body 顺序与选项顺序。

排除：

- source_document_id；
- PDF hash；
- paper_segment_id；
- section_id；
- printed_number；
- 行号；
- local_id / source_label / asset storage path；
- answers / explanation。

保守规则：

- 图片无 content hash → `None`，不自动复用；
- 无法安全建立结构等价 → 不合并；
- 只接受精确 canonical fingerprint，不做语义相似合并。

### Occurrence Identity

```text
question_core/contracts/v1/question_identity.py
  occurrence_fingerprint()
```

组成：

```text
question_id
source_document_id
paper_segment_id
normalized section
question_numbers
ordinal
```

同一来源同位置幂等；不同来源必为不同 fingerprint；同一来源不同位置通过 ordinal/来源位置区分。

### 两阶段解析

```text
Question Identity
  → fingerprint lookup（跨来源）
  → legacy source anchor fallback
  → legacy exact content_hash fallback（只允许不同来源）
  → CREATE / REUSE Question

Occurrence Identity
  → occurrence fingerprint lookup
  → legacy (question_id, source_document_id, ordinal) lookup
  → source resolver fallback
  → CREATE / REUSE Instance
```

## D. 实际代码调用链

正式 Admission：

```text
strict_adapter/admission.py:admit()
  → canonical_question_fingerprint(content)
  → QuestionIdentity(content_fingerprint=...)
  → occurrence_fingerprint(question_id, source, segment, section, numbers, ordinal)
  → QuestionInstance(occurrence_fingerprint=...)
```

正式持久化：

```text
strict_adapter/ingest.py:persist_mapping()
  → canonical_question_fingerprint(new_revision.content)
  → repo.find_question_id_by_content_fingerprint()
  → fallback repo.list_instance_slots()/resolve_identity()  [historical qk2]
  → fallback repo.find_question_id_by_content_hash()       [historical exact content]
  → 若复用 Question：
      latest revision comparison
      → 同内容：复用 latest
      → 不同内容：append Revision
  → occurrence_fingerprint(existing question_id, ...)
  → repo.find_instance_by_occurrence_fingerprint()
  → repo.find_instance_by_slot()                           [historical]
  → repo.ensure_instance_id()                                 [new production path]
  → candidate audit save
```

关键 Repository：

```text
QuestionCoreRepository.find_question_id_by_content_fingerprint()
QuestionCoreRepository.find_instance_by_occurrence_fingerprint()
QuestionCoreRepository.find_question_id_by_content_hash()
QuestionCoreRepository.find_instance_by_slot()
QuestionCoreRepository.ensure_instance_id()
```

`ensure_instance_id()` 使用 SAVEPOINT，唯一约束冲突时重新查询实际胜出的 Instance 并返回其真实 ID；`persist_mapping()` 把该 ID 写入 audit record。不会在冲突后留下半完成 Instance。

## E. 数据模型与迁移

新增迁移：

```text
migrations/versions/8d3e5f6a7b21_question_occurrence_identity.py
```

变更：

```text
qcore_questions
  + content_fingerprint TEXT NULL
  + partial unique index uq_question_content_fingerprint

qcore_question_instances
  + occurrence_fingerprint TEXT NULL
  + partial unique index uq_instance_occurrence_fingerprint

qcore_revisions
  + index ix_revisions_content_hash
```

- 全部为 nullable 新增列/索引；不重写历史行；
- 历史 qk2 行继续可读；
- 未对正式数据库执行迁移；
- 隔离测试库已执行 upgrade/downgrade 验证。

## F. 测试报告

隔离数据库：

```text
QCORE_TEST_DATABASE_URL = .../qcore_answer_fidelity_03_pgtest
QCORE_MIGRATION_TEST_DATABASE_URL = .../qcore_answer_fidelity_03_pgtest_migrate
```

核心测试：

```text
tests/test_question_identity.py
tests/persistence/integration/test_question_occurrence_identity.py
tests/strict_adapter/test_admission_identity.py
tests/persistence/integration/test_pg_migration.py
tests/persistence/integration/test_safety.py
tests/strict_adapter/test_student_api.py
tests/test_idempotency.py
tests/test_question_revision.py
```

结果：

```text
69 passed
```

覆盖：

- Case A 首次导入（committed_new）；
- Case B 不同 Source Document 同题 → 同一 Question + 新 Instance；
- Case C 同来源同位置 → skipped_duplicate；
- Case D 同来源不同位置 → 新 Instance；
- 内容变化 → 不合并；
- 不同答案/解析 → 同 Question，Revision 变化，Instance 不增；
- 历史 qk2 无 fingerprint → 同 content hash fallback + 新 Instance；
- occurrence savepoint 冲突 → 不重复插入；
- 真实双线程并发 Question 创建 → 一个 winner，两个 Instance，同一 Question；
- Instance ID 回填到 persist record / audit；
- 测试目标 allowlist 拒绝 `qcore_dev_test`、正式库、错误 host/port；
- Admission 真实 Manifest 生成两个 fingerprint；
- migration upgrade/downgrade；
- Student API 仅读回归。

未通过但**非本任务引入**：

```text
tests/persistence/integration/test_d9_reimport.py
  4 passed / 5 failed
```

失败点在测试夹具的发布状态：`_publish_revision()` 使用没有初始 state history 的 synthetic aggregate，触发既有 `initial state must be not_ready/pending_review and unpublished`；不是两阶段身份路径。保留原始失败证据，不修改测试断言。

```text
tests/test_invariants.py
  2 failed
```

失败为既有 golden digest/answer-status 契约基线问题，未因本任务修改断言。

## G. 历史候选分析

已生成：

```text
docs/architecture/AITUTORS-QCORE-CROSS-SOURCE-MERGE/
  cross_source_question_merge_candidates.csv
  cross_source_question_merge_evidence.jsonl
  cross_source_question_merge_summary.md
```

结果：

```text
groups         = 4,019
questions      = 8,301
revisions      = 8,324
potential diff = 4,282
```

当前分类：

```text
CROSS_SOURCE_EQUIVALENCE_CANDIDATE = 4,019
risk low                       = 4,019
```

分类依据：

- 同一 `content_hash`；
- canonical question fingerprint 一致；
- 无 answer/explanation/option/formula/image/subquestion 差异证据。

这些仍然只是 **Owner review candidates**，没有执行正式合并。

20 组样本：

```text
docs/architecture/AITUTORS-QCORE-CROSS-SOURCE-SAMPLES-01.jsonl
```

## H. 学生使用安全证明

执行前后生产 QCore：

```text
Questions          228,506
Revisions          246,164
QuestionInstances  228,506
```

未发生变化。

服务：

```text
8811 QCore Student API       running
8810 Unified Retrieval       running
8812 QCore assets            running
8820 TSC                     running
8668 LAN entry               running
18010 DeepTutor backend      running
3782 frontend                running
```

本任务未重启/停止/部署任何服务。

约定：

```text
PRODUCTION QCORE WRITES = 0
STUDENT SERVICE RESTARTS = 0
STUDENT API CONTRACT CHANGES = 0
HISTORICAL QUESTION DATA CHANGES = 0
```

所有 Admission / Repository 写测试均指向隔离数据库；没有对正式 QCore 执行 INSERT/UPDATE/DELETE/DDL/迁移。

测试库检查：

- `QCore/tests/persistence/integration/safety.py` 使用精确 allowlist：
  `qcore_answer_fidelity_03_pgtest`、`qcore_answer_fidelity_03_pgtest_migrate`、`qcore_ge01_test`；
- 只允许 `127.0.0.1/localhost:55432`、`qcore_app`、PostgreSQL 16；
- 测试启动前 fail closed；
- 新增 `test_safety.py` 验证 `qcore_dev_test`、`qcore_g4_final_01`、`qcore_six_subject_accept_01`、错误 host/port 均拒绝；
- 当前进程/用户环境变量 `QCORE_TEST_DATABASE_URL` 仍为 `qcore_dev_test`，但没有测试使用它；
  本任务所有写测试显式覆盖为 allowlist 数据库。
- 该环境变量不是由仓库 `.env`/pytest 配置写入，未找到仓库脚本来源；保留原环境状态，不擅自改动。
- 未发现本任务期间对非 allowlist 数据库执行写入。

## H2. 迁移演练

在隔离数据库执行：

```text
alembic downgrade base
alembic upgrade head
verify columns/indexes/history
alembic downgrade 7e8f9a0b1c2d
verify structure restored
alembic upgrade head
```

结果：

```text
tests/persistence/integration/test_pg_migration.py  7 passed
```

生产数据库仍为：

```text
alembic_version = 7e8f9a0b1c2d
```

未执行正式迁移。

## I. Git 状态

- Root HEAD：`e6c5fd2e0`（本任务前）
- DeepTutor：未改动
- Preprocessing：原有 dirty 保留
- 本任务变更：**未 commit / 未 push**

修改：

```text
Question Core/question_core/contracts/v1/__init__.py
Question Core/question_core/contracts/v1/question.py
Question Core/question_core/persistence/models.py
Question Core/question_core/persistence/repository.py
Question Core/strict_adapter/admission.py
Question Core/strict_adapter/ingest.py
```

新增：

```text
Question Core/question_core/contracts/v1/question_identity.py
Question Core/migrations/versions/8d3e5f6a7b21_question_occurrence_identity.py
Question Core/tests/test_question_identity.py
Question Core/tests/strict_adapter/test_admission_identity.py
Question Core/tests/persistence/integration/test_question_occurrence_identity.py
docs/architecture/AITUTORS-QCORE-CROSS-SOURCE-OCCURRENCE-LOSS-AUDIT-01.md
docs/architecture/AITUTORS-QCORE-CROSS-SOURCE-SAMPLES-01.jsonl
docs/architecture/AITUTORS-QCORE-CROSS-SOURCE-MERGE/
```

## J. 已知限制

1. **正式迁移未执行**：部署前必须在维护窗口运行 `8d3e5f6a7b21`。
2. **历史 Question 无 fingerprint**：只能通过 source anchor 或 exact content hash 兼容；不同答案/解析的历史同题不能自动识别，保持独立。
3. **历史归并未执行**：4,019 组仍是候选。
4. **并发**：Instance 使用 partial unique index + `ensure_instance_id()` savepoint 回填；Question 创建使用 savepoint + winner 重查；并发测试通过，但全库级压力测试未做。
5. **D9/invariants 既有测试失败**：已保留证据，未通过改测试掩盖。
6. **未跑全量 QCore 测试**：仅运行与本任务、Admission、Persistence、Student API、Migration 直接相关的测试集。
7. **迁移数据演练规模有限**：隔离库完成结构 upgrade/downgrade，但未复制完整 228k/246k 生产数据集；正式升级前的备份恢复抽查必须在 Runbook 阶段完成。
8. **exact content hash 多命中**：`find_question_id_by_content_hash()` 返回 `None` 并 fail closed，不做激进合并。

## K. 生产升级 Runbook

已生成：

```text
docs/operations/AITUTORS-QCORE-QUESTION-OCCURRENCE-IDENTITY-PRODUCTION-UPGRADE-RUNBOOK.md
```

测试原始证据：

```text
docs/architecture/AITUTORS-QCORE-QUESTION-OCCURRENCE-IDENTITY-TEST-EVIDENCE.md
```

Runbook 明确：

- 唯一顺序：备份 → 停服务 → migration → 部署新代码 → 启动；
- 备份恢复必须恢复到临时库抽查；
- 应用回滚、migration downgrade、备份恢复三者分开；
- 成功/失败标准与只读 Student API 冒烟；
- 正式升级预计维护窗口 90 分钟（以本任务迁移演练为依据，首次仍按实际观察）。

## L. 最终裁决建议

**READY WITH DOCUMENTED NON-BLOCKING LIMITATIONS**

可进入 MIMO 终核和正式升级窗口安排；但限制必须随升级记录：

1. 正式数据库仍是 `7e8f9a0b1c2d`，尚未执行 migration。
2. 历史 4,019 组仅分析；未合并。
3. 历史无 fingerprint 的同题仅支持 source anchor/exact content hash 兼容；不同答案/解析的历史题不自动合并。
4. 测试库当前 shell 环境仍存在 `QCORE_TEST_DATABASE_URL=qcore_dev_test` 的外部环境变量；测试代码已 fail closed，但正式执行测试前应清除或覆盖此变量。
5. D9/invariants 既有失败保持原证据，不作为本次 PASS。
6. 未跑全量 QCore 测试；本任务相关测试集 69 passed。

## N. MIMO Closing Matrix

| MIMO 提醒 | 状态 | 证据 |
|---|---|---|
| Question 并发创建恢复 | FIXED | `persist_mapping` savepoint + winner re-query; 2-thread test |
| Instance 冲突 audit 回填 | FIXED | `ensure_instance_id()` returns winner ID; record `instance_id` assertions |
| 测试库 allowlist | HARDENED | `test_safety.py` 6 pass; rejects dev/prod/mixed host |
| D9/invariants 根因 | DOCUMENTED | failure at synthetic state-history fixture; no assertion weakening |
| Migration upgrade/downgrade | REHEARSED | `test_pg_migration.py` 7 pass; production remains old version |
| 4,019 候选命名 | RENAMED | `CROSS_SOURCE_EQUIVALENCE_CANDIDATE`; no production merge |
| 正式升级顺序 | DOCUMENTED | Runbook: backup → stop → migration → code → verify |
| 旧库 + 新代码 | DOCUMENTED LIMITATION | new code requires new nullable columns; Runbook forbids reverse order |
| 备份恢复证据 | RUNBOOK REQUIREMENT | must restore to temp DB before upgrade; not executed in this round |
| Git | UNCHANGED | no commit / no push |

## MIMO 复核重点

1. 检查 `question_identity.py` 的 canonical 规则是否排除 source/位置字段。
2. 检查 `admission.admit()` 是否真正写入两个 fingerprint。
3. 检查 `persist_mapping()` 是否能在 fingerprint 命中后走 `ensure_instance_id()`。
4. 检查 `ensure_instance_id()` 的唯一约束/savepoint 行为。
5. 检查 migration 是否只新增 nullable 列/索引。
6. 检查历史 4,019 组输出是否只有分析文件，没有生产写入。
7. 检查隔离测试连接与生产连接。


