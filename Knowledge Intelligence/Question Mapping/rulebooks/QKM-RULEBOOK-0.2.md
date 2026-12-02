# Question–Knowledge Mapping Rulebook — QKM-0.2

- 版本：`QKM-0.2`
- 适用输入：QCore 当前 169 道正式发布题目（162 mapped / 7 no_match）
- 节点来源：KFC-0.1（V0.1-usable 7,230 节点）
- 执行：本地 LLM 逐题建议 + 程序确定性校验；不是专家认证
- 状态：Rulebook 固定后本轮不再变更；变更须新版本

## 1. 输入（QKM-1）

1. QCore `question_id` / `revision_id` 必须明确，Revision 必须与题目详情一致。
2. 题目内容以 QCore Student API 返回的当前发布 Revision 为准；不得使用旧缓存。
3. 输入快照必须记录稳定哈希（规范化 JSON 的 SHA-256）。
4. 题目答案/解析只用于理解考查目标，不得复制进映射资产形成第二事实源。

## 2. 判定依据（QKM-2）

必须综合：

- 题干、材料、小问、选项；
- 核心设问与解题所需步骤；
- 官方答案与解析（若存在）；
- 候选知识节点的 `description` 与 `scope`；
- 课程结构路径（辅助，不作唯一依据）。

不得仅凭关键词、词频或名称相似度。

## 3. 映射角色（QKM-3）

- **Primary**：题目直接考查的核心知识。缺少它，无法完成题目的核心解题过程。
- **Secondary**：题目明确涉及，但不是主要考查目标的知识。
- **Supporting**：为解题提供必要工具、方法或背景支持，但不是考查对象。

判定要求：

- 一题可多映射，但 Primary 原则上 1 个；最多 2 个且必须在理由中分别说明核心设问。
- 不得把题目涉及的背景知识全部标为 Supporting。
- 不得把 Supporting 排到 Primary 前；输出顺序固定 primary → secondary → supporting。
- 角色与节点定义/边界不一致时不得接受。

## 4. 排除规则（QKM-4）

不得建立映射的情况：

- 仅词语出现，节点概念与题目考查目标不符；
- 仅属同一学科/章节，无实际解题作用；
- 仅因答案文本包含某词；
- 用通用常识补充题目没有要求的知识；
- 为覆盖全部题目而强行映射。

## 5. no_match / needs_review（QKM-5）

- `no_match`：在候选节点中确实没有与核心考查目标相符的节点；允许保留，不扣分。
- `needs_review`：存在多个相近节点、节点边界冲突、题目内容不完整或答案/解析不足。
- 不得把 `needs_review` 当作 `rule_accepted`。

## 6. 证据与置信（QKM-6）

每条映射必须给出：

- `evidence_quote`：逐字来自题目输入（题干/选项/答案/解析），不得改写；
- `reason`：说明该节点如何参与核心解题；
- `rule_ids`：适用的 QKM 条款；
- `confidence_level`：high/medium/low（证据等级，非概率）。

low 置信不得进入 `rule_accepted`；应 `needs_review`。

## 7. 输出（QKM-7）

```json
{
  "question_id": "...",
  "revision_id": "...",
  "input_sha256": "...",
  "status": "rule_accepted|no_match|needs_review|invalid",
  "mappings": [
    {
      "node_id": "...",
      "role": "primary|secondary|supporting",
      "reason": "...",
      "evidence_quote": "...",
      "confidence_level": "high|medium|low",
      "rule_ids": ["QKM-3", "QKM-4"]
    }
  ],
  "reason": "status 说明",
  "abstain": false
}
```

## 8. Rule-based Accepted（QKM-8）

一条映射成为 `rule_accepted` 必须同时满足：

1. question_id/revision_id 明确，Revision 匹配；
2. 输入哈希与快照一致；
3. 节点来自 KFC-0.1 且存在；
4. 角色符合 QKM-3；
5. 证据引文逐字存在于题目输入；
6. 置信非 low；
7. 无违反 QKM-4 的排除项；
8. 程序 Schema/节点/角色/证据校验通过；
9. 输出记录完整追溯信息。

`rule_accepted` 表示符合本 Rulebook 并通过程序校验，**不表示绝对正确或专家认证**。

## 9. 程序校验（QKM-9）

- 169 道题全部有输出或明确 `needs_review`；
- 节点 ID 存在且同 subject；
- 角色合法、顺序正确；
- 证据引文可在输入文本中找到；
- Revision 与输入一致；
- 输出与输入哈希匹配；
- `no_match` 必须无 mappings；`rule_accepted` 必须至少一条合法映射；
- 违反者不得进入 accepted 集合。

## 10. 与 QCore 的边界（QKM-10）

- QCore 是正式题目事实唯一来源；本资产是派生映射。
- 不覆盖 `Question Core/data/knowledge_map/question_knowledge_v1.jsonl`。
- 不修改题目、答案、解析、Revision 或发布状态。
- 新版本由 Owner 决定是否切换消费端；本轮不接 DeepTutor 生产。

## 11. 非目标（QKM-11）

- 不以映射率作为成功标准；7 条 no_match 可继续保留。
- 不设置专家签字；Rule-based Accepted 仅供规则化消费。
- 不做全量教辅导入、RAG、学习分析。
