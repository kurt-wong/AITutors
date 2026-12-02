# Knowledge Relations — KR-0.2

本目录生产 **知识关系判定资产**。当前范围：KFC-0.1 中 90 条 `prerequisite`。

## 输入

- `Knowledge Intelligence/Knowledge Canonical`（KFC-0.1，7,230 节点 / 5,056 关系）
- V0.1-usable 节点定义/边界（经 KFC 指针回读）
- 原始证据引文（KFC relation evidence_refs）

## 方向定义

`source → target` 表示 **source 是 target 的前置知识**。不允许反向解释，不允许机械交换。

## Rulebook

- `rulebooks/KR-RULEBOOK-0.2.md`
- `rulebooks/KR-RULEBOOK-0.2.json`（机器可读，哈希写入 manifest）
- 判定原则：定义/方法/文本/解题四类强证据；拒绝章节顺序、词形相似、共现、泛化常识、
  应用反向、同级并列；证据不足可 abstain；`semantic_derived` 永不升级为 prerequisite。

## 生产

```powershell
cd "Knowledge Intelligence/Knowledge Relations"
python build_kr_0_2.py              # 全量、可续跑
python build_kr_0_2.py --limit 2    # 冒烟
python build_kr_0_2.py --validate-only
```

- 本地模型：Ollama `qwythos-9b:latest`（实际 digest 写入 manifest）
- Prompt 版本：`KRP-0.2`；输入/输出/Prompt/Rulebook 哈希全部记录
- 原始模型输出：`v0.2/raw/relations_raw.jsonl`（保留，不覆盖）

## 产物

| 文件 | 内容 |
|---|---|
| `v0.2/results.jsonl` | 90 条判定结果（含 decision/direction/rule_ids/证据/置信/path_eligible） |
| `v0.2/validation.json` | 程序校验、DAG、决策统计、错误 |
| `v0.2/manifest.json` | 资产元数据、输入/输出哈希、模型/Prompt/Rulebook |
| `v0.2/raw/` | 原始 LLM 输出与调用元数据 |

## 状态与消费

- `rule_accepted_prerequisite`：通过程序校验，可进入 prerequisite 集合。
- `rule_accepted_related`：仅关联推荐，不得作前置。
- `rule_rejected`：不成立。
- `needs_review`：方向可疑/证据不足/循环降级，不可自动消费。
- `unresolved`：不可判定。

只有 `rule_accepted_prerequisite` 且 `path_eligible=true` 的记录可供学习路径使用。`path_eligible`
要求 source_evidence、非 low 置信、方向正确、无环。Rule-based Accepted 不是专家认证。

## 边界

不修改 KFC-0.1、V0.1-usable、QCore 或 DeepTutor；不建数据库；不做 RAG/学习分析。
