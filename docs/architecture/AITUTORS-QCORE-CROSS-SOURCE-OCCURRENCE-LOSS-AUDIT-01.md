# AITUTORS — QCore Cross-Source Occurrence Loss Audit

- 任务：`AITUTORS-QCORE-CROSS-SOURCE-OCCURRENCE-LOSS-AUDIT-01`
- 日期：2026-12-10
- 状态：**只读调查完成**
- 数据库：`qcore_six_subject_accept_01`
- 生产结账账本：`Question Core/runs/grade10_exam_import_01/deliverables/final_unit_closure.csv`

> 本调查未修改 QCore 数据、Candidate 状态、Dedup Key、Question 或 QuestionInstance，也未重跑生产。

## 1. 结论先行

### 1.1 `DUPLICATE_OR_ALREADY_RESOLVED = 112,020` 的真实拆分

按账本逐行与 QCore 现有 Instance 对照：

| 类别 | 定义 | 数量 |
|---|---|---:|
| A | 同 source / 同位置的幂等或已有题 | **109,499** |
| B | 同逻辑题、不同 Source Document、应 REUSE Question | **0** |
| C | 同 Source Document 内的重复 Unit / 重复来源 | **2,521** |
| **合计** |  | **112,020** |

A 的细分：

```text
ALREADY_IN_QCORE                    109,029
REVISION_ADDED_EXISTING                 441
DUPLICATE_CONFIRMED_EXISTING             28
MAP_FAILED / CONTENT_LIMITATION           1
```

C 的细分：

```text
DUPLICATE_SOURCE（有 question_id）        468
DUPLICATE_SOURCE_UNIT（无 question_id） 2,050
DUPLICATE_SOURCE_UNIT（有 question_id）     3
```

因此：

- **112,020 中没有 B 类。**
- 没有一个“跨 Source Document 命中既有 Question、但被 Duplicate 状态阻断创建 Instance”的账本案例。
- 但 QCore 中确实存在 **4,019 组内容相同的跨来源题目**，它们被分别创建成了 **8,301 个不同 Question**；这些是“未识别的 B 类机会”，不是账本里的 Duplicate 状态。

### 1.2 当前 QCore 的事实

```text
Questions                         228,506
QuestionInstances                 228,506
Questions with >1 Instance              0
Questions with >1 Source Document       0
Published Questions                228,492
Published Questions without Instance       0
```

所以：

```text
Question : Instance = 1 : 1
```

不是 Dedup 把 Instance 删掉，而是**当前身份解析从未产生跨来源的第二个 Instance**。

## 2. Dedup Key 组成

当前新导入使用 `qk2_`：

```text
identity_version
paper_segment_id
section_id          = normalize(section_label) + "#" + ordinal
question_numbers
source_hash         = 原始 PDF / upload blob hash
```

代码：

```text
question_core/contracts/v1/idempotency.py
  IdentityAnchor
  derive_identity_key()

strict_adapter/mapper.py
  log["identity_key_scheme"] = "qk2_source_anchor"
  derive_identity_key(anchor)
```

### 组成结论

| 字段 | 是否进入 qk2 |
|---|---|
| 题目正文 / 选项 / 公式归一化 | **否** |
| content_hash | **否** |
| source_document_id 对应的 segment | **是** |
| printed question_numbers | **是** |
| section label / ordinal | **是** |
| 原始 PDF hash | **是** |

因此 `qk2` 是**来源出现身份（occurrence identity）**，不是跨来源的**题目逻辑身份（question identity）**。

同一逻辑题换到另一份 Source Document，`paper_segment_id` / `source_hash` 就变了，`qk2` 必然不同；跨卷 REUSE 在 Key 层就不可能发生。

`identity_fingerprint` 也包含 `source_document_id + stem_text`，同样是来源作用域。

## 3. 实际调用链与断点

```text
Candidate
  ↓
mapper.map_unit()
  → identity_anchor = (paper_segment_id, section_id, question_numbers, source_hash)
  → derive_identity_key() = qk2_...
  ↓
admission.admit()
  → 创建新的 Question / Revision / Instance
  ↓
ingest.persist_mapping()
  → repo.list_instance_slots(paper_id, paper_segment_id)
  → resolve_identity(slots, ...)
  ↓
  ┌─ 无匹配 → save_candidate_with_question()
  │            创建 Question + Revision + Instance
  ├─ 同来源同内容 → skipped_duplicate（不建新 Instance）
  └─ 同来源不同内容 → add_revision（不建新 Instance）
```

关键代码：

```text
question_core/persistence/identity_resolve.py:resolve_identity()
  slots = [s for s in slots if s.paper_segment_id == segment]
```

```text
question_core/persistence/repository.py:list_instance_slots()
  scoped to one source_document_id
```

```text
strict_adapter/ingest.py:persist_mapping()
  slots = repo.list_instance_slots(paper_id, anchor.paper_segment_id)
  resolved = resolve_identity(...)
```

### 断点位置

- 跨来源 Candidate 到达 `resolve_identity()` 前，slots 已被 `source_document_id` 过滤；
- 因此另一个 Source Document 的同题永远不会被看到；
- `resolved.question_id is None` → 走 `save_candidate_with_question()`，创建**新 Question + 新 Instance**；
- 不是“命中 Duplicate 后跳过 Instance”，而是**根本没有跨来源命中的代码路径**。

### Instance 创建路径

`QuestionInstance` 的生产创建只发生在：

```text
admission.admit()
  → QuestionAggregate(instances=(instance,))
  → repo.save_candidate_with_question()
```

`repo.add_instance()` 虽然存在，但生产代码没有调用；只有测试调用。

因此：

- 同来源重复：**幂等跳过/Revision 追加，不建 Instance**（A 类正确）；
- 跨来源同题：**各自新建 Question，各带一个 Instance**（B 类机会丢失）；
- 同来源不同位置：当前唯一约束 `(question_id, source_document_id, ordinal)` 允许，但生产无调用路径（C 类不作为跨卷出现）。

## 4. B 类真实样本

对 `qcore_revisions.content_hash` 按来源分组：

```text
跨 Source Document 的内容组     4,019
涉及 Question                 8,301
涉及 Revision                 8,324
```

这 8,301 个 Question 都被分别创建，没有复用 Question，也没有额外 Instance。

已导出 20 组真实样本：

[AITUTORS-QCORE-CROSS-SOURCE-SAMPLES-01.jsonl](AITUTORS-QCORE-CROSS-SOURCE-SAMPLES-01.jsonl)

示例：

| # | content_hash 前缀 | 来源文档数 | Question 数 | 题干片段 |
|---:|---|---:|---:|---|
| 1 | `f826b1fb7dee` | 5 | 5 | 数学：圆上两点与最大值 |
| 2 | `10b2223f032b` | 4 | 4 | 数学：集合运算 |
| 3 | `2e551afd260f` | 4 | 4 | 化学：不能加热的仪器 |
| 4 | `2fb8165c40c4` | 4 | 4 | 数学：函数最值/单调性 |
| 5 | `3323c79414a1` | 4 | 4 | 数学：函数值判断 |
| 6 | `3791f4916102` | 4 | 4 | 数学：三棱柱与二面角 |
| 7 | `3cfb9dc7745c` | 4 | 4 | 数学：集合取值范围 |
| 8 | `408c9ccabb4c` | 4 | 4 | 化学：有害产物循环 |
| 9 | `5320f4f08fe9` | 4 | 4 | 数学：函数单调性 |
| 10 | `541ce88299fe` | 4 | 4 | 数学：概率事件 |
| 11 | `6137017b68e9` | 4 | 4 | 化学：溶液稀释浓度 |
| 12 | `63506b9ef232` | 4 | 4 | 数学：正三棱锥外接球 |
| 13 | `6ea45cb98279` | 4 | 4 | 化学：红棕色气体 |
| 14 | `736be8b94137` | 4 | 4 | 化学：乙醇/乙烯结构 |
| 15 | `73cc84f27006` | 4 | 4 | 数学：七面体证明 |
| 16 | `776739596c45` | 4 | 4 | 数学：方格向量 |
| 17 | `77b56dbe9e8c` | 4 | 4 | 数学：地震能量 |
| 18 | `89e21213eaa1` | 4 | 4 | 数学：向量垂直 |
| 19 | `8b4986d66eab` | 4 | 4 | 数学：集合补集 |
| 20 | `9313ecca5ed1` | 4 | 4 | 化学：还原性物质 |

这 20 组是真实跨来源内容组；不是账本里的 Duplicate 记录。

## 5. 对 112,020 的解释

```text
A 109,499  → 同来源已有题/幂等，无需新 Instance（正确）
C   2,521  → 同来源重复来源/Unit，没有跨来源出现（不应视为 B）
B       0  → 账本中没有“跨来源 REUSE Question”的案例
```

因此 MIMO 提出的“Dedup 把 Question 和 Instance 一起跳过”在现有账本中**没有证据**。

更准确的问题定义是：

> **Question 身份与 Occurrence 身份被同一个 source-anchored key 表达，导致跨来源题目永远不会命中既有 Question。**

这不仅是实现分支缺失，也是 `qk2` 身份设计层面的作用域问题。

## 6. 恢复可行性

### A 类

无需恢复。  
同来源同内容跳过是正确的幂等行为；如果补 Instance 反而会制造假出现。

### B 类（4,019 组 / 8,301 个 Question）

可以恢复**来源关系**，但不能只“补 Instance”：

- 现状是 8,301 个不同 Question，各自有完整 Candidate、Revision、Source Document、Instance；
- 要让它们共享 Question，需要 **Question canonicalization / merge**；
- 单纯给其中某个 Question 添加 Instance 不会消除多 Question 双写；
- 应先由 Owner 审核内容等价规则，再设计受控合并，不可按文本自动合并 8,301 题。

### C 类（2,521 条）

- 468 条有 question_id，3 条有 question_id，属于同来源重复 Unit；
- 2,050 条无 question_id，是 DUPLICATE_SOURCE_UNIT；
- 这些不是跨来源出现，不能为了频率统计补 Instance；
- 需要先检查其来源文件/Unit 切分规则，确认是否真的存在被遗漏的**同来源不同位置**出现。

## 7. 修复建议（不在本任务实施）

1. **拆分两个身份**
   - Question identity：正式内容等价/Dedup 契约，跨来源可用；
   - Occurrence identity：`(source_document_id, paper_segment_id, section_id, question_numbers/位置)`。
2. **Admission 两阶段**
   - resolve question identity → CREATE/REUSE Question；
   - resolve occurrence identity → CREATE/REUSE Instance。
3. **约束**
   - 同来源同位置幂等；
   - 不同 Source Document 的同题可复用 Question，但必须新增 Instance；
   - 同来源不同位置按正式规则判定，不自动猜。
4. **历史处理**
   - 不重导 22 万题；
   - 先导出 4,019 组 B 候选给 Owner 审核；
   - A 类保持不动；
   - C 类单独核查，不并入 B。

## 8. 明确边界

已证实：

- 当前生产 Question:Instance = 1:1；
- 112,020 账本中 A=109,499、B=0、C=2,521；
- qk2 含 source，跨来源无法 REUSE；
- 生产无 `add_instance` 调用；
- 存在 4,019 组/8,301 个未被复用的跨来源同内容 Question。

可能但未证实：

- C 类 2,050 个无 question_id 的 DUPLICATE_SOURCE_UNIT 是否包含真实遗漏出现；
- 未来内容等价规则是否能安全合并全部 4,019 组。

没有跨来源 Duplicate 账本案例，因此不能声称账本层面已发生 Instance 丢弃。
