# AITUTORS-KR-QKM-ANCHORED-EVIDENCE-QUALITY-IMPROVEMENT-01 — DSH 执行报告

- Task: `AITUTORS-KR-QKM-ANCHORED-EVIDENCE-QUALITY-IMPROVEMENT-01`
- Executor: DSH
- Date: 2026-12-03
- MIMO independent review: PENDING
- Owner final decision: PENDING
- Scope: only 18 KR `needs_review` + 24 QKM `needs_review` + 1 QKM `no_match` (43 records)
- No new modules, no full KR/QKM rerun, no push

## 1. 执行摘要

| 项 | 结果 |
|---|---|
| 43 条全部完成调查和最终处置 | 是（18 KR + 25 QKM） |
| 原 v0.2 资产 | 逐字节未变（结果/manifest hash 校验通过） |
| KR-0.3 | 18 条：7 accepted prerequisite / 3 accepted related / 8 needs_review |
| QKM-0.3 | 25 条：22 rule_accepted / 2 needs_review / 1 no_match / 0 invalid |
| 43 条合计 | 32 accepted / 10 needs_review / 1 no_match |
| accepted 证据 | 全部来自原文 anchor，逐字相等，带 offset；0 伪造/改写/拼接 |
| 规则变更 | 无；沿用 KR-0.2 / QKM-0.2 业务规则，仅新增锚定式证据 Prompt |
| 测试 | KI 39 passed；KFC 29；QCore 18；DeepTutor 23 |
| 数据安全 | QCore / DeepTutor / Preprocessing / KFC / v0.2 全部未变 |
| Git | 本轮本地提交，未 push；Root 原有 3 个未推提交仍未 push |

核心结论：问题主要不是“原始证据不足”，而是 **v0.2 让模型自由书写 evidence_quote**，模型改写/概括/拼接甚至写入答案 JSON 元数据。改为“程序切分原文 anchor → 模型只选 anchor id → 程序还原引文 → 规则判定”后，43 条中 32 条获得可逐字核验的 accepted，10 条因确实无可用 anchor 或候选不匹配保留 needs_review，1 条保留 no_match。

## 2. 执行基线与 Git 状态（现场核验）

| 仓库 | HEAD | origin/main | ahead/behind | 状态 |
|---|---|---|---|---|
| Root | `061bf0852` | `949e10d54` | 0/3 | 原有 3 个 KI 提交未 push |
| DeepTutor | `d864ff8bf` | `d864ff8bf` | 0/0 | 未改 |
| Preprocessing | `5c3f4d3` | `5c3f4d3` | 0/0 | 8 tracked dirty 原样保留 |

- Root 的 `dca5409fe` / `407e82286` / `061bf0852` 在任务开始前已存在，未 push；本任务不 push。
- DeepTutor/Preprocessing gitlink 仍为 `d864ff8bf` / `5c3f4d3`。
- 未执行 `reset --hard`、`clean`、`git add .`、force push 或历史重写。

## 3. 43 条记录逐条根因分类

根因由程序比较 v0.2 模型引文与原始证据/题目文本得出，**不以模型自己的解释作为证据**。完整逐条分类见 [ki43-root-cause.json](Knowledge%20Intelligence/assessments/ki43-root-cause.json)。

### 3.1 KR 18 条

| 根因 | 数量 | 说明 |
|---|---:|---|
| `quote_unsupported_or_composed` | 10 | 引文不是原文，模型自行概括/拼接 |
| `empty_quote` | 3 | 模型未给引文 |
| `quote_partially_rewritten` | 3 | 与原文相似但改写 |
| `quote_paraphrased` | 1 | 近似原文但有改写 |
| `model_requested_review_despite_verbatim_quote` | 1 | 引文本身逐字，但模型仍选 needs_review |

### 3.2 QKM 24 needs_review + 1 no_match

| 根因 | 数量 | 说明 |
|---|---:|---|
| `quote_not_verbatim` | 22 | 引文改写/拼接/取自答案 JSON 元数据 |
| `candidate_retrieval_miss` | 2 | 正确节点被旧候选集漏掉，模型给出候选外节点 |
| `model_no_candidate_match` | 1 | 英语阅读理解，无对应知识节点 |

### 3.3 关键发现

1. 原始输入基本完整；失败集中在**证据表达方式**，不是输入缺失。
2. v0.2 Prompt 允许模型自由写 `evidence_quote`，模型倾向概括、拼接、规范化下标，甚至把答案 JSON 字段当证据。
3. 部分 QKM 失败是**候选检索召回不足**，不是知识体系无节点；2 条可通过扩展候选解决。
4. 1 条英语阅读题是真正的知识体系覆盖不足，应保留 `no_match`。

## 4. 锚定式证据流程与技术实现

### 4.1 两阶段

```text
原始输入
  → [程序] 切分为逐字 anchor（id / text / start / end）
  → [LLM Step 1] 只选 anchor_id（不写引文）
  → [程序] 校验 id，还原 quote = 原文切片
  → [LLM Step 2] 基于选中的 anchor 做语义判定，只返回 anchor_id
  → [程序] 还原每个映射的 quote/offset，做确定性校验
```

### 4.2 实现

- `knowledge_intelligence/anchors.py`：按句号/问号/换行切分，超长句按逗号切；每个 anchor 的 `text == source[start:end]`，偏移严格可回查。
- Step 1 Prompt：只允许选 anchor id；无相关证据返回空列表。
- Step 2 Prompt：Rulebook + 节点定义/candidates + 选中 anchor；输出 `evidence_anchor_ids` 子集，不写引文。
- 程序还原：`evidence_quote` 直接取 anchor 文本；**不做任何拼接**；跨段拼接在结构上不可能通过。
- 过滤：QKM 剔除 `[小问 5]`、`[材料]` 这类纯节标记，剔除 `"answer_type"`/`"slot_bindings"` 等答案 JSON 元数据。
- 候选扩展：原候选 + v0.2 原始节点（同科且真实存在）+ 题干中出现的节点名/别名，最多 25 个；不改变节点库。
- 节点 ID 修复：模型输出带 `| 名称` 或漏 subject 段时，仅当唯一候选的末段匹配才归一；记录 `node_id_repaired_from`；不做模糊猜测。
- 校验：`knowledge_intelligence/anchored.py` 检查 anchor 存在、quote 精确、节点存在/同科、角色顺序、primary≤2、revision/input hash、low confidence、abstain、DAG 并集。

### 4.3 证据不足的处理

- Step 1 返回空 → 直接 `needs_review`（KR 8 条属于此类）。
- 候选无匹配 → `no_match`（QKM 1 条）。
- 模型 step2 失败/截断 → 重试；仍失败则 `needs_review`，不伪造引文。
- 证据提取成功 ≠ 语义成立：step2 仍必须按 Rulebook 判定；不因“选中了 anchor”自动 accepted。

## 5. KR-0.3 结果

文件：[results.jsonl](Knowledge%20Intelligence/Knowledge%20Relations/v0.3/results.jsonl) / [validation.json](Knowledge%20Intelligence/Knowledge%20Relations/v0.3/validation.json) / [manifest.json](Knowledge%20Intelligence/Knowledge%20Relations/v0.3/manifest.json)

| 状态 | 数量 |
|---|---:|
| rule_accepted_prerequisite | 7 |
| rule_accepted_related | 3 |
| needs_review | 8 |
| rule_rejected / unresolved | 0 / 0 |
| path_eligible | 7 |
| 有向环 | 0 |

8 条 needs_review 的原因一致：Step 1 未找到能直接支撑该关系的逐字 anchor（证据不足），未降格包装成 prerequisite。

方向/规则守护：仅 source_evidence；方向必须 `source_is_prerequisite_of_target`；置信非 low；与 v0.2 已接受 10 条 prerequisite 合并做 DAG 校验，无环。

## 6. QKM-0.3 结果

文件：[results.jsonl](Knowledge%20Intelligence/Question%20Mapping/v0.3/results.jsonl) / [validation.json](Knowledge%20Intelligence/Question%20Mapping/v0.3/validation.json) / [manifest.json](Knowledge%20Intelligence/Question%20Mapping/v0.3/manifest.json)

| 状态 | 数量 |
|---|---:|
| rule_accepted | 22 |
| needs_review | 2 |
| no_match | 1 |
| invalid | 0 |
| 角色 primary / secondary / supporting | 22 / 21 / 22 |

- 22 条 accepted 的每个映射都有逐字 anchor，`evidence_quote == source[start:end]`。
- 2 条 needs_review：`69dd6feb…`（答案 JSON 元数据被剔后，模型未给出可用语法节点映射）、`b8858d3f…`（Step 1 无 anchor）。
- 1 条 no_match：`580e95ee…` 英语阅读理解；现有 KFC-0.1 英语节点是词汇/语法，不覆盖阅读理解核心目标，保留 no_match，未选“最接近”节点。

## 7. 43 条逐条新旧状态对照

完整表见 [43-record-comparison.md](Knowledge%20Intelligence/assessments/43-record-comparison.md) / [jsonl](Knowledge%20Intelligence/assessments/43-record-comparison.jsonl)。

| record_id | type | v0.2 | failure | v0.3 | evidence | semantic | disposition |
|---|---|---|---|---|---|---|---|
| kfcr2:9bcadb74c7fa0bd6 | kr | needs_review | quote_unsupported_or_composed | needs_review | no | no | needs_review |
| kfcr2:9f791c9a14679ed3 | kr | needs_review | quote_unsupported_or_composed | needs_review | no | no | needs_review |
| kfcr2:afc9f2d35e3f0c24 | kr | needs_review | empty_quote | rule_accepted_prerequisite | yes | yes | accepted |
| kfcr2:e1ca78a0648b2518 | kr | needs_review | model_requested_review_despite_verbatim_quote | rule_accepted_prerequisite | yes | yes | accepted |
| kfcr2:f12186d6fc1d4b12 | kr | needs_review | empty_quote | needs_review | no | no | needs_review |
| kfcr:04c25b6fd4dd00c6 | kr | needs_review | quote_unsupported_or_composed | rule_accepted_prerequisite | yes | yes | accepted |
| kfcr:222a85ed85d31438 | kr | needs_review | quote_unsupported_or_composed | rule_accepted_prerequisite | yes | yes | accepted |
| kfcr:2e722ed38ddd30a8 | kr | needs_review | quote_partially_rewritten | rule_accepted_related | yes | yes | accepted |
| kfcr:3a41a0dcd0d1f2dc | kr | needs_review | empty_quote | rule_accepted_prerequisite | yes | yes | accepted |
| kfcr:41ce40988082f664 | kr | needs_review | quote_unsupported_or_composed | needs_review | no | no | needs_review |
| kfcr:4adc2045133175d2 | kr | needs_review | quote_unsupported_or_composed | rule_accepted_related | yes | yes | accepted |
| kfcr:57e7eadf9ddd38a3 | kr | needs_review | quote_partially_rewritten | needs_review | no | no | needs_review |
| kfcr:7b9bc21e2052a574 | kr | needs_review | quote_unsupported_or_composed | needs_review | no | no | needs_review |
| kfcr:816283e63f3ef67f | kr | needs_review | quote_partially_rewritten | rule_accepted_prerequisite | yes | yes | accepted |
| kfcr:c7cab0f3ba451934 | kr | needs_review | quote_unsupported_or_composed | rule_accepted_related | yes | yes | accepted |
| kfcr:ed4b85a402a5f8ec | kr | needs_review | quote_unsupported_or_composed | needs_review | no | no | needs_review |
| kfcr:f22a3c4f2eccbbff | kr | needs_review | quote_paraphrased | rule_accepted_prerequisite | yes | yes | accepted |
| kfcr:fbd87fecc3f0251c | kr | needs_review | quote_unsupported_or_composed | needs_review | no | no | needs_review |
| 0535c006-b324-45ff-a3b7-570d5843bc0a | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| 11282cf9-8a8f-4f63-b222-54df4a9acc3f | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| 15451cd2-2f53-44cc-8864-206ddb3a05e2 | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| 1f4713c9-3380-45e6-b233-7bb62e91f0fb | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| 2ef18799-b33d-45e7-a823-935f0b158907 | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| 3321f9a6-049b-45e3-9f28-c5a739eed391 | qkm | needs_review | candidate_retrieval_miss | rule_accepted | yes | yes | accepted |
| 49153070-45cf-46f6-8bf7-ced51a1581a4 | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| 51937d94-1d26-41ce-924b-1b9552d7cd74 | qkm | needs_review | candidate_retrieval_miss | rule_accepted | yes | yes | accepted |
| 580e95ee-e2ad-4926-86a8-e2aaa9d17995 | qkm | no_match | model_no_candidate_match | no_match | no | no | no_match |
| 5e0e3227-7e3a-4745-81db-52468c784913 | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| 609f451a-c634-4eaa-8588-6a879c5df2cc | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| 66cfa9e0-70fb-4c20-8161-0122fb6f7244 | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| 69dd6feb-dfc7-4325-ba9d-edd26b74d675 | qkm | needs_review | quote_not_verbatim | needs_review | no | no | needs_review |
| 80d9e1d5-14e7-41a0-ac08-2679ad27afc0 | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| 9673bd10-b644-4258-bbd3-cd0012ba593d | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| 9cc61691-8c6b-42ff-add7-ab64ce92b0d5 | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| abaf6da8-a9dd-4a72-97d1-eb21294d98ab | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| adc93b36-b54c-4939-8221-708a6e23f784 | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| b8858d3f-6177-43fc-b96f-5588e4b93795 | qkm | needs_review | quote_not_verbatim | needs_review | no | no | needs_review |
| d30183bf-f388-406e-8840-2600dcaf2e98 | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| daffa72e-2c27-4aa8-af67-f3a20602ded7 | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| df1ad7e0-55eb-4cce-98e6-f3d4c7015c04 | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| e9f1ee73-7422-4565-afbb-531d3aec85df | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| eefc2830-d5f0-4289-9107-55fa20accc1f | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |
| f4d42fb5-0812-4663-9f44-8e62ffcd14bb | qkm | needs_review | quote_not_verbatim | rule_accepted | yes | yes | accepted |

## 8. Accepted 证据核验结果

- KR-0.3：10 条 accepted 的 `evidence_quote` 均能在 KFC 对应 `evidence_refs` 中逐字找到；`evidence_offsets` 与 anchor 一致；全部 `evidence_verified=true`。
- QKM-0.3：22 条 accepted、65 个映射；每个 `evidence_quote == inputs.text[start:end]`；0 个跨段拼接；0 个答案 JSON 元数据引文；0 个候选外节点。
- 所有 accepted 的 revision 与 input hash 与 v0.2 输入一致。
- 证据不足的 10 条全部保持 needs_review；no_match 保持 no_match；无一条被强制 accepted。

## 9. 仍为 needs_review / no_match 的原因

| 记录 | 状态 | 原因 |
|---|---|---|
| 8 条 KR（见 §7） | needs_review | Step 1 未找到直接支撑关系的逐字 anchor |
| 69dd6feb… | needs_review | 剔除答案 JSON 元数据后，模型未给出可用语法节点映射 |
| b8858d3f… | needs_review | Step 1 无 anchor |
| 580e95ee… | no_match | 英语阅读理解；KFC-0.1 无对应阅读技能节点，候选不匹配 |

这些状态不是流程失败，而是 Rulebook 允许的保守结论；未通过“最接近节点”强行匹配。

## 10. 新版本哈希

| 资产 | 值 |
|---|---|
| KR-0.3 manifest | `32719e2d2bcbb5c51ace4e9e4b7d635eb5276186989e5044643729bd6c31f658` |
| KR-0.3 results | `ac0e1a2993cbde4db4d748066f9a25c2ed38e71004fd529fd6804f143c655e11` |
| QKM-0.3 manifest | `7a618bdab7789926069a04b2c8f1a0f0a1bd0db6fd23672a74d6caf709cb9ff1` |
| QKM-0.3 results | `153cf6944ec2d9c474af38c7fd197c23b5857778bdd4061ce164c61685d683d3` |
| QKM-0.3 inputs | `7497c7b681b9e6b0d317bc1f6c72ed2980b2a5f44e9be6e395adf47cb36fc7b8` |
| 43 comparison | `4d978b93b024672f50f78c5e48de78af2deab224b4773a0da77ee34ea58ae6b4` |
| root cause | `9ca06e702531760e99b78cf29d25502b600bcf5434d97583a2402d8abf350207` |
| KR rulebook | `a6a20d955ba21f0dc19385027a11b6b592fb9b62b0efaa182ab728c7d7e7c679`（未变） |
| QKM rulebook | `f48158795f8f7b39fc0b9d13a97a88411a3541536c9e430e7d5a031a2917d4a3`（未变） |
| Prompt | KRP-0.3 / QKMP-0.3（新；v0.2 Prompt 原样保留） |
| 模型 | `qwythos-9b:latest`，digest `771170c6cdcdbff59e8ff74f9bd50c79eef09af249034375e7cc9f2d7a12451e` |

原始 Step 1/Step 2 模型输出、耗时、错误与修复记录均在 `v0.3/raw/`。

## 11. 自动化测试与回归

| 测试 | 结果 |
|---|---|
| KI 全部 tests（含 anchor 提取、错误引文拒绝、跨段拒绝、证据不足降级、KR 方向、QKM 角色、Revision/hash、旧版本不污染） | **39 passed** |
| KFC tests | 29 passed |
| QCore 映射/Student API | 18 passed |
| DeepTutor P1/P0 focused | 23 passed |

关键负向测试：改写引文不能通过；跨段拼接不能通过；未知 anchor 不能通过；无 anchor 不能 accepted；低置信/错误方向会被降级；旧 v0.2 结果/manifest hash 保持不变。

未执行：与本轮无关的 DeepTutor 全量 `tests/api`、前端 typecheck。本任务未改 DeepTutor 代码。

## 12. 数据安全核验

| 数据 | 前 | 后 |
|---|---:|---:|
| QCore questions / revisions / instances | 175 / 193 / 175 | 175 / 193 / 175 |
| answer_rows / asset_refs / candidates | 375 / 424 / 193 | 375 / 424 / 193 |
| evidence_records / material_refs / state_history | 796 / 133 / 585 | 796 / 133 / 585 |
| published / unpublished | 169 / 6 | 169 / 6 |
| DeepTutor Attempt / Evidence / ErrorRecord | 9 / 9 / 2 | 9 / 9 / 2 |
| V0.1-usable Manifest SHA | `56076aee…4598ea` | 不变 |
| Preprocessing tracked dirty | 8 | 8（未 stage） |

未修改 QCore 正式题目/答案/解析/Revision/发布状态，未修改 DeepTutor 代码或学生数据，未修改 Preprocessing 原始基线，未写 QCore。

## 13. 历史版本完整性

- `Knowledge Relations/v0.2/`、`Question Mapping/v0.2/`、两份 v0.2 Rulebook/Prompt/raw/results/manifest/validation 全部未覆盖。
- v0.2 关键 hash 与上一轮一致：KR results `fb6ec8e9…`、manifest `84117bfe…`；QKM results `100d8dba…`、manifest `974ac40c…`。
- KFC-0.1 manifest `9cbc31c3…` 未变。
- `asset_index.json` 保留 v0.2 为当前 assets，v0.3 放在 `increments`，不混为同一版本。

## 14. Git 边界、提交建议与最终结论

本轮新增/修改（精确暂存，不使用 `git add .`）：

- `Knowledge Intelligence/Knowledge Relations/v0.3/**`
- `Knowledge Intelligence/Question Mapping/v0.3/**`
- `Knowledge Intelligence/assessments/**`
- `Knowledge Intelligence/knowledge_intelligence/anchors.py`、`anchored.py`
- `Knowledge Intelligence/tests/test_anchored_evidence.py`、`test_v03_increment.py`
- `Knowledge Intelligence/manifests/asset_index.json`、`update_index.py`
- 两个 build/retry 脚本
- 本报告

未修改：v0.2、KFC、QCore、DeepTutor、Preprocessing 基线。

提交建议：分两个本地提交（v0.3 增量 + 报告），不 push；等 MIMO 复核与 Owner 授权后再决定是否 push。Root 原有 3 个未推提交继续保留，不擅自推送。

## 最终状态

```text
KR_0_3                 PASS
QKM_0_3                PASS
EVIDENCE_VERIFICATION  PASS
REGRESSION             PASS
DATA_SAFETY            PASS
GIT_BOUNDARY           PASS

DSH_EXECUTION          COMPLETE
MIMO_REVIEW            PENDING
OWNER_ACCEPTANCE       PENDING
```

`accepted` 数量不是成功指标；本轮 32/43 accepted 是锚定证据与规则判定的结果，10 条 needs_review 与 1 条 no_match 均保留了可追溯原因。规则未放宽，旧版本未被污染。
