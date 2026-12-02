# Prerequisite Direction Rulebook — KR-0.2

- 版本：`KR-0.2`
- 适用输入：KFC-0.1 中全部 90 条 `canonical_relation_type=prerequisite` 关系
- 方向定义：**`source → target` 表示 source 是 target 的前置知识**（学习 target 前需要先掌握 source）
- 执行：本地 LLM 逐条建议 + 程序确定性校验；不是专家认证
- 状态：本 Rulebook 一经发布，本轮判定固定使用；变更必须产生新版本

## 1. 输入完整性（KR-1）

1. `relation_id` 必须来自 KFC-0.1，且 `original_relation_type=prerequisite`。
2. `source_node_id` / `target_node_id` 必须存在于 KFC-0.1。
3. source/target 的 `description`、`scope` 必须作为判定依据；缺失或 `status` 为
   `uncertain/unresolved` 时不得强行接受。
4. `evidence_refs` 至少一条；引文必须来自输入证据，不得由模型补写。
5. 基线为 `semantic_derived` 的关系永远不能升级为 prerequisite。

## 2. 判定问题（KR-2）

只回答一个问题：**要理解/解决 target，是否必须先把 source 作为学习前提？**

接受 prerequisite 至少需要以下一条强证据，且不得有反证：

- **KR-2.1 定义依赖**：target 的定义或 scope 明确以 source 的概念/原理为前提。
- **KR-2.2 方法依赖**：target 的解题/推理必须使用 source 的方法、公式或定律。
- **KR-2.3 文本明示**：证据引文明示“条件/基础/前提/依据/先……才能……”等关系。
- **KR-2.4 解题依赖**：完成 target 的核心设问需要先掌握 source；仅背景提及不算。

## 3. 必须拒绝的伪关系（KR-3）

以下任一情况不得接受为 prerequisite：

- **KR-3.1 章节顺序**：仅因教材先出现 source。
- **KR-3.2 字面相似**：名称/关键词相似但概念不同。
- **KR-3.3 共现**：同一页/同一段出现，但无依赖。
- **KR-3.4 泛化常识**：模型认为“通常先学 A”但无题/文证据。
- **KR-3.5 应用/实例方向**：source 是 target 的应用、例子或结果，而非前提。
- **KR-3.6 条件反向**：source 是 target 的一个条件/组成，但学习顺序上 target 是 source 的基础。
- **KR-3.7 同级/并列**：两个知识点并列，无先后依赖。
- **KR-3.8 循环**：接受后形成有向环（程序最终拦截）。

## 4. 方向与反向（KR-4）

1. 只允许 `source → target` 的原方向。
2. 若证据显示 target 才是 source 的前置，**不得机械交换**；输出 `needs_review`，
   理由写 `reverse_direction_suspected`。
3. 若两者仅为相关、不构成前置，输出 `rule_accepted_related`。
4. 若证据否定任何语义关系，输出 `rule_rejected`。

## 5. 不可判定（KR-5）

- source/target 定义/scope 缺失或冲突 → `needs_review`。
- 证据引文与 source/target 无关 → `needs_review` 或 `unresolved`。
- 证据不足但存在合理可能 → `needs_review`，不得猜。
- 节点被隔离或状态 unresolved → `unresolved`。

## 6. 置信等级（KR-6）

使用离散等级，**不是概率**：

- `high`：定义/文本/解题三重支持，无反证。
- `medium`：至少一条强证据，存在轻微不确定。
- `low`：仅弱证据，默认不得进入 accepted prerequisite（应 needs_review）。

## 7. 输出状态（KR-7）

只允许：

- `rule_accepted_prerequisite`
- `rule_accepted_related`
- `rule_rejected`
- `needs_review`
- `unresolved`

只有 `rule_accepted_prerequisite` 且通过程序校验（节点存在、证据真实、方向一致、
非 semantic_derived、无环、Schema 合法）的记录进入可消费 prerequisite 集合。

## 8. 输出字段（KR-8）

```json
{
  "relation_id": "...",
  "source_node_id": "...",
  "target_node_id": "...",
  "original_relation_type": "prerequisite",
  "decision": "rule_accepted_prerequisite|rule_accepted_related|rule_rejected|needs_review|unresolved",
  "suggested_relation_type": "prerequisite|related|none",
  "direction": "source_is_prerequisite_of_target|reverse_suspected|not_applicable",
  "rule_ids": ["KR-2.1", "KR-4.2"],
  "reason": "中文/英文简述，必须引用节点语义或证据",
  "evidence_quote": "必须逐字来自输入 evidence_refs",
  "confidence_level": "high|medium|low",
  "abstain": false
}
```

## 9. 程序校验（KR-9）

1. 输入 90 条全部有输出，relation_id 唯一且来自 KFC-0.1。
2. decision 在允许集合；suggested type 与 decision 一致。
3. `rule_accepted_prerequisite` 必须 direction=source_is_prerequisite_of_target、
   evidence_level=source_evidence、stage 非 semantic_derived、置信非 low、引文存在。
4. `rule_accepted_related` 不得声称 prerequisite。
5. 输出节点 ID 与输入完全一致，不允许改写。
6. 可消费 prerequisite 子图必须无环（DAG）；环上边全部降级 needs_review。
7. 任何违反规则的输出不得进入 accepted 集合。

## 10. 非目标（KR-10）

- 不追求 90/90 全部 accepted。
- 不为覆盖率交换方向、降低证据标准或把 related 冒充 prerequisite。
- 不设置专家签字；Rule-based Accepted 仅表示符合本 Rulebook 且通过程序校验。
