# AITUTORS-KNOWLEDGE-FOUNDATION-UNIFICATION-AND-P1-SOLIDIFICATION-01 — DSH 执行报告

- Task: `AITUTORS-KNOWLEDGE-FOUNDATION-UNIFICATION-AND-P1-SOLIDIFICATION-01`
- Executor: DSH
- Date: 2026-12-02
- MIMO independent review: PENDING
- Owner final decision: PENDING
- Scope: Part A P1 Git 固化 → Part B V0.1-usable 统一知识语义底座
- Out of scope: RAG、教辅批量导入、全量题目重映射、掌握度/推荐/SRS

## 1. 执行摘要

```text
Part A  P1 Git 固化                 PASS
Part B  知识语义底座统一             PASS
```

### Part A

- Root `312646583` 已推送至 `origin/main`（`555bc1005..312646583`）。
- DeepTutor `d864ff8bf` 已推送至 `fork/aitutor/deeptutor-integration`（`a8d64e938..d864ff8bf`）。
- 推送后重新 fetch 核验：两仓库均 `0/0`，本地 HEAD 与远端一致。
- Root gitlink：DeepTutor `d864ff8bf` / Preprocessing `3a5e822`。
- Preprocessing 未 commit/push/reset/clean/checkout；8 个既有 tracked dirty 与 46 个既有 untracked 条目保持原样。

### Part B

- `V0.1-usable` Manifest 实测 `56076aee5556b3dcdc4dc5d4c3e9e4a3597ce306481333c43d92d4a4df4598ea`，与此前接受记录一致。
- 9 科全部输出文件 SHA-256/行数与 Manifest 逐一匹配，零差异；7,230 nodes / 12,744 contents / 5,056 relations / 3,210 quarantine 全部复算成立。
- 历史统计冲突已定位：`4,355 / 0` 是 2026-11-27 的候选阶段，`6,629 / 6,354` 是中间生产管线，`4,829` 是 legacy 节点对齐行数；均不是 `V0.1-usable`。
- 新建只读规范层 `Knowledge Canonical/`（KFC-0.1）：7,230 规范节点、5,056 规范关系、来源追溯、版本 Manifest、查询 API/CLI、29 项测试。
- QCore 现有 169 行映射（162 mapped / 7 no_match / 283 个节点引用）**100% 解析成功**；未修改任何映射或 QCore 数据。
- 教辅内容块与学习证据的未来绑定契约已完成（仅契约与校验，不导入、不写入）。

## 2. Git 固化报告（Part A）

### 2.1 三仓库状态

| 仓库 | 起始 HEAD | 最终 HEAD | 远端 | 结果 |
|---|---|---|---|---|
| Root | `312646583` | `312646583` | `origin/main` | 已推送，0/0 |
| DeepTutor | `d864ff8bf` | `d864ff8bf` | `fork/aitutor/deeptutor-integration` | 已推送，0/0 |
| Preprocessing | `3a5e822` | `3a5e822` | `origin/main` | 未动 |

### 2.2 推送前核验

- Root 待推送仅 1 个提交：`docs(qcore): real learning loop P1 report and gitlink`；
  文件范围：`DeepTutor` gitlink、`docs/architecture/AITUTORS-REAL-LEARNING-LOOP-P1-01.md`、
  `scripts/start-aitutors-runtime.ps1`。无数据、日志、配置或敏感信息（密钥扫描 0 命中）。
- DeepTutor 待推送仅 1 个提交：`d864ff8bf`，10 个 P1 文件；无 `web/next-env.d.ts`、
  无 `data/`、无 `runs/`、无凭据。
- 远端无未知提交：`HEAD..origin/main` 与 `HEAD..fork/aitutor/deeptutor-integration` 均为空。
- 无需 amend / rebase / squash / force push。

### 2.3 推送结果

```text
Root:       555bc1005..312646583  main -> main
DeepTutor:  a8d64e938..d864ff8bf  aitutor/deeptutor-integration -> aitutor/deeptutor-integration
```

推送后 fetch 复核：Root `0/0`、DeepTutor `0/0`；gitlink 指向与实际子仓库提交一致。

### 2.4 Preprocessing 保护

- HEAD 仍为 `3a5e822`；8 个 tracked dirty 文件未变。
- 46 个 untracked 条目（含 `knowledge_foundation/`）未被提交或覆盖。
- Part B 只读消费 `knowledge_foundation/v0.1_usable/`，未写入该目录。

## 3. Knowledge Foundation 基线核验

### 3.1 权威输入

```text
Preprocessing/knowledge_foundation/v0.1_usable/
manifest.json
SHA-256 = 56076aee5556b3dcdc4dc5d4c3e9e4a3597ce306481333c43d92d4a4df4598ea
```

- Manifest 版本：`V0.1-usable`；生成时间：`2026-11-30T08:01:02Z`。
- Manifest 声明状态仍为 `closure_completed_pending_mimo`：该文件生成于 MIMO 关闭之前，
  之后未重写；其内容哈希与 Owner 接受版本一致。
- `PBA_V01U_CLOSURE_MIMO_VERIFICATION.md`：MIMO **PASS**（课程结构 9/9、数理 705 条处置、
  source_evidence 严格页锚 590/590、统计对账成立）。
- 因此“Manifest 状态文本滞后”不否定已接受基线；本层按哈希锁定，不改写基线。

### 3.2 实测统计（逐文件复算）

| 指标 | Manifest/接受口径 | 实际文件 | 结果 |
|---|---:|---:|---|
| 知识节点 | 7,230 | 7,230 | MATCH |
| 内容资产 | 12,744 | 12,744 | MATCH |
| 语义关系 | 5,056 | 5,056 | MATCH |
| source_evidence | 4,758 | 4,758 | MATCH |
| semantic_derived | 298 | 298 | MATCH |
| prerequisite | 90 | 90 | MATCH |
| 关系类型合计 | — | related_to 1,629 / part_of 1,459 / applies_to 691 / has_part 322 / is_a 313 / derives_from 222 / contrasts_with 217 / prerequisite 90 / depends_on 58 / explains 55 | MATCH |
| 知识领域 | 53 | 53（6×8 + 5） | MATCH |
| 隔离记录 | 3,210 | 3,210 | MATCH |
| 课程结构文件 | 9/9 | 9/9 | MATCH |
| provenance | — | 19,974（node 7,230 + content 12,744） | 实测 |
| 节点状态 | — | candidate 7,199 / uncertain 30 / unresolved 1 | 实测 |
| 关系状态 | — | candidate 5,056 | 实测 |

9 科全部 `knowledge_nodes/contents/relations/provenance/quarantine/audit/curriculum_structure`
文件 SHA-256 与行数逐个匹配 Manifest；`MISMATCH = []`。节点 ID 唯一 7,230；关系 ID 唯一 5,056；
悬空引用 0；prerequisite 循环 0。

### 3.3 历史统计冲突解释

| 来源 | 数字 | 实际所指 | 本轮处理 |
|---|---|---|---|
| 根级 `FINAL_REPORT.md`（2026-11-27） | 4,355 candidate nodes；0 条确认语义关系；`FORMAL KNOWLEDGE BASELINE = NOT ACCEPTED` | 9 份教材 PDF 首次候选抽取阶段，尚未经过 V0.1-F 课程框架与 V0.1-complete 内容治理 | 历史候选阶段，已被后续版本取代；不作为权威 |
| `v0.1_chapter/manifest.json` | 6,629 nodes / 6,354 relations | 中间生产管线（chapter 版） | 只读历史资产 |
| `v0.1_usable/manifest.json` | 7,230 nodes / 5,056 relations | 正式接受基线 | **本轮权威输入** |
| `05_legacy_alignment/legacy_node_alignment.jsonl` | 4,829 行 | legacy 节点（mmlong818 等旧来源）对齐台账；exact 71 / containment 1,622 / unmatched 3,136 | 历史来源核对，不是 V0.1-usable 节点数 |
| 早期 4,584 edges | 未在当前 checkout 找到对应文件 | 旧知识图谱边数（历史来源） | 不作为本轮统计 |
| 早期 57 条映射 / 36 题 | 未在当前 checkout 找到对应文件 | 早期试点映射 | 不作为当前映射口径；当前为 169 行 / 162 mapped |

结论：这些数字并非互相矛盾，而是**不同阶段/不同对象**的口径。`FINAL_REPORT.md` 的
`NOT ACCEPTED` 明确针对当时的候选基线，不能用于否定后来经 V0.1-F/V0.1-complete 治理并由
MIMO PASS、Owner 接受的 `V0.1-usable`。

## 4. 现有资产审计

### 4.1 数据资产

| 资产 | 位置 | 状态/用途 |
|---|---|---|
| `V0.1-usable` 知识基线 | `Preprocessing/knowledge_foundation/v0.1_usable/` | 正式接受；9 科节点/内容/关系/来源/隔离/课织/契约 |
| `V0.1-F` 课程框架 | `v0.1_final/`、`v0.1_usable/curriculum_structure/` | 冻结框架；V0.1-usable 逐字节复制 9/9 |
| `V0.1-complete` 内容生产 | `v0.1_usable/` 的输入 | 历史内容资产 |
| `v0.1_chapter` | 同目录 | 中间生产管线，只读 |
| legacy 对齐 | `05_legacy_alignment/` | 4,829 legacy 节点对齐；exact 71/containment 1,622/unmatched 3,136 |
| QCore 知识映射 | `Question Core/data/knowledge_map/question_knowledge_v1.jsonl` | 169 行；由 `knowledge_map.py` 从 V0.1-usable 生成 |
| 旧来源 `mytutors_curriculum` / `goralcao_supplement` / `mmlong818` | 仅见于 legacy alignment 与来源清单 | **不是**本轮独立平级数据源；只用于历史对齐，不进入 V0.1-usable 正式节点 |

### 4.2 代码/API 使用关系

| 消费者 | 行为 |
|---|---|
| `Question Core/strict_adapter/knowledge_map.py` | 读取 `v0.1_usable/knowledge_nodes`，按题干/答案词法匹配生成 169 行 QCore 映射 |
| `Question Core/strict_adapter/student_api_server.py` | 启动时加载 `question_knowledge_v1.jsonl`，作为 Student API 的 `knowledge_mappings` 回读器 |
| QCore Student API | 详情响应附带 `knowledge_mappings`（node_id/structure_id/canonical_name/role/confidence/evidence_quote） |
| DeepTutor | 只消费 Student API 返回的映射；**不直接读取 knowledge_foundation 文件** |
| TSC | 未使用知识映射 |
| 数据库 | QCore 无知识节点/关系表；本层不新增表、不做 Migration |

### 4.3 质量问题（保留而非掩盖）

1. 全部节点/关系仍为 `candidate/uncertain/unresolved`，无 `confirmed`。
2. 90 条 prerequisite 全部 source_evidence，但基线没有方向契约；抽样 8 对中多对方向与
   “source 是 target 的前置”不一致（如“渗透作用 → 半透膜”“纯合子判断 → 分离定律”）。
   本层不自动修正方向，全部标记 `direction_review_required` 且 `path_eligible=0`。
3. `semantic_derived` 298 条中，258 related / 34 contains / 6 is_a；全部 `consumer_use=related`，
   无 prerequisite。规范层默认不把 derived contains 当结构层级。
4. 3,210 条隔离记录原因多标签（TOC/索引条目、不可验证内容、非知识对象等），全部排除。
5. 7/169 题无映射；映射为词法候选（confidence 0.5–0.7），非专家认证。

## 5. 统一语义模型（KFC-0.1）

### 5.1 规范节点

| 字段 | 说明 |
|---|---|
| `node_id` | 复用基线稳定 ID（`kfch:` / `kfch2:`），QCore 映射无需重写 |
| `subject` / `canonical_name` / `aliases` | 学科、规范名、别名（原样保留） |
| `node_type` / `object_category` | 基线 19 类原样；派生 `knowledge 6,163 / method 979 / experiment 88` |
| `status` / `semantic_status` / `confidence` | 原样保留，不升级 |
| `structure_id` / `chapter_name` / `curriculum_path` | 课织绑定；7,230/7,230 可解析为模块→章→节→主题路径 |
| `parent_node_id` / `merged_from` | 原样保留；50 个合并节点保留来源身份 |
| `source_refs` | 原样保留（页/块/bbox/标签） |
| `definition_source` | 基线文件 + 行号 + 整行记录 SHA-256；查询时回读 description/scope |

### 5.2 规范关系

| 字段 | 说明 |
|---|---|
| `relation_id` | 复用基线 ID |
| `original_relation_type` / `canonical_relation_type` | 保留原类型 + 规范类型 |
| `source_node_id/target_node_id` / `canonical_source/target` | 原始对 + 规范方向 |
| `directed` | `related` 为 false，其余按语义 |
| `evidence_level` / `status` / `confidence` | 原样保留 |
| `evidence_ref_count` / `evidence_pages` / `evidence_has_quote` | 证据索引；引文通过 `relation_evidence()` 回读 |
| `path_eligible` / `direction_review_required` | 前置门禁；当前 0 条 eligible |
| `reasoning_summary` / `derivation` | 保留推导依据 |

### 5.3 关系规范化

| 基线 | 规范 | 方向 |
|---|---|---|
| `part_of` | `contains` | 交换为 parent→child |
| `has_part` | `contains` | 保持 |
| `is_a` | `is_a` | 保持 |
| `prerequisite` | `prerequisite` | 保持；全部方向复核 |
| `depends_on`/`related_to`/`contrasts_with`/`applies_to`/`derives_from`/`explains` | `related` | 不声称方向 |
| `sequence` / `aligned_to` | 基线未断言 | 计数 0，不伪造 |

规范关系计数：`contains 1,781 / related 2,872 / is_a 313 / prerequisite 90`。

### 5.4 身份、版本与追溯

- 规范层版本 `KFC-0.1`，锁定基线 Manifest SHA-256；基线变化必须产生新 layer version。
- 每个节点/关系都有基线记录指针（文件、行号、记录哈希）；完整定义/引文/内容按需回读，
  不复制正文，避免双源漂移。
- 原始节点 ID = 规范节点 ID；`canonical_to_original()` 返回恒等映射 + 基线版本。
- `quarantine/`、`auxiliary/` 永不进入规范层。

### 5.5 查询能力

`CanonicalStore` 提供：`stats`、`get_node`、`children/parents`（默认仅 source_evidence 结构）、
`relations(node, type, direction)`、`prerequisite_edges`、`resolve_name`（同名/歧义返回全部）、
`sources(include_provenance)`、`contents_for_node(tier)`、`question_nodes`、
`learning_evidence_scope`、`relation_evidence`、`validate`。
CLI：`python -m knowledge_canonical.cli <command>`。

## 6. QCore 兼容性

| 检查 | 结果 |
|---|---|
| 当前映射文件 | `Question Core/data/knowledge_map/question_knowledge_v1.jsonl` |
| 文件 SHA-256 | `bb7417a60469b067a0e73f0decb8afae7fa9ed2bde00976d5523dba866a10e3f` |
| 行数 | 169 |
| 有映射题目 | 162 |
| no_match | 7 |
| 映射引用 | 439 |
| 去重节点 ID | 283 |
| 在 V0.1-usable 中解析成功 | **283 / 283** |
| 角色 | primary 162 / secondary 144 / supporting 133 |
| 映射版本 | `km-v1-lexical-20261130` |

- `Primary / Secondary / Supporting` 语义原样保留，不转成节点关系类型。
- `question_nodes(question_id, revision_id)` 校验 Revision；不一致返回 `available=false`。
- **未修改**映射文件、QCore 题目、答案、解析、Revision 或发布状态。

## 7. Teaching Material 与 LearningEvidence 兼容性

### 7.1 教辅内容块

`contracts/material_node_binding.schema.json` + `validate_material_binding()`：

```text
Teaching Material → Material Version → Chapter/Page(locator) → Content Block
  → node_ids[] (canonical) → evidence(page/quote) → status(candidate|confirmed)
```

- 未知节点、学科不匹配、缺页码 → 拒绝。
- `confirmed` 需要引文 + 页码；`candidate` 允许无引文，供后续校准。
- 不导入资料、不生成 Embedding、不建 Material 表。

### 7.2 学习证据

`contracts/learning_evidence_binding.schema.json` + `validate_learning_binding()`：

```text
Student → LearningEvidence(P1) → QCore Question(revision) → Canonical Node
```

- 必填 `question_id/revision_id/evidence_id/result/gradable/node_ids/roles/mapping_version`。
- `result=ungraded` 时 `gradable` 必须为 false；不得作为答错/薄弱点证据。
- Revision 不一致或映射缺失 → 拒绝绑定。
- 只读解析 P1 证据身份，不复制学习记录、不修改 P1 数据。

## 8. 测试结果

| 测试集 | 命令 | 结果 |
|---|---|---|
| 规范层 | `pytest "Knowledge Canonical/tests"` | **29 passed**（0 failed） |
| QCore 映射/Student API | `pytest Question Core/tests/strict_adapter/test_knowledge_map.py tests/strict_adapter/test_student_api.py` | **18 passed** |
| P1/P0 相关 | `pytest tests/api/test_qc_learning.py tests/api/test_qc_text_learning.py tests/api/test_router_loader.py` | **28 passed** |
| 构建复现 | `python -m knowledge_canonical.cli check` | **match=true**（逐字节一致） |
| 语义校验 | `python -m knowledge_canonical.cli validate` | **ok=true，errors=[]** |

规范层测试覆盖：Manifest/文件哈希；计数；状态不升级；prerequisite source-only + 无环 +
path_eligible=0；semantic_derived 非前置/默认非结构；`part_of`/`has_part` 方向；同名不合并、
歧义返回全部；多来源 `merged_from` 与 provenance；定义/来源回读；内容按节点回读；
隔离节点不进入正式层；关系引文回读；QCore 169/162/283 兼容与 Revision 拒绝；契约正反例；
构建确定性。

未重跑完整 `tests/api`：Part B 未修改 DeepTutor 代码；P1 全量结果（1241 passed / 8 已知环境失败 /
23 skipped）仍有效。前端未改动，typecheck 不适用。既有 8 个 Windows 环境失败继续保留披露。

## 9. 数据安全报告

| 检查 | 结果 |
|---|---|
| QCore 正式数据 | 175 questions / 193 revisions / 169 published / 6 unpublished；answers 375、assets 424、candidates 193、evidence 796、material refs 133、state 585 均未变 |
| QCore Revision/发布状态 | 未变 |
| DeepTutor P1 学习数据 | 9 Attempt / 9 Evidence / 2 ErrorRecord，未变（只读核验） |
| 知识基线 | Manifest + 全部输出文件哈希逐一验证，未写入 |
| 规范层 | 只读取基线；输出仅写入 `Knowledge Canonical/` |
| Preprocessing dirty | 8 tracked / 46 untracked 原样保护 |
| 数据库 Migration | 无；未新增/修改任何表 |
| 非预期写入 | 无 |
| 删除 | 无 |

规范层产物 SHA-256：

```text
canonical_nodes.jsonl      a044c1f3a61e5ed6cec64092d08290e16189b2131cce62e81788713a253ba7d2
canonical_relations.jsonl  8fcfc3446ad88a01a9c7293861b09b6683bd00f30412c54747dd800bb0e71e57
manifest.json              （随构建生成，见文件内 files 哈希）
```

## 10. Git 最终状态

| 仓库 | HEAD | 状态 |
|---|---|---|
| Root | `6f92d4104` + 本报告提交 | Part B 本地提交，**未 push**（任务规定） |
| DeepTutor | `d864ff8bf` | 已 push，0/0；Part B 未改 |
| Preprocessing | `3a5e822` | 未动 |

- Root Part B 提交边界：
  1. `Knowledge Canonical/`（代码、Manifest、规范索引、契约、测试）；
  2. 本报告（docs）。
- 未提交既有脏状态：`AGENTS.md`、`data/`、`runs/`、`_acl_reports/`、`_recovery/`、`.agents/`、
  `web/next-env.d.ts`、Preprocessing 工作区。
- Part B 不 push；等待 MIMO 复核与 Owner 决定。

## 11. 后续工作边界（未在本轮实施）

1. 169 题知识映射质量校准（Gold Set、角色校准、7 题补齐）。
2. 90 条 prerequisite 方向语义复核（需要学科判断，不能自动修正）。
3. Teaching Material Pipeline / 教辅批量入库。
4. Hybrid RAG（关键词/语义/结构/图谱/重排）。
5. Learning Evidence Binding 的正式实现（本轮只交付契约与只读解析）。
6. Learning Analytics V1 / Adaptive Learning。
7. 是否将未跟踪的 `V0.1-usable` 基线纳入版本库（Owner 决定）。

## 12. 最终状态字段

```text
P1_GIT_SOLIDIFICATION            PASS

BASELINE_INTEGRITY               PASS
UNIFIED_SEMANTIC_MODEL           PASS
QCORE_COMPATIBILITY              PASS
TEACHING_MATERIAL_COMPAT         PASS (contract/model only)
LEARNING_EVIDENCE_COMPAT         PASS (contract/model only)
QUERY_CAPABILITY                 PASS
REGRESSION                       PASS
DATA_SAFETY                      PASS
GIT_BOUNDARY                     PASS

KNOWLEDGE_FOUNDATION_UNIFICATION PASS

RAG_IMPLEMENTATION               DEFERRED
TEACHING_MATERIAL_PIPELINE       DEFERRED
LEARNING_ANALYTICS_V1            DEFERRED

DSH_EXECUTION                    COMPLETE
MIMO_REVIEW                      PENDING
OWNER_ACCEPTANCE                 PENDING
```

`KNOWLEDGE_FOUNDATION_UNIFICATION=PASS` 的依据：权威基线哈希与全部输出文件核验通过；
统一节点/关系模型与查询能力完成；QCore 283/283 映射解析；关键测试与数据安全通过。
非阻断待处理项（prerequisite 方向复核、7 题映射、基线入库决策）已在 §4.3/§11 明确记录，
未通过改变口径或升级状态制造通过。
