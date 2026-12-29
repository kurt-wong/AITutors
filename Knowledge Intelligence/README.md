# Knowledge Intelligence — AITutors 知识智能层

Knowledge Intelligence（KI）是 AITutors 的**派生知识语义资产管理模块**，位于 Preprocessing、QCore、DeepTutor 之间，负责把原始资料、正式题目和学习行为连接成可追溯、可版本化、可消费的知识语义资产。

它**不是**新的事实数据库：

| 模块 | 负责 | 不负责 |
|---|---|---|
| Preprocessing | PDF/OCR/Manifest/原始文档结构与来源证据 | 知识语义判定、题目映射 |
| Question Core | 正式题目、答案、解析、Revision、发布状态 | 知识节点、映射、学习记录 |
| **Knowledge Intelligence** | 知识规范化、知识关系、题目映射、教辅语义资产、检索资产 | 正式题目事实、学生行为事实 |
| DeepTutor | Chat、练习、Attempt、LearningEvidence、ErrorRecord | 第二套题目/知识事实源 |

## 目录

```text
Knowledge Intelligence/
├── Knowledge Foundation/        # 只读消费 Preprocessing V0.1-usable 的说明与适配
├── Knowledge Canonical/         # KFC-0.1 规范节点/关系层（已迁移，保留历史）
├── Knowledge Relations/         # 关系判定 Rulebook 与 KR-0.2 结果
├── Question Mapping/            # 题目映射 Rulebook 与 QKM-0.2 结果
├── NLP/                         # PLANNED
├── Teaching Materials/          # IMPLEMENTED (Learning Material Library integration)
├── Retrieval/                   # IMPLEMENTED
├── Learning Analytics/          # PLANNED
├── contracts/                   # 资产元数据/消费端契约
├── manifests/                   # 资产索引与版本清单
└── knowledge_intelligence/      # 本地 LLM 客户端、哈希、校验、公共工具
```

## 权威输入

| 资产 | 位置 | 版本/哈希 | 状态 |
|---|---|---|---|
| Knowledge Foundation | `Preprocessing/knowledge_foundation/v0.1_usable/` | `V0.1-usable`，Manifest SHA-256 `56076aee…4598ea` | Owner/MIMO 接受，只读 |
| Knowledge Canonical | `Knowledge Intelligence/Knowledge Canonical/` | `KFC-0.1`，manifest 哈希见其 manifest | MIMO PASS |
| QCore 正式题目 | QCore Student API / QCore DB | 175 questions / 193 revisions / 169 published | 事实源，只读 |
| QCore 当前映射 | `Question Core/data/knowledge_map/question_knowledge_v1.jsonl` | `km-v1-lexical-20261130` | 历史候选，不覆盖 |

V0.1-usable 已由 Preprocessing 版本库固化（commit `5c3f4d3`），KI 通过 manifest 哈希、路径和只读适配器消费，不复制可独立修改的基线。

## 资产版本

| 资产类型 | 当前版本 | 生产者 | 消费方式 |
|---|---|---|---|
| Knowledge Foundation | `V0.1-usable` | Preprocessing | 只读引用 |
| Knowledge Canonical | `KFC-0.1` | KI | 查询 API/CLI |
| Knowledge Relations | `KR-0.2` | KI（Rulebook + LLM + 程序校验） | 指定版本 + fail-closed |
| Question Mapping | `QKM-0.2` | KI（Rulebook + LLM + 程序校验） | 指定版本 + fail-closed |
| Teaching Materials / Retrieval | `IMPLEMENTED` | KI / Retrieval | Learning Material Library + retrieval adapters |
| Learning Analytics | `PLANNED` | — | 未实现 |

## 版本与消费规则

1. 任何派生资产必须带 `asset_metadata`（见 `contracts/asset_metadata.schema.json`）。
2. 消费端必须显式指定资产版本；版本不匹配或校验失败必须 fail-closed，不得回退到未验证候选。
3. 旧版本永久保留；新版本独立路径、独立 Manifest，不覆盖 KFC-0.1 或 QCore 当前映射。
4. `no_match` / `needs_review` / `unresolved` 是一等状态，不得为了覆盖率升级。
5. 只有 Rulebook + 程序校验通过的记录才能标记 `rule_accepted`；这不是专家认证。
6. LLM 不直接写 QCore、DeepTutor 或 V0.1-usable。

## 当前状态

- KFC-0.1：已迁移至 `Knowledge Canonical/`，build/check/validate/29 tests 通过。
- KR-0.2 / QKM-0.2：Rulebook 与生产脚本见对应目录；结果与哈希以 `manifests/asset_index.json` 为准。
- NLP / Learning Analytics：仅目录与职责说明，`PLANNED`。
- Teaching Materials / Retrieval：已实现；教辅资料库与检索适配器见 `Retrieval/`。
