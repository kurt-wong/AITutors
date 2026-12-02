# Question Mapping — QKM-0.2

本目录生产 **QCore 题目—知识节点映射资产**。当前范围：169 道已发布正式题目
（162 既有映射 + 7 no_match，全部重新规则化复核）。

## 输入

- QCore Student API 当前发布题目（`GET /student/questions/{id}`）
- KFC-0.1 规范节点（同 subject 候选）
- Rulebook `QKM-0.2`
- 既有映射 `Question Core/data/knowledge_map/question_knowledge_v1.jsonl`（只读参考，不覆盖）

## Rulebook

- `rulebooks/QKM-RULEBOOK-0.2.md`
- `rulebooks/QKM-RULEBOOK-0.2.json`
- 角色：Primary（核心考查）/ Secondary（明确涉及）/ Supporting（必要工具/背景）。
- 禁止关键词唯一依据、背景滥用、强制覆盖；允许 `no_match` 与 `needs_review`。

## 生产

```powershell
cd "Knowledge Intelligence/Question Mapping"
python build_qkm_0_2.py --limit 2
python build_qkm_0_2.py              # 全量、可续跑
python build_qkm_0_2.py --validate-only
```

- 本地模型：Ollama `qwythos-9b:latest`（digest 写入 manifest）
- Prompt 版本：`QKMP-0.2`
- 每题输入快照：`v0.2/inputs.jsonl`（题目文本、候选节点、Revision、输入哈希）
- 原始输出：`v0.2/raw/mappings_raw.jsonl`

## 产物

| 文件 | 内容 |
|---|---|
| `v0.2/results.jsonl` | 169 行映射结果（status/mappings/证据/置信） |
| `v0.2/validation.json` | 程序校验与统计 |
| `v0.2/manifest.json` | 元数据、输入/输出哈希、模型/Prompt/Rulebook |
| `v0.2/inputs.jsonl` | 输入快照与候选集 |

## 状态

- `rule_accepted`：通过 Rulebook + 程序校验（Revision、输入哈希、节点、角色、证据）。
- `no_match`：无可靠匹配，保留。
- `needs_review`：歧义/证据不足，不可自动消费。
- `invalid`：校验失败，不可消费。

`rule_accepted` 是规则化接受，不是专家认证，也不代表 100% 正确。

## 与 QCore 的关系

QCore 是正式题目唯一事实源。本产物独立版本化，**不覆盖**
`Question Core/data/knowledge_map/question_knowledge_v1.jsonl`，不修改题目/答案/解析/Revision/发布状态。
消费端需显式指定 `QKM-0.2` 并校验 Revision 与输入哈希；本轮不接入 DeepTutor 生产。
