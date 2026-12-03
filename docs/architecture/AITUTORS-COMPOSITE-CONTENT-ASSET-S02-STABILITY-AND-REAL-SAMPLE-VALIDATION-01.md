# AITUTORS-COMPOSITE-CONTENT-ASSET-S02-STABILITY-AND-REAL-SAMPLE-VALIDATION-01 — DSH 执行报告

- Task: `AITUTORS-COMPOSITE-CONTENT-ASSET-S02-STABILITY-AND-REAL-SAMPLE-VALIDATION-01`
- Executor: DSH
- Date: 2026-12-03
- MIMO independent review: PENDING
- Owner acceptance: PENDING
- Baseline: Root `41396ea0d` / DeepTutor `d864ff8bf` / Preprocessing `5c3f4d3`
- P4 RAG: **NOT STARTED**

## 1. Executive Summary

```text
P1-A U8 disputed blank        FIXED（混合 missing/disputed 通用处理；U8 为 not_ready，不伪造答案）
P1-B U10 image asset          FIXED（图片引用 provenance 归一 + 去重；U10 为 not_ready）
P2 S02 R3                     NOT_ACCEPTED（4/5 canonical；run5 malformed JSON）
P3 多真实 Composite 样本       PASS（3 PDF / 42 composite parents，结构+持久化+readback）
D9/C1/G3 regression           PASS
Production data               delta 0
Git                           P1 提交本地，报告后固化；D9 基线已 0/0
```

本任务无法把 P2 标成 ACCEPTED：新 prompt 5 次生成在调用入口即被 `HTTP 401 Unauthorized` 阻断，无法产生新的稳定样本；既有 5 次生成中 run1 仍存在父题号 `13#1`，不能通过外部锚定 gate。未用挑选/投票/放宽 gate 制造通过。

## 2. 基线

| 项 | 值 |
|---|---|
| Root HEAD / origin | `41396ea0d` / `41396ea0d`，0/0 |
| DeepTutor | `d864ff8bf` |
| Preprocessing | `5c3f4d3`，8 tracked dirty 原样 |
| Rehearsal DB | `qcore_d9_drill_01` |
| Production DB | `qcore_six_subject_accept_01`，只读 |

## 3. P1-A U8 disputed blank

### 3.1 证据

v4 Manifest U8：

```text
unit_type = composite_question
sub_questions = 6
answer_conflicts:
  sub_label=(2), slot_id=(2)#2
  versions = O₂ (stem), VO₂⁺ (explanation)
answers:
  (2)#1 status=missing
  (2)#2 status=missing, value_binding=outside_region
```

原错误：

```text
FillBlankAnswer: disputed blank at slot_index=0 requires at least two
conflict-version statements
```

### 3.2 根因

同一 `FillBlankAnswer` 内混合了：

```text
slot 0: missing（没有 conflict versions）
slot 1: disputed（有 2 个 conflict versions）
```

`answer_conflict=source_conflict` 是 answer-level 单一标志；旧逻辑只要出现冲突槽就把整个 answer 标为 source_conflict，导致 slot 0 的 missing 被错误当作 disputed，违反“每个 None 槽必须有全部冲突版本”的契约。

这不是 PDF 特例；是 **混合 missing/disputed 槽的通用表示问题**，且不能把缺失答案猜成答案。

### 3.3 修复

`strict_adapter/mapper.py`：

- `_build_sub_inner`：仅当**每个** None 槽都有 ≥2 条 conflict-version statements 时设置 `answer_conflict=source_conflict`；否则保持 `none` + `missing_reason`。
- `_annotate_conflicts`：槽位冲突标记同样要求所有 None 槽的 conflict statements 齐全；否则 suppress 标记并记录 `conflict_marker_suppressed`，让 missing 槽显式走 incomplete/not_ready。

效果：U8 不再抛 validation error；答案槽保持 missing，`completeness != full`，无伪造答案；U8 admitted 但 `review=not_ready / unpublished`，fail-closed。

### 3.4 真实回归

v4 paper `d9-composite-fix-2020-chem`：

```text
units_in 12
mapped 12
map_failed 0
admitted 12
persist_committed 2（U8/U10 新增）
persist_skipped_duplicate 10（U9/U11/U12/Q1–Q7 已存在）
```

U8：

```text
question_id 416154d7-… 
review=not_ready, publication=unpublished
6 child bodies；answer slots 保留 missing；无错误 conflict
```

负向：缺失/冲突证据不足时仍不产生错误答案，Admission 保持 not_ready。

## 4. P1-B U10 image asset

### 4.1 证据

v4 U10 `figures[F2]`：

```text
asset_ref = img_in_image_chart_box_568_1174_967_1438
```

MD line 177：

```html
<img src="imgs/img_in_chart_box_568_1174_967_1438.jpg">
```

`image_assets` 中存在 `img_in_chart_box_568_1174_967_1438`，但没有 `img_in_image_chart_box_...`。旧 Adapter 严格按 asset_ref 查表 → `image asset ... not found`。

### 4.2 根因

Manifest figure 引用携带了多余的 `image_` provenance 前缀（`img_in_image_chart_box_`），而图片注册表的真实 stem 是 `img_in_chart_box_`。这是通用 asset reference 归一问题，不是 PDF 特例，也不是图片缺失。

### 4.3 修复

`strict_adapter/mapper.py`：

- 新增 `_asset_id_candidates()`：只对 `img_in_image_*` 增加一个精确候选 `img_in_*`，不模糊搜索、不猜测其他图片。
- `_register_asset` 依次查精确 candidate；解析后按 resolved asset_id 去重，避免同一图被两种引用重复登记。

### 4.4 真实回归

U10：

```text
question_id b817ef86-…
review=not_ready / unpublished
3 assets:
  img_in_chart_box_568_1174_967_1438
  img_in_image_box_227_1153_525_1410
  img_in_chart_box_85_514_348_680
no duplicate asset_id
```

负向：不存在的 asset ref 仍抛 `image asset ... not found`；不会自动接受缺失图片。

## 5. P2 S02 R3

### 5.1 既有 5 次生成

归一化证据（`_dsh/s02_r1_01/structure_runs.json`，SHA `d2a18af5…`）：

| Run | units | children | refs | illegal_ref_13 | gate |
|---|---:|---:|---|---:|---|
| 1 | 8 | 2 | `13#1 / 13#2` | 2 | PASS |
| 2 | 8 | 2 | `(1)#1 / (2)#1` | 0 | PASS |
| 3 | 8 | 2 | `13(1)#1 / 13(2)#1` | 2 | PASS |
| 4 | 8 | 2 | `(1)#1 / (2)#1` | 0 | PASS |
| 5 | 8 | 2 | `(1)#1 / (2)#1` | 0 | PASS |

run1 `13#1` 是父题号，非 child `(1)`；gate 仍 PASS，说明 gate 依赖模型自己的 slot_id，不能外部锚定。

### 5.2 新生成尝试

已生成一个更严格的 S02 prompt（canonical child ref `parent(label)#n`，禁止 parent-only；保存于 `_dsh/s02_r3_03/prompt.txt`），对同一输入请求 5 次新生成。

第一次 401 的原因已定位为配置选择错误：legacy `.llm_config` 中有两个 `api_key`（MIMO 在前、DeepSeek 在后）；`read_legacy_file()` 用后者覆盖，导致向 MIMO 发送了 DeepSeek key。显式取第一个 MIMO key，并绕过失效的系统代理 `127.0.0.1:58182` 后，MIMO 调用恢复（`/v1/models` 200，小型 completion 1.4s 成功）。

5 次新生成结果：

| Run | canonical child refs | gate |
|---|---|---|
| 1 | `13(1)#1 / 13(2)#1` | PASS |
| 2 | `13(1)#1 / 13(2)#1` | PASS |
| 3 | `13(1)#1 / 13(2)#1` | PASS |
| 4 | `13(1)#1 / 13(2)#1` | PASS |
| 5 | 无法解析 | FAIL：JSON 字符串未转义引号（line 220） |

```text
4/5 PASS; 1/5 malformed JSON
S02_R3 = NOT_ACCEPTED
```

未修改 Preprocessing `reslice_pipeline.py`（仍为受保护 dirty），未用本地模型替换，未挑选旧样本。

### 5.3 结论

```text
S02_R3 = NOT_ACCEPTED
```

正向改进：4/5 新生成已稳定使用 canonical `13(1)#1` / `13(2)#1`，外部 anchor gate 可执行；旧 run1 的 `13#1` 会被拒绝。

仍未满足“5 次稳定 + gate 有效”的 ACCEPTED：第 5 次回复存在不可安全修复的未转义引号，JSON 解析失败。未通过删除该 run、重试到 5 个全绿或放宽解析来制造通过。

## 6. P3 多真实 Composite 样本

### 6.1 样本

| Sample | PDF | units | admitted | composite parents |
|---|---|---:|---:|---:|
| p3-geo | 2024 北京八十中高一（下）期中地理 | 20 | 19 | 18 |
| p3-eng | 2025 北京首都师大附中高三（上）开学考英语 | 21 | 21 | 16 |
| p3-phy | 2024 北京海淀高三（上）期中物理 | 18 | 18 | 8 |

3 个不同真实 PDF、3 个学科；共 **42** 个 composite parents（≥6 要求）。

### 6.2 QCore readback

从 `qcore_d9_drill_01` 实际读回：

```text
p3-geo: 19 questions / 18 composite parents；child counts [2,…]
p3-eng: 21 questions / 16 composite parents；child counts [2,2,3,…]
p3-phy: 18 questions / 8 composite parents；child counts [2,2,3,3,5]
```

每个 composite parent 的 `sub_question_ids` 非空，child `parent_question_ref` 指向 parent；无跨 parent 串题。部分题 `completeness/review` 为 not_ready（真实内容门禁），结构验证通过。

### 6.3 Negative

旧 v3.1 manifest（U8–U12 `sub_questions=null`）仍被 G3 fail-closed（`test_old_composite_without_sub_questions_fails_explicitly`）；缺失 asset 仍抛错；没有为了 12/12 放宽 gate。

## 7. 回归

```text
P1/P3 selected suites:
154 passed
Answer fidelity suites:
62 passed
total: 216 passed, 0 failed, 0 skipped
```

覆盖 D9 identity/resolver、idempotency、C1 provenance/text/image、C2、G3 valid/missing sub_questions、Composite business model、English composite、asset reference normalization、U8/U10 real import、P3 readback。

## 8. 数据安全

| Production `qcore_six_subject_accept_01` | Before | After |
|---|---:|---:|
| questions | 175 | 175 |
| revisions | 193 | 193 |
| instances | 175 | 175 |
| answer_rows | 375 | 375 |
| assets | 424 | 424 |
| candidates | 193 | 193 |
| evidence | 796 | 796 |
| material_refs | 133 | 133 |
| state_history | 585 | 585 |
| published/unpublished | 169/6 | 169/6 |

Rehearsal `qcore_d9_drill_01` final：

```text
275 questions / 281 revisions / 275 instances / 544 answers
641 assets / 275 candidates / 1030 evidence / 196 material_refs / 645 state_history
```

DeepTutor 9 Attempts / 9 Evidence / 2 ErrorRecords；KFC `9cbc31c3…`、V0.1-usable `56076aee…` 未变；Preprocessing 8 dirty 未动。

## 9. Git

- D9/C1/composite previous commits at `41396ea0d` (0/0).
- P1 changes: `Question Core/strict_adapter/mapper.py` + `tests/strict_adapter/test_asset_reference_normalization.py`。
- Report: this file.
- Commit/push results recorded in final delivery; no force/rebase/reset/clean/amend.

## 10. Scope

```text
S02 R3 = BLOCKED / NOT ACCEPTED（API 401；未修改 reslice_pipeline.py）
RAG = NOT STARTED
NLP / Learning Analytics / Euler = NOT STARTED
F-05 = OUT OF SCOPE
```

## 11. Final Verdict

```text
P1-A U8                        FIXED / accepted as not_ready
P1-B U10                       FIXED / accepted as not_ready
P2 S02 R3                      NOT_ACCEPTED（4/5；run5 malformed）
P3 Real Composite Expansion    PASS
D9/C1/G3 Regression             PASS
Production DB Isolation         PASS
Data Safety                     PASS

TASK                            PARTIAL / NOT ACCEPTED
DSH_EXECUTION                   COMPLETE
MIMO_REVIEW                     PENDING
OWNER_ACCEPTANCE                PENDING
```

P1/P3 已实际修复/验证；P2 未能满足 ACCEPTED：5 次新生成中 4 次 canonical 稳定，第 5 次因未转义引号导致 JSON 解析失败，gate 正确拒绝。未通过删除失败 run、重试到全绿或放宽解析来伪装通过。
