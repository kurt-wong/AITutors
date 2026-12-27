# Knowledge Canonical — 统一知识语义关联层（KFC-0.1）

本目录是以 **`V0.1-usable`** 为唯一权威输入的**只读规范化覆盖层**，用于把知识节点、知识关系、QCore 题目映射、未来教辅内容块和 DeepTutor 学习证据连接起来。

它不是新的知识生产管线，不重建 Knowledge Foundation，不复制题面/答案，也不把候选知识升级为确认事实。

## 权威输入与验收证据

| 项 | 值 |
|---|---|
| 权威目录 | `Preprocessing/knowledge_foundation/v0.1_usable/` |
| Manifest SHA-256 | `56076aee5556b3dcdc4dc5d4c3e9e4a3597ce306481333c43d92d4a4df4598ea` |
| Manifest 版本/状态 | `V0.1-usable` / `closure_completed_pending_mimo`（生成时快照） |
| MIMO 复核 | `PBA_V01U_CLOSURE_MIMO_VERIFICATION.md` = **PASS**（两阻断关闭） |
| Owner | 正式接受为可用知识基线 |
| 计数 | 7,230 nodes / 12,744 contents / 5,056 relations / 3,210 quarantine |
| 关系证据 | source_evidence 4,758 / semantic_derived 298 / prerequisite 90 |

`manifest.status` 仍是 `closure_completed_pending_mimo`，因为 Manifest 生成于 MIMO 关闭之前且之后未重写；其 SHA-256 与 Owner 接受版本一致，MIMO 关闭报告确认 PASS。这一“状态文本滞后”已记录，不据此否定已接受基线，也不改写基线文件。

## 本层产物

| 文件 | 说明 |
|---|---|
| `canonical_nodes.jsonl` | 7,230 个规范节点索引；`node_id` 直接复用基线稳定 ID |
| `canonical_relations.jsonl` | 5,056 条规范关系；保留原始类型并给出规范类型/方向 |
| `manifest.json` | 基线哈希、输出哈希、计数、关系映射、政策、QCore 兼容统计 |
| `knowledge_canonical/` | 构建器、只读查询模块、契约校验、CLI |
| `contracts/*.schema.json` | 教辅内容块 / 学习证据绑定的未来契约 |
| `tests/` | 基线完整性、语义模型、QCore 兼容、契约测试 |

规范节点索引**不复制** `description`/`scope`/内容正文：查询时按 `definition_source`（基线文件+行号+记录哈希）回读，避免复制漂移。`get_node()` 返回定义与边界。

## 构建与校验

```powershell
cd "D:\Project\AITutors\Knowledge Canonical"
D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe -m knowledge_canonical.cli build
D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe -m knowledge_canonical.cli check
D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe -m knowledge_canonical.cli validate
```

`build` 会重新校验基线 Manifest 与全部输出文件哈希；不匹配即 fail-closed。`check` 在临时目录重建并逐字节比对，保证可复现。

## 查询示例

```python
from knowledge_canonical import CanonicalStore

store = CanonicalStore()
store.get_node("kfch:生物:9ff838855c81e136")      # 定义/边界/来源
store.children(node_id) / store.parents(node_id)   # contains 层级
store.relations(node_id, "prerequisite")           # 关系
store.resolve_name("氧化还原反应", subject="化学")  # 歧义返回全部
store.contents_for_node(node_id, tier="fact")      # 基线内容（只读回读）
store.question_nodes(qid, revision_id)             # QCore 映射
store.learning_evidence_scope(qid, revision_id)    # 证据→题目→节点 只读绑定
store.relation_evidence(relation_id)               # 证据引文回读
```

CLI 同功能：`python -m knowledge_canonical.cli node <id>`、`children`、`parents`、`relations`、`resolve`、`question`、`contents`、`prerequisites`、`evidence`、`stats`、`validate`。

## 语义政策（不可协商）

1. **身份**：`canonical_node_id == 基线 node_id`；不重新哈希、不改写引用，QCore 现有 283 个映射节点 100% 可解析。
2. **状态不升级**：基线 `candidate/uncertain/unresolved` 原样保留；本层无 `confirmed` 节点。
3. **关系分级**：`source_evidence` 与 `semantic_derived` 保留；后者永不成为 `prerequisite`。
4. **前置门禁**：`path_eligible` 要求 `prerequisite + source_evidence + status=confirmed + 方向复核通过`。当前基线全部为 `candidate`，且 direction 无契约，故 **`path_eligible = 0`**。本层不会把 90 条 prerequisite 当作正式教学依赖。
5. **方向**：`part_of` 规范化为 `contains`（父→子）；`has_part` 同向；`prerequisite` 保留记录方向并标记 `direction_review_required`；`related` 不声称方向。`children()/parents()` 默认只用 `source_evidence` 结构关系；34 条 `semantic_derived contains` 与 6 条 `semantic_derived is_a` 需显式 `include_derived=True` 才返回，避免把推导结构当成正式层级。
6. **排除**：`quarantine/`（3,210）与 `auxiliary/weak_relations.jsonl`（808）不进入本层。
7. **版本**：基线哈希变化必须产生新的 `layer_version`，不得静默替换。

## 关系规范化映射

| 基线类型 | 规范类型 | 方向处理 |
|---|---|---|
| `part_of` | `contains` | 交换为 parent→child |
| `has_part` | `contains` | 保持 source→target |
| `is_a` | `is_a` | 保持 |
| `prerequisite` | `prerequisite` | 保持；标记方向复核 |
| `depends_on` / `related_to` / `contrasts_with` / `applies_to` / `derives_from` / `explains` | `related` | 不声称方向 |
| `sequence` / `aligned_to` | — | 基线未断言，计数 0，不伪造 |

## 下游兼容

- **QCore**：`question_nodes(question_id, revision_id)` 读取现有 169 行映射（162 mapped / 7 no_match），保留 Primary/Secondary/Supporting 语义；不修改映射文件。
- **Teaching Material**：`contracts/material_node_binding.schema.json` 定义 `material → version → page/block → node_ids → evidence`；本层只提供校验，不导入资料。
- **Learning Evidence**：`learning_evidence_scope()` 只读解析 `evidence → question(revision) → node`；`ungraded` 不得作为答错/薄弱点证据；映射缺失或 Revision 不一致返回明确 `available=false`，不猜测。

## 持续演进（Knowledge Canonical Evolution）

基线 `V0.1-usable` 保持不可变；演进以**追加式事件日志（append-only journal）**记录，有效视图 = 基线 + 活跃事件。它不是第二套知识图谱，也不会自动把 Candidate 升级为 Confirmed。

入口：

```python
from knowledge_canonical import KnowledgeEvolutionStore, KnowledgeEvolutionError

evo = KnowledgeEvolutionStore(root=r"D:\Project\AitutorsData\knowledge-evolution")
# 必须显式配置数据目录：传入 root 或设置 AITUTORS_KNOWLEDGE_EVOLUTION_DIR。
```

**数据目录是显式配置**：不再存在源码模块目录内的隐式默认目录；把 journal 根目录设为 `Knowledge Canonical/` 或其旧隐式 `evolution/` 子目录会被拒绝。基线位置保持只读，不因演进配置而改变。

支持的操作（均要求 `actor` 与证据/来源）：

- `create_node_candidate(...)`：新建 Candidate 节点（身份 = subject + source material/source_id + local_key 的稳定哈希；重复创建被拒绝，不产生重复节点）；
- `add_content(...)`：向基线/演进节点追加内容（不覆盖原内容；同 key 幂等）；
- `add_relation(...)`：追加带 evidence_level 的类型化关系；`prerequisite` 必须 `source_evidence`；
- `set_status(...)`：显式状态变更（`candidate/uncertain/confirmed/rejected/unresolved`）；转 `confirmed` 必须带**来源证据**（source/material 标识或 source_record/source_refs），`unresolved`/`rejected` 不能直接确认；`rejected` 保留拒绝原因证据；
- `set_relation_status(...)`：关系生命周期（`candidate → confirmed | rejected`）；确认需要显式 actor + 来源证据（挂接 source resolver 时须可解析）；指向未确认演进候选节点的关系不能确认；`get_relation(...)` / `list_relations(node_id=..., status=...)` 读回；
- `merge_nodes(...)` / `split_node(...)`：显式合并/拆分；被合并节点保留原身份（`merged_into`），不删除历史；
- `add_question_mapping_candidate(...)`：按 `(question_id, revision_id)` 记录 Candidate 映射，新 Revision 不继承旧映射；
- `rollback(target_event_id, actor=..., reason=...)`：追加式回滚（有活跃依赖时拒绝；不擦除历史证据）；
- `get_node(...)` / `contents(...)` / `list_events(after_seq=...)` / `question_mapping_candidates(...)` / `stats()` / `version()`：读取与版本。

### 可验证来源与可信确认边界

- `knowledge_canonical.sources.TeachingMaterialSource`：只读接入真实教辅材料样本 TM-0.1（`Knowledge Intelligence/Teaching Materials/v0.1`，manifest 锁定各文件 sha256；源真相为原始 PDF，unit/page 为 OCR 派生）。`reference(unit_id)` 生成规范来源引用（source_type、material_id=`lm-<pdf_sha[:16]>`、source_document_id、source_version、pdf_sha256、原生 locator{unit_id,pdf_page,printed_page,line_ids,bbox}、segment_sha256）；`resolve(reference)` 校验材料身份、版本/指纹、位置与 segment 指纹，未知材料/位置/错误指纹/纯模型描述一律拒绝。
- `knowledge_canonical.accumulation.KnowledgeAccumulationService`：应用侧可信内部边界。构造时绑定可信 `actor_id` 与权限范围（`propose` / `confirm` / `reject`）；候选生成（`propose_*_from_unit`）只需 `propose`；正式确认/拒绝（`confirm_node`、`reject_node`、`confirm_relation`、`reject_relation`、`rollback`）需要相应权限，记录 actor 来自可信上下文，而不是模型输出或请求字段。仅有 `propose` 的导入/模型上下文无法确认；未授权尝试在写入前被拒绝且不产生事件。
- 挂接 `source_resolver=TeachingMaterialSource(...)` 的 `KnowledgeEvolutionStore` 在确认时强制要求**结构化且可解析**的来源引用（模型生成的自然语言不再能满足），并把解析摘要（`source_validation`）随决定事件保留在 journal 中。

### 持久化安全

- 写操作（校验 + 追加）按 evolution root 串行化（进程级根锁 + journal 文件锁）；在锁内重新加载后再校验，两个写入者不会基于同一过期状态静默写入冲突结果。
- 事件以 `flush + fsync` 追加，带连续 `seq`；读取遇到无换行的不完整尾部记录、非法 JSON、非连续序号时 **fail closed** 抛出 `KnowledgeEvolutionError`，不会把半条记录当作完整事件；修复时应先保留有效前缀（已接受历史不丢弃）。rollback 永远只追加，不擦除原始事件。
- 回滚依赖检查只统计活跃（未被回滚）的后续事件；撤销节点确认时，若存在仍活跃的确认关系会阻止回滚；需按“关系确认 → 关系 → 节点确认”的顺序安全恢复。

只读运行时接口：`knowledge_canonical.api.create_app()` 暴露 `GET /health`、`/knowledge/v1/evolution/stats`、`/knowledge/v1/evolution/events`、`/knowledge/v1/nodes/{id}`、`/knowledge/v1/nodes/{id}/contents`、`/knowledge/v1/question-mappings/{qid}/{rev}`。写入操作仅限服务层（导入/审核作业），HTTP 面不提供写入；该 API 尚未部署或接入 DeepTutor。

测试：`DeepTutor\.venv\Scripts\python.exe -m pytest tests -q`。

已知限制（当前未实现、未声称）：写串行化是单进程/单 journal 主机范围（未做多主机/分布式并发保证）；读者不持锁，遇到写入中的不完整尾部记录会 fail closed（需重试或修复）；关系状态仅 `candidate → confirmed | rejected`（无 resolved/uncertain 等中间态，已确认关系需回滚后重新提出）；合并后 loser 内容/关系不自动迁移到 winner 视图；无自动材料抽取/LLM 候选生成器（候选由调用方提出，来源引用由 TM-0.1 resolver 校验）；HTTP API 只读且未部署/未接入 DeepTutor；不触碰基线目录、QCore 数据或 Mastery 数据。

## 明确边界

- 不启动 RAG、不生成 Embedding、不导入教辅、不做全量题目重映射、不做掌握度/推荐/SRS。
- 不修改基线目录、QCore 数据、DeepTutor P1 学习记录。
- 基线目录当前位于 Preprocessing 未跟踪工作区（`?? knowledge_foundation/`）；本层以哈希锁定其内容。是否将基线纳入版本库由 Owner 决定，本轮不代为提交。
- 90 条 prerequisite 的方向语义未在基线中定义，抽样可见不一致；本层只做保留与门禁，不做自动“修正”。
