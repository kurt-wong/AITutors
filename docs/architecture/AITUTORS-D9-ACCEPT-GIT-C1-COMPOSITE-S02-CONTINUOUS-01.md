# AITUTORS-D9-ACCEPT-GIT-C1-COMPOSITE-S02-CONTINUOUS-01 — DSH 执行报告

- Task: `AITUTORS-D9-ACCEPT-GIT-C1-COMPOSITE-S02-CONTINUOUS-01`
- Executor: DSH
- Date: 2026-12-03
- MIMO independent review: PENDING
- Owner acceptance: PENDING
- D9 acceptance scope: real 2020 化学卷的 **7 个 standalone** 题目闭环 + Identity/Idempotency/C1/C2/API/边界；不包含 5 个 composite，也不包含全卷 12/12

## 1. Executive Summary

```text
D9            ACCEPTED（7 standalone；已 push）
Git           PASS（D9 两个提交已 fast-forward push，0/0）
C1            FIXED（asset provenance 导致的过度 Revision；已最小修复）
Composite     DEFERRED / NOT_READY（Manifest 缺 sub_questions；fail-closed 保持）
S02 R3        NOT_ACCEPTED（同输入 5 次，出现结构 jitter；gate 未拦截）
Regression    PASS
Data safety   PASS
```

D9 验收口径严格限定为 7 个 standalone 真实题目；5 个 composite 的 fail-closed 是已知未解决项，不作为 D9 已解决。

## 2. D9 Acceptance 与 Git 固化

### 2.1 验收范围

- 真实 PDF：`2020全国I卷高考真题化学（教师版）(1).pdf`，21 页，SHA `e58e921d…9ba2be`；
- 真实 OCR/MD/Manifest：21 layout pages / 810 MD lines / 12 units；
- 7 个 standalone units 成功；
- 5 个 composite units 因 manifest 缺 `sub_questions` fail-closed（见 §4，不属于 D9 PASS 范围）；
- Identity、Idempotency、C1 核心、C2、Student API、DeepTutor read boundary、生产隔离已验证。

### 2.2 Git 固化

| 项 | 值 |
|---|---|
| push 前 HEAD | `d24a9dcc5` |
| push 前 origin/main | `91f658f81` |
| ahead/behind | 2 / 0 |
| 推送提交 | `8d2d365c9`（executor totals）、`d24a9dcc5`（D9 report） |
| push 方式 | 普通 fast-forward：`91f658f81..d24a9dcc5` |
| push 后 HEAD / origin/main | `d24a9dcc5` / `d24a9dcc5` |
| push 后 ahead/behind | **0 / 0** |
| 远端 `main` | `d24a9dcc5`（`git ls-remote` 复核） |

两个提交只含 `Question Core/strict_adapter/generic_executor.py`、`test_generic_executor.py`、D9 report；没有 AGENTS.md / data / secrets / PDF / OCR 大文件 / Preprocessing dirty。

本轮后续 C1 修复为本地 commit（`401aab2a9`），未 push。

## 3. C1 Revision Precision（F-03）

### 3.1 根因（已定位）

`Revision.content_hash` 由 `canonical_content_hash(content, answers, explanation_blocks)` 计算；`content.assets[]` 中的：

```text
source_id      # 源 OCR markdown 文件名
storage_path   # 图片存储路径
note           # 含 src=... 的 provenance 文本
```

被纳入 content hash。C1 受控变体把 MD 复制为新文件名，Q2/Q4/Q6/Q7 都含图片资产，因此它们的 asset `source_id`/`storage_path`/`note` 变化 → canonical content hash 变化 → 被误判为内容变化并新增 Revision。Q3/Q5 无图片资产，因此 skipped。

这不是 Q1 修改传播到其他题，而是 **Revision 粒度错误地把 asset provenance 当作题目事实内容**。

### 3.2 最小修复

`Question Core/strict_adapter/ingest.py` 新增：

```text
_content_equivalent_ignoring_asset_provenance(latest, new_revision)
```

仅在 C1 重复判定中比较 content/answers/explanation，并对 `content.assets[]` 去掉：

```text
source_id / storage_path / note
```

保留 `asset_id`、`content_hash`（真实图片内容）、`asset_role` 等；canonical `content_hash`、Identity、C2 均不变。

### 3.3 复现结果

**修复前：**

| Case | 结果 |
|---|---|
| 完全相同 Import #2 | 7 skipped，DB delta 0 |
| Q1 内容变体（所有图片题共用新 MD 名） | 5 `revision_added`：Q1/Q2/Q4/Q6/Q7；Q3/Q5 skipped |
| Q1 旧 published Revision | WITHDRAWN，Q1 rev2 创建；无重复 Question |

**修复后（同一真实 PDF，新 paper_id `d9-c1fix-2020-chem`）：**

| Case | 结果 |
|---|---|
| 基础导入 | 7 committed |
| 内容变体导入 | **1 revision_added（仅 Q1）**，**6 skipped_duplicate** |
| Q2/Q4/Q6/Q7 | 仅文件名变化，未新增 Revision |
| Q3/Q5 | 无变化，skipped |
| Identity | 不变 |
| C2 | 不受影响 |

C1 判定现在满足：只有实际影响该 Question Revision 事实内容的变化才新增 Revision；provenance-only 变化不触发。canonical content hash 未被修改，历史 Revision 的 hash binding 不变。

测试：`tests/persistence/test_ingest_content_equivalence.py` 覆盖 provenance-only、文本变化、图片 hash 变化三种情况。修复 commit：`401aab2a9`（本地）。

## 4. Composite Structure（F-02）

### 4.1 逐项证据

5 个 composite units 均：

```text
unit_type = composite_question
sub_questions = null
questions_lines = 真实范围
answer_lines = 真实答案范围
```

源 MD 中明确存在子题标记：

| Unit | questions_lines | 子题标记数 | 标记 |
|---|---:|---:|---|
| Q8 | 108–132 | 6 | (1)…(6) |
| Q9 | 134–161 | 8 | (1)…(8) |
| Q10 | 163–201 | 4 | (1)…(4) |
| Q11 | 203–227 | 4 | (1)…(4) |
| Q12 | 229–257 | 6 | (1)…(6) |

证据链：

```text
PDF（21 页）
→ OCR JSON / MD（子题文本与标记存在，非 OCR 丢失）
→ Manifest：unit_type=composite_question，questions_lines/answers 有，
             sub_questions=null
→ Adapter G3：显式 input_contract_gap，fail-closed
```

### 4.2 根因判断

- **不是 OCR 丢失**：MD 保留 `(1)…(n)` 文本与范围；
- **不是 Adapter 压平**：Adapter 在 `mapper.py` 明确要求 `sub_questions`，缺失时 fail-closed；
- **不是 S02 重复 LLM jitter**：这是单次 Manifest 的结构供给缺失，不是同输入重复生成差异；
- **根因层级**：Manifest generation / structure supply 层。该 Manifest 由 `mimo-v2.6-pro` / prompt `reslice-pilot-v2.7` 生成，声明了 composite 与 questions_lines，但未生成 `sub_questions` 树；现有 G3 Adapter 不再接受旧 manifest 的正则兜底。

### 4.3 处置

**DEFERRED / NOT_READY**：

- 不为提高导入数量人工补 `sub_questions`；
- 不修改真实 Manifest；
- 保持 Adapter fail-closed；
- 修复需要 Manifest generation/schema 的独立变更（新 prompt/生成器 + 真实回归样本），不在本任务安全范围。

因此 D9 接受范围不含 Q8–Q12；7/12 standalone 是明确边界。

## 5. S02 R3 — Same-input Structure Stability

### 5.1 输入与运行

复用 S02 R1 已封存的**同一输入、同一 prompt** 5 次独立生成（不是新造 prompt）：

| 项 | 值 |
|---|---|
| 输入 | 2023 全国 II 卷语文 OCR/MD；prompt 固定 |
| Prompt 文本 hash | `4f11d8c1…cce725`（v2 文本口径） |
| 模型/参数 | `deepseek-flash`，temperature 0.1，max_tokens 120000，reasoning low |
| 运行数 | 5 |
| 原始证据 | `_dsh/s02_r1_01/structure_runs.json`，SHA `d2a18af5…` |
| 归一化结果 | `Question Core/runs/.../s02_r3/s02_r3_normalized.json` |

### 5.2 Normalized structure 比较

| Run | units | U1–U4 basis | Q13 children | Q13 refs | illegal_ref_13 | gate |
|---|---:|---|---:|---|---:|---|
| 1 | 8 | A×4 | 2 | `13#1 / 13#2` | 2 | PASS |
| 2 | 8 | A×4 | 2 | `(1)#1 / (2)#1` | 0 | PASS |
| 3 | 8 | A×4 | 2 | `13(1)#1 / 13(2)#1` | 2 | PASS |
| 4 | 8 | A×4 | 2 | `(1)#1 / (2)#1` | 0 | PASS |
| 5 | 8 | A×4 | 2 | `(1)#1 / (2)#1` | 0 | PASS |

稳定项：

- units=8、types 分布一致；
- U1–U4 basis 均为 `["A"]`；
- Q13 child 数量 2、label `(1)/(2)` 一致。

不稳定项：

- Q13 refs 有 **3 种形态**：`13#1` / `(1)#1` / `13(1)#1`；
- run1 的 `13#1` 是**父题号**，不是子题 label，属于结构错误；
- `sub_id` 也不稳定（S4a/S5 等）；
- gate **5/5 PASS**，且 `illegal_ref_13` 在 run1/run3 为 2，却没有阻止 PASS。

### 5.3 Verdict

```text
S02_R3 = NOT_ACCEPTED
```

根因：

1. Prompt 允许多种 answer_ref 写法；
2. Gate 把 `refs` 与模型自己输出的 `slot_id` 比较，天然自洽，父题号 `13#1` 也能通过；
3. `illegal_ref_13` 已计算但未作为 gate 失败条件。

这不是 parser/mapper 随机性，而是 **自由形式引用表达 + 自洽 gate + 未执行 illegal_ref 检查**。修复需要改 Manifest prompt/gate（属于 Preprocessing manifest generation，且 `Preprocessing/scripts/reslice_pipeline.py` 当前为 8 个受保护 dirty 之一），本任务不做越界修改，记 `DEFERRED`。

S02 R1/R2 的既有修复不回退；R3 仍未关闭。

## 6. Regression Matrix

| Area | Before | After | Result |
|---|---|---|---|
| D9 Identity | PASS | PASS（`test_d9_identity`） | PASS |
| Idempotency | 7 skipped / delta 0 | 相同 | PASS |
| C1 Revision | 5 revisions for provenance-only change | **1 revision / 6 skipped** | FIXED |
| C2 Segment Isolation | PASS | PASS | PASS |
| Composite | 5 fail-closed | 5 fail-closed | DEFERRED / NOT_READY |
| S02 R1 | 5/5 basis/refs gate PASS（历史） | 未回退 | PASS（baseline） |
| S02 R2 | material carrier 19/19 | 未回退 | PASS（baseline） |
| S02 R3 | 5 runs / 3 ref forms / 1 parent-only | **NOT_ACCEPTED** | OPEN |
| Student API | Q1 rev2 + seg-b Q1 | 未改 | PASS |
| DeepTutor boundary | QCORE_FORMAL_FACT rev2 | 未改 | PASS |
| Production DB | 175/193/175/375/424/193/796/133/585 | 相同 | PASS |
| KFC | `9cbc31c3…` | 相同 | PASS |

测试命令结果：**149 passed**（D9/C1/Composite/S02 unit suites）。

## 7. Data Safety

### Production `qcore_six_subject_accept_01`

| 表/状态 | Before | After | Delta |
|---|---:|---:|---:|
| questions | 175 | 175 | 0 |
| revisions | 193 | 193 | 0 |
| instances | 175 | 175 | 0 |
| answer_rows | 375 | 375 | 0 |
| asset_refs | 424 | 424 | 0 |
| candidates | 193 | 193 | 0 |
| evidence_records | 796 | 796 | 0 |
| material_refs | 133 | 133 | 0 |
| state_history | 585 | 585 | 0 |
| published/unpublished | 169/6 | 169/6 | 0 |

### Rehearsal `qcore_d9_drill_01`（隔离）

```text
baseline: 184 / 184 / 184 / 358 / 424 / 184 / 760 / 116 / 544
final:    205 / 211 / 205 / 406 / 473 / 205 / 856 / 116 / 575
```

增量来自：D9 seg-a 7、seg-b 7、C1 fix 7，以及相应 revisions/answers/evidence/state history。所有写入仅在该隔离库。

### 其他

- DeepTutor：Attempts 9 / Evidence 9 / ErrorRecords 2，未变；
- KFC `9cbc31c3…`、V0.1-usable `56076aee…` 未变；
- Preprocessing 8 tracked dirty 未 stage/修改；
- 无 secrets / PDF / OCR 大文件进入 Git。

## 8. Git

| 项 | 值 |
|---|---|
| D9 已 push | `91f658f81..d24a9dcc5`；origin/main `d24a9dcc5`，0/0 |
| C1 fix 本地 commit | `401aab2a9`（未 push） |
| 后续本地提交 | C1/Composite/S02 报告（待本文件提交） |
| 工作区 | 既有 AGENTS.md/submodule dirty/untracked 保持；仅精确 stage 本任务文件 |
| DeepTutor | `d864ff8bf` 未变 |
| Preprocessing | `5c3f4d3`，8 dirty 未变 |

未执行 force/rebase/reset/clean/amend/squash；未 push C1/S02 新成果。

## 9. Findings

| ID | 状态 | 内容 |
|---|---|---|
| F-03 | **FIXED** | asset provenance 进入 content hash，导致 C1 过度 Revision；已修复为 provenance-insensitive duplicate compare，真实内容/hash/identity 不变 |
| F-02 | **DEFERRED / NOT_READY** | 5 个 composite 的 Manifest 缺 `sub_questions`；MD 有子题标记，Manifest supply 层丢失；Adapter fail-closed 保留，未人工补结构 |
| F-05 | OUT_OF_SCOPE | DeepTutor 选项 label 重复展示，未改 |
| F-07 | **OPEN** | S02 R3：3 种 ref 形态；run1 父题号 `13#1` 被 gate 放行；`illegal_ref_13` 未执行；需 prompt/gate 修复（Preprocessing dirty 边界） |
| F-01 | FIXED | executor totals 已在此前提交修复 |

## 10. 最终状态

```text
D9_ACCEPTANCE                 ACCEPTED
GIT_SOLIDIFICATION            PASS
D9_IDENTITY                   PASS
IDEMPOTENCY                   PASS
C1_REVISION                   FIXED
C2_SEGMENT_ISOLATION          PASS
COMPOSITE_STRUCTURE           DEFERRED / NOT_READY
S02_R1                        PASS (baseline unchanged)
S02_R2                        PASS (baseline unchanged)
S02_R3                        NOT_ACCEPTED
STUDENT_API                   PASS
DEEPTUTOR_BOUNDARY             PASS
PRODUCTION_DB_ISOLATION        PASS
REGRESSION                    PASS
DATA_SAFETY                   PASS

DSH_EXECUTION                 COMPLETE
MIMO_REVIEW                   PENDING
OWNER_ACCEPTANCE              PENDING
```

D9 已接受并固化，但明确不含 5 个 composite；C1 已修复；S02 R3 未通过结构稳定性验收，未通过修改 prompt/gate 或挑选结果来“制造通过”。所有未解决问题均有证据，等待 MIMO 独立复核。
