# Contracts

| 文件 | 用途 |
|---|---|
| `asset_metadata.schema.json` | 所有派生资产必须携带的元数据字段（版本、输入哈希、Rulebook/模型/Prompt、输出哈希、验证/接受状态） |
| `consumer_contract.json` | 消费端版本选择、角色/方向/状态语义、fail-closed 条件 |

规则：

1. 消费端必须显式指定 `asset_version`，不得“取最新”。
2. `needs_review` / `unresolved` / `invalid` / `no_match` 不得被自动升级或当作肯定事实。
3. `prerequisite` 只消费 `rule_accepted_prerequisite`；`related` 不得作前置。
4. 题目映射消费前必须校验 Revision 与输入哈希。
5. 节点 ID 必须能在声明的 KFC 版本中解析。
