# AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01 — DSH 执行报告

- Task: `AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01`
- Executor: DSH
- Date: 2026-12-02 / 2026-12-03
- MIMO independent review: PENDING
- Owner final decision: PENDING
- Execution: Part A Git 固化 → Knowledge Intelligence 建立 → 资产归位 → Rulebook → LLM 判定 → 程序验证 → 报告

## 1. 执行摘要与最终状态

```text
Part A  P1/KFC-0.1 Git 固化 + V0.1-usable 纳入 Preprocessing Git   PASS
Part B  Knowledge Intelligence 独立模块与资产归位                   PASS
Part C  KR-0.2 90 条关系判定（Rulebook + 本地 LLM + 程序校验）       CONDITIONAL_PASS
Part D  QKM-0.2 169 道题映射（Rulebook + 本地 LLM + 程序校验）       CONDITIONAL_PASS
```

主体目标已完成：

- Root 已通过复核的 `312646583..949e10d54` 已推送；DeepTutor 保持 `d864ff8bf` 0/0。
- V0.1-usable 已逐字节纳入 Preprocessing Git 并推送（`3a5e822..5c3f4d3`，428 files / 73,561,701 bytes，Manifest SHA 不变）。
- `Knowledge Intelligence/` 独立模块建立；KFC-0.1 以 `git mv` 归位，R100 重命名，功能/哈希不变，29 tests 通过。
- KR-0.2：90 条 prerequisite 全部处理；10 accepted prerequisite / 62 accepted related / 18 needs_review；DAG 无环；10 path-eligible。
- QKM-0.2：169 道题全部处理；144 rule_accepted / 24 needs_review / 1 no_match / 0 invalid；Primary 129 / Secondary 115 / Supporting 78。
- Rulebook、Prompt、模型、输入/输出哈希、原始 LLM 输出全部保留；消费契约与 fail-closed 规则已建立。
- 未新增 RAG、教辅导入、Learning Analytics、数据库或 QCore/DeepTutor 改动。

`CONDITIONAL_PASS` 的原因：42 条结果（18 关系 + 24 映射）因证据引文未能逐字核验或候选不确定而保持 `needs_review`；另有 1 题 `no_match`。这些是 Rulebook 要求的保守结果，不是伪造通过；详见 §8/§11/§13。

## 2. 三仓库执行前后 Git 状态

| 仓库 | 起始 HEAD | 最终 HEAD | 远端 | 结果 |
|---|---|---|---|---|
| Root | `949e10d54`（ahead 2） | `407e82286` + 本报告提交 | `origin/main` | Part A 已 push；新 KI 提交本地未 push |
| DeepTutor | `d864ff8bf` | `d864ff8bf` | `fork/aitutor/deeptutor-integration` | 0/0，未改 |
| Preprocessing | `3a5e822` | `5c3f4d3` | `origin/main` | 基线已提交并 push，0/0 |

- Root gitlink：DeepTutor `d864ff8bf` / Preprocessing `5c3f4d3`。
- Preprocessing 既有 8 个 tracked dirty 文件与 64 个 untracked 条目未纳入基线提交。
- DeepTutor tracked dirty 仍只有既有 `web/next-env.d.ts`。

## 3. P1/KFC-0.1 推送结果

- Root：`312646583..949e10d54`，fast-forward，无 force/rebase。
- DeepTutor：已在此前任务推送 `a8d64e938..d864ff8bf`，本任务复核 0/0。
- 推送前确认远端无未知提交、提交范围仅 P1/KFC 成果；推送后 fetch 复核本地 = 远端。

## 4. V0.1-usable 纳入 Preprocessing Git

| 项 | 结果 |
|---|---|
| 路径 | `Preprocessing/knowledge_foundation/v0.1_usable/` |
| 提交 | `5c3f4d3 feat(knowledge): vendor accepted V0.1-usable knowledge baseline` |
| 文件 | 428（排除 8 个 `__pycache__/*.pyc`） |
| 字节 | 73,561,701 |
| Manifest SHA-256 | `56076aee5556b3dcdc4dc5d4c3e9e4a3597ce306481333c43d92d4a4df4598ea`（提交前后一致） |
| 逐字节验证 | 428/428 staged 内容与工作树一致；0 mismatch |
| 推送 | `3a5e822..5c3f4d3`，0/0 |

关键处理：Preprocessing `.gitattributes` 原本强制 `*.json eol=lf`；基线文件为 CRLF 且 Manifest 哈希按现存字节计算。新增路径级规则：

```text
knowledge_foundation/v0.1_usable/** -text
```

禁止 Git 对该路径做行尾转换，保证提交/检出逐字节一致。`.gitattributes` 本身纳入同一提交，属于必要的仓库配置，不修改基线内容。

## 5. Knowledge Intelligence 目录结构与职责

```text
Knowledge Intelligence/
├── README.md
├── Knowledge Foundation/README.md        # 只读消费 V0.1-usable
├── Knowledge Canonical/                  # KFC-0.1（迁移，29 tests）
├── Knowledge Relations/
│   ├── rulebooks/KR-RULEBOOK-0.2.{md,json}
│   ├── build_kr_0_2.py
│   └── v0.2/{results,validation,manifest}.json*
├── Question Mapping/
│   ├── rulebooks/QKM-RULEBOOK-0.2.{md,json}
│   ├── build_qkm_0_2.py, retry_*.py
│   └── v0.2/{inputs,results,validation,manifest}.json*
├── NLP/                            # PLANNED
├── Teaching Materials/             # PLANNED
├── Retrieval/                      # PLANNED
├── Learning Analytics/             # PLANNED
├── contracts/                      # asset_metadata schema + consumer contract
├── manifests/asset_index.json      # 资产索引
├── knowledge_intelligence/         # Ollama client / hashes / validators
└── tests/                          # 17 tests
```

职责边界：Preprocessing 持有原始资料与 V0.1-usable；QCore 持有正式题目事实；DeepTutor 持有学生行为；
Knowledge Intelligence 只生产派生知识语义资产，不复制基线、不接管学习数据、不写 QCore。

## 6. KFC-0.1 迁移与兼容性

| 检查 | 结果 |
|---|---|
| 迁移方式 | `git mv "Knowledge Canonical" "Knowledge Intelligence/Knowledge Canonical"` |
| Git 识别 | R100（内容零改动） |
| Manifest SHA-256 | `9cbc31c3d7a8f8ba47d1584e037c94a5124958b65f45311030b309cc5062c213`（迁移前后一致） |
| 节点/关系 | 7,230 / 5,056 |
| build/check | `check match=true`（逐字节） |
| validate | `ok=true, errors=[]` |
| 测试 | 29 passed |
| 引用修复 | builder/query 使用基线绝对路径与自身相对根；迁移后无需改数据语义；文档路径已更新为 KI 结构 |

不存在第二份可独立修改的 KFC-0.1；旧路径已无实现副本。

## 7. Knowledge Relations Rulebook（KR-0.2）

文件：

- `Knowledge Relations/rulebooks/KR-RULEBOOK-0.2.md`（hash `e7e91930…`）
- `Knowledge Relations/rulebooks/KR-RULEBOOK-0.2.json`（hash `a6a20d95…`）

固定方向：`source → target` = source 是 target 的前置知识。

Rulebook 覆盖：输入完整性、定义/方法/文本/解题四类强证据、拒绝章节顺序/词形相似/共现/泛化常识/
应用反向/同级并列、反向不机械交换、abstain、置信等级、状态集合、Schema、DAG、程序校验、
不追求 90/90。

## 8. 90 条 prerequisite 判定结果

| 指标 | 数量 |
|---|---:|
| 输入 | 90 |
| 已处理 | 90（raw 90 / results 90） |
| `rule_accepted_prerequisite` | 10 |
| `rule_accepted_related` | 62 |
| `needs_review` | 18 |
| `rule_rejected` | 0 |
| `unresolved` | 0 |
| path_eligible | 10 |
| 置信 | high 25 / medium 65 / low 0 |
| 有向环 | 0 |

主要规则引用：KR-4.3（related 降级）56、KR-3.1（章节顺序）45、KR-3.2（词形相似）41、
KR-3.5（应用反向）31、KR-2.1（定义依赖）27、KR-3.7（同级并列）21。

18 条 `needs_review` 的原因均为：模型给出的 evidence_quote 不能逐字回查到输入证据（模型改写/拼接），
按 Rulebook 降级，不进入 accepted prerequisite。没有为了覆盖率交换方向或放宽证据。

## 9. prerequisite DAG 验证

- 对 10 条 accepted prerequisite 构建有向图，DFS 检测无环（cycle_edges `[]`）。
- 所有 accepted prerequisite：source_evidence、方向 `source_is_prerequisite_of_target`、
  置信非 low、引文存在；`path_eligible=true`。
- `semantic_derived` 未被升级（本轮 90 条全部 source_evidence）。
- 若出现环，验证器会将环上边全部降级 `needs_review`；本轮未触发。

## 10. Question-Knowledge Mapping Rulebook（QKM-0.2）

文件：

- `Question Mapping/rulebooks/QKM-RULEBOOK-0.2.md`（hash `ec6f69ce…`）
- `Question Mapping/rulebooks/QKM-RULEBOOK-0.2.json`（hash `f4815879…`）

固定角色：Primary（核心考查，默认 1、最多 2 且分别说明）/ Secondary（明确涉及）/
Supporting（必要工具/背景，不当作考查目标），输出顺序 primary→secondary→supporting。

禁止关键词唯一依据、背景滥用、强制覆盖；允许 `no_match` 与 `needs_review`；证据必须逐字来自题目输入；
Revision 与输入哈希必须匹配；Rule-based Accepted 需程序校验，不是专家认证。

## 11. 169 道题重新映射结果

| 指标 | 数量 |
|---|---:|
| 输入 / 已处理 | 169 / 169（inputs 169、raw 169、results 169） |
| `rule_accepted` | 144 |
| `needs_review` | 24 |
| `no_match` | 1 |
| `invalid` | 0 |
| 有映射题目 | 144 |
| 平均映射数（accepted 行） | 2.24 |

旧口径对照（只读比较，未改写旧文件）：

| 旧状态 | 新 rule_accepted | 新 needs_review | 新 no_match |
|---|---:|---:|---:|
| mapped 162 | 139 | 22 | 1 |
| no_match 7 | 5 | 2 | 0 |

- 7 条旧 no_match 中 5 条获得可验证映射，2 条仍需人工复核；未为覆盖率强行映射。
- 144 条 accepted 行全部通过节点存在/同科/角色/顺序/证据/Revision/输入哈希校验。
- 167 条校验告警由 24 行“无有效映射”、11 次候选外节点与若干非逐字引文组成；失败映射或整行
  不会进入 accepted 集合，不是 169 行整体失败。

## 12. Primary / Secondary / Supporting 分布

| 角色 | 数量 |
|---|---:|
| primary | 129 |
| secondary | 115 |
| supporting | 78 |

所有 accepted 行角色顺序合法；primary 超 2 的映射会被降级，本轮未触发。

## 13. `no_match` / `needs_review` 处理

- QKM `no_match` = 1：模型判定候选中没有与核心考查目标相符的节点；保留，不猜测。
- QKM `needs_review` = 24：主要因 evidence_quote 非逐字（22 条旧 mapped、2 条旧 no_match）；
  部分行仍保留通过校验的部分映射供审计，但整行不进入消费集合。
- KR `needs_review` = 18：全部为证据引文不可逐字核验。
- 这些状态在 `results.jsonl` 中显式保留，消费端必须 fail-closed，不得自动升级。

## 14. 模型、Prompt、Rulebook 与哈希

| 项 | 值 |
|---|---|
| 模型 | Ollama 本地 `qwythos-9b:latest` |
| 模型 digest | `771170c6cdcdbff59e8ff74f9bd50c79eef09af249034375e7cc9f2d7a12451e` |
| 历史模型 `qwen3.5:9b` | 本机**不存在**；未强行声称使用 |
| 外部 API | 未使用（无 DeepSeek/外部付费调用） |
| KR Rulebook hash | `a6a20d955ba21f0dc19385027a11b6b592fb9b62b0efaa182ab728c7d7e7c679` |
| KR Prompt | `KRP-0.2`，hash `e30d2e7518295cf158b5c24f9ee951f58c49227e0a9145aff8d961b29f81d6b8` |
| KR results hash | `fb6ec8e907b38ac269c9e34ead73d898fed9fc859ac9ae33c8b190f3560dd6fc` |
| QKM Rulebook hash | `f48158795f8f7b39fc0b9d13a97a88411a3541536c9e430e7d5a031a2917d4a3` |
| QKM Prompt | `QKMP-0.2`，hash `7b8121f5d61f258db722556059ed8029a7069e5bb8145507ef4d88ffd98e213d` |
| QKM inputs hash | `868570f35d4f1d36ec8dd813829568b5f48c5bc547dc7fb97d2643cd8ce1cc80` |
| QKM results hash | `100d8dbaf1c9a11ad747f93012ca751d944191cbd5ad7ee57ea1396572b7838b` |
| KR manifest | `84117bfeaee130de3a7ccb49766b9cc657832b937871abbe7ea7a9ca8ae4d177` |
| QKM manifest | `974ac40c10b918f543a598d871246dae1a8c0fcecd49e82df51c3972575a1b7c` |

原始模型输出、调用耗时、attempts、prompt hash 均在 `v0.2/raw/*.jsonl` 保留；未保存模型权重或缓存。

## 15. 程序校验与回归测试

| 测试/校验 | 命令 | 结果 |
|---|---|---|
| KFC tests | `pytest Knowledge Intelligence/Knowledge Canonical/tests` | 29 passed |
| KFC check | `python -m knowledge_canonical.cli check` | match=true |
| KI tests | `pytest Knowledge Intelligence/tests` | 17 passed |
| QCore 映射/Student API | `pytest Question Core/tests/strict_adapter/test_knowledge_map.py test_student_api.py` | 18 passed |
| DeepTutor P1/P0 | `pytest tests/api/test_qc_learning.py test_qc_text_learning.py test_router_loader.py` | 28 passed |

- 关系/映射结果均由 `knowledge_intelligence.validation` 独立校验：Schema、节点存在、同科、角色、
  证据逐字、Revision、输入哈希、DAG。
- 未重跑完整 `tests/api`：本任务未修改 DeepTutor 代码；P1 全量结果（1241 passed / 8 已知 Windows
  环境失败 / 23 skipped）仍有效。
- 前端未改动，typecheck 不适用。

## 16. QCore 正式数据库前后对比

| 表/状态 | 前 | 后 |
|---|---:|---:|
| qcore_questions | 175 | 175 |
| qcore_revisions | 193 | 193 |
| qcore_question_instances | 175 | 175 |
| qcore_answer_rows | 375 | 375 |
| qcore_asset_refs | 424 | 424 |
| qcore_candidates | 193 | 193 |
| qcore_evidence_records | 796 | 796 |
| qcore_material_refs | 133 | 133 |
| qcore_state_history | 585 | 585 |
| published / unpublished | 169 / 6 | 169 / 6 |

QCore 正式题目、答案、解析、Revision、发布状态未修改；旧映射文件
`question_knowledge_v1.jsonl` 未覆盖（hash `bb7417a6…` 只读校验）。

## 17. DeepTutor P0/P1 数据前后对比

| 项 | 前 | 后 |
|---|---:|---:|
| 学习记录 Attempt | 9 | 9 |
| LearningEvidence | 9 | 9 |
| ErrorRecord | 2 | 2 |
| 重复 request_id | 0 | 0 |

DeepTutor Chat/P0/P1 代码与数据未改；本任务只在 KI 内读取 QCore 内容。

## 18. Preprocessing dirty 保护

- 8 个既有 tracked dirty 文件（bugs.md、data/ocr_page_usage.json、log.md、logs/ocr_batch_log.txt、
  ocr_service/batch_convert_pdf.py、prd.md、scripts/pac_ocr_runner.py、scripts/reslice_pipeline.py）未 stage。
- 64 个既有 untracked 条目（其他 knowledge_foundation 版本、reslice 输出等）未 stage。
- 仅新增 `knowledge_foundation/v0.1_usable/` 与 `.gitattributes` 路径规则。
- V0.1-usable 文件内容与 Manifest 哈希提交前后一致。

## 19. 新增提交、哈希与 push 状态

| 仓库 | 提交 | 状态 |
|---|---|---|
| Root | `dca5409fe feat(knowledge): establish Knowledge Intelligence module` | 本地，未 push |
| Root | `407e82286 feat(knowledge): produce KR-0.2 and QKM-0.2 rule-based assets` | 本地，未 push |
| Root | 本报告提交 | 本地，未 push |
| Preprocessing | `5c3f4d3 feat(knowledge): vendor accepted V0.1-usable knowledge baseline` | 已 push，0/0 |
| Root | `949e10d54`（P1/KFC） | 已 push，0/0 |

- 新 KI 成果未 push（按任务要求待 MIMO 复核；未伪装正式接受）。
- Preprocessing 远端 `origin/main` = `5c3f4d3`。
- Root gitlink 已更新为 Preprocessing `5c3f4d3`、DeepTutor `d864ff8bf`。

## 20. 未完成事项、阻塞项与后续建议

非阻断待处理：

1. KR 18 条 `needs_review`：模型引文非逐字；建议下一轮引入“从题目/证据句子中选择编号”的
   锚定式 Prompt，减少改写。
2. QKM 24 条 `needs_review`、1 条 `no_match`：多数为引文非逐字；另有 2 条旧 no_match 仍未可靠映射。
3. 旧 162 条 mapped 中有 22 条降为 needs_review、1 条 no_match；需人工/规则复核后再决定是否消费。
4. Rule-based Accepted 不是专家认证；本轮未设置专家签字（按任务要求），但质量校准仍建议后续做
   Gold Set 抽样。
5. 本轮未启动 Teaching Materials、Retrieval/RAG、Learning Evidence Binding 实现、Learning Analytics。

无真实阻塞：本地模型可用、远端可 push、基线哈希一致、QCore/DT 数据安全。

## 21. MIMO 复核材料与复现步骤

```powershell
# 1) 基线完整性
Get-FileHash "Preprocessing\knowledge_foundation\v0.1_usable\manifest.json" -Algorithm SHA256
# 期望 56076aee...4598ea

# 2) KFC-0.1 迁移与自检
cd "Knowledge Intelligence\Knowledge Canonical"
python -m knowledge_canonical.cli check
python -m knowledge_canonical.cli validate
python -m pytest tests -q

# 3) KI 校验测试
cd ".."
python -m pytest tests -q

# 4) 资产索引与哈希
python manifests\update_index.py
Get-Content manifests\asset_index.json

# 5) 结果复核
Get-Content "Knowledge Relations\v0.2\results.jsonl" | Measure-Object -Line
Get-Content "Question Mapping\v0.2\results.jsonl" | Measure-Object -Line
Get-Content "Knowledge Relations\v0.2\validation.json"
Get-Content "Question Mapping\v0.2\validation.json"

# 6) 模型信息（如需复跑）
ollama list
ollama show qwythos-9b:latest
```

复核重点：KFC R100 迁移与哈希；KR/QKM Rulebook 与结果状态；DAG；169/90 行完整性；
QCore/DT 前后数据；Git 提交边界与未 push 状态；Preprocessing 8 dirty 保护。

## 最终状态

```text
P1_GIT_SOLIDIFICATION            PASS
V01_USABLE_IN_PREPROCESSING_GIT  PASS
KNOWLEDGE_INTELLIGENCE_MODULE    PASS
KFC_MIGRATION                    PASS
KR_RULEBOOK                      PASS
KR_0_2                           CONDITIONAL_PASS
QKM_RULEBOOK                     PASS
QKM_0_2                          CONDITIONAL_PASS
CONSUMER_CONTRACT                PASS
REGRESSION                       PASS
DATA_SAFETY                      PASS
GIT_BOUNDARY                     PASS

KNOWLEDGE_INTELLIGENCE_FOUNDATION CONDITIONAL_PASS

RAG_IMPLEMENTATION               DEFERRED
TEACHING_MATERIALS               DEFERRED
LEARNING_ANALYTICS               DEFERRED

DSH_EXECUTION                    COMPLETE
MIMO_REVIEW                      PENDING
OWNER_ACCEPTANCE                 PENDING
```

`CONDITIONAL_PASS` 的关闭条件：对 18 条 KR needs_review 与 24 条 QKM needs_review 做锚定式证据复核；
对旧映射降级的 22+1 条做抽样人工/规则复核；完成前不得把这些行升级为 accepted。
