# AITUTORS-COMPOSITE-MANIFEST-SUBQUESTIONS-RECOVERY-AND-GIT-SOLIDIFICATION-01 — DSH 执行报告

- Task: `AITUTORS-COMPOSITE-MANIFEST-SUBQUESTIONS-RECOVERY-AND-GIT-SOLIDIFICATION-01`
- Executor: DSH
- Date: 2026-12-03
- MIMO independent review: PENDING
- Owner acceptance: PENDING
- Scope: Git solidification of prior C1/report + Composite Manifest `sub_questions` recovery; **S02 R3 untouched**

## 1. Executive Summary

```text
D9 Git push                  PASS（此前 D9 两个提交已 push）
C1/report/test Git push      BLOCKED（GitHub HTTPS 连接被重置；本地提交保留）
Composite root cause         FIXED/IDENTIFIED（旧 v3.1 Manifest 被选中，当前 v4-g3 已输出结构）
Composite structure          FIXED（Q8–Q12 = 6/6/4/4/6 sub_questions）
Composite end-to-end         PARTIAL（U9/U11/U12 admitted；U8/U10 因非结构原因阻断）
Fail-closed                  PASS
D9/C1 regression             PASS（152 passed）
Data safety                   PASS（生产 DB delta 0）
S02 R3                        NOT TOUCHED
```

## 2. Git 固化

### 2.1 D9 前置提交

D9 两个提交此前已经推送：

```text
91f658f81..d24a9dcc5  main -> main
origin/main = d24a9dcc5
```

### 2.2 本轮应固化的 C1/report 提交

```text
401aab2a9  fix(qcore): ignore asset provenance in C1 duplicate decision
6bb39e5cd  docs(d9): accept, C1 precision, composite and S02 stability report
393afc9cc  test(qcore): guard composite sub_questions regeneration  ← 本任务新增
```

实际状态：

```text
HEAD        = 393afc9cc（后续报告提交后更新）
origin/main = d24a9dcc5
ahead       = 3（C1 fix + 上一轮报告 + composite regression test）
```

**push 被网络阻断**：GitHub HTTPS 在 Git 客户端上持续 `Recv failure: Connection was aborted`。已确认：

- `curl.exe` 直连 `https://github.com` 返回 200；
- Git 使用本地 `.git/config` 的 `http.proxy=http://127.0.0.1:58182`（Lantern）时连接被重置；
- `git -c http.proxy= ...` 直连也失败（Git 选到的 GitHub IP 连接被重置）；
- 未使用 force/rebase/reset/clean/amend；本地提交与工作树完整保留。

因此 D9 固化 PASS；C1/report/test 的远端固化 **BLOCKED**，不是代码/提交内容问题。

## 3. Composite 根因

### 3.1 旧 Manifest

D9 使用的 Manifest：

```text
Preprocessing/runs/qcore_preimport_03/.../chemistry/
  2020全国I卷高考真题化学（教师版）(1).manifest.json
SHA-256 b0d1d8d99b21c7f2a830dbfd544b2807e4af2070e71155471946e9c0d3126048
model mimo-v2.6-pro
```

其 5 个 composite 全部 `sub_questions=null`。

对应 raw LLM trace：

```text
Preprocessing/runs/qcore_answer_fidelity_02/chemistry/manifest_output/_llm_raw/
  2020...attempt1.reply.txt
prompt_version = v3.1-answer-fidelity-20261110
reply sub_questions count = 0
```

### 3.2 当前 v4-g3 Manifest

同一真实 PDF 存在由当前结构 prompt 生成的 Manifest：

```text
runs/qcore_semantic_expansion_01/production/preprocessing/化学/
  2020全国I卷高考真题化学（教师版）(1).manifest.json
SHA-256 dab1273fa6a23a4493e15d654b2b7c734cf833eb095115d9c7414514df477a19
prompt_version v4-g3-structure-20261116
model deepseek-flash
source MD SHA af1192dcab8cd7edbdbde796025952553d53831c4275b8de24321ceea7ddcf54
```

对应 raw trace：

```text
runs/qcore_semantic_expansion_01/production/preprocessing/_llm_raw/
  2020...20261125-113941.attempt1.reply.txt
sub_questions count = 12
```

### 3.3 结论

- 不是 OCR/MD 丢失；
- 不是 Adapter 压平；
- 不是当前 v4-g3 生成器缺少字段；
- **根因是 D9 使用了旧 `v3.1-answer-fidelity` 生成的 stale Manifest**；该版本 reply 根本没有 `sub_questions`；
- 当前 `v4-g3-structure` 对同一 PDF 已生成完整子题结构。

因此修复方式是 **使用当前 v4-g3 Manifest 重新回归**，无需修改 Adapter schema，也不需要 PDF-specific hack。

## 4. 修复与真实回归

### 4.1 v4 Manifest 结构

| Unit | sub_questions | labels | parent line range |
|---|---:|---|---|
| U8 | 6 | (1)–(6) | 108–132 |
| U9 | 6 | (1)–(6) | 134–161 |
| U10 | 4 | (1)–(4) | 163–201 |
| U11 | 4 | (1)–(4) | 203–227 |
| U12 | 6 | (1)–(6) | 229–257 |

Q9 的“8 个 marker”是源 MD 中 `(3)/(4)` 被后文引用（line 159 的 `根据（3）、（4）`），不是 8 个独立子题；实际子题为 6 个，v4 结构正确。

所有 child：

- `sub_id`/`label` 存在；
- `line_start/line_end` 在 parent range 内；
- `answer_refs` 非空；
- `materials_used`/`figure_refs` 有声明；
- 无 parent/child 越界。

### 4.2 Adapter / Candidate 真实回归

v4 Manifest 导入隔离库 `qcore_d9_drill_01`，新 paper `d9-composite-fix-2020-chem`、segment `seg-composite`：

```text
units_in 12
mapped 10
map_failed 2
admitted 10
persist_committed 10
```

| Unit | 结果 |
|---|---|
| U1–U7 standalone | admitted，行为不变 |
| U8 composite | map_failed：`FillBlankAnswer` disputed blank 需要 conflict statements（非结构） |
| U9 composite | **admitted**，7 bodies：parent u9 + 6 children |
| U10 composite | map_failed：`img_in_image_chart_box_568_1174_967_1438` 不在 `image_assets`（非结构） |
| U11 composite | **admitted**，parent + 4 children |
| U12 composite | **admitted**，parent + 6 children |

QCore 读回：U9/U11/U12 的 composite parent 有 6/4/6 个 `sub_question_ids`，child `parent_question_ref` 正确；U8/U10 在结构之后被其他内容约束阻断。

### 4.3 Fail-closed 回归

旧 Manifest（无 `sub_questions`）仍被 Adapter 以 `input_contract_gap` fail-closed；没有把旧结构兜底塞回 Adapter。

现有负向测试：

```text
tests/strict_adapter/test_g3_mapper_structure.py::
  test_old_composite_without_sub_questions_fails_explicitly
```

通过，说明修复没有放宽 G3。

### 4.4 新增回归测试

`tests/strict_adapter/test_composite_subquestions_manifest.py`：

- 旧 manifest：5 composite 的 `sub_questions` 为空（stale 证据）；
- v4 manifest：5 composite 子题数 6/6/4/4/6，labels/line ranges/answer refs 可验证；
- U1–U7 standalone 不被影响。

## 5. 数据安全

### Production `qcore_six_subject_accept_01`

| 指标 | Before | After | Delta |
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

### Rehearsal `qcore_d9_drill_01`

```text
final: 215 questions / 221 revisions / 215 instances / 426 answers
       521 assets / 215 candidates / 902 evidence / 122 material_refs
       585 state_history
```

增量来自 D9 seg-a/seg-b、C1 fix、v4 composite 导入；仅隔离库。

### 其他

- DeepTutor 9 Attempts / 9 Evidence / 2 ErrorRecords，未变；
- KFC `9cbc31c3…`、V0.1-usable `56076aee…`，未变；
- Preprocessing 8 tracked dirty 未 stage/修改；
- S02 prompt/gate/`reslice_pipeline.py` 未修改；
- 无 PDF/OCR 大文件/secrets 进入 Git。

## 6. 测试

```text
D9 / C1 / Composite / S02 unit suites:
152 passed, 1 warning
```

覆盖：

- D9 identity/resolver；
- Idempotency；
- C1 provenance-only / text-change / image-hash-change；
- C2 segment；
- G3 missing sub_questions fail-closed；
- Composite business model/English composite；
- v4 real composite structure 6/6/4/4/6；
- standalone 7 units。

## 7. Git 边界

允许提交：

- `tests/strict_adapter/test_composite_subquestions_manifest.py`（已提交 `393afc9cc`）；
- 本报告。

未提交：

- `Preprocessing/scripts/reslice_pipeline.py`（受保护 dirty）；
- Preprocessing 其他 dirty；
- ADRs/无关运行产物；
- S02 修改（无）；
- RAG/Embedding/Vector/NLP/Learning Analytics（未启动）。

## 8. Findings

| ID | 状态 | 内容 |
|---|---|---|
| F-02 | **FIXED (structure supply)** | 旧 v3.1 Manifest 无 `sub_questions`；当前 v4-g3 对同 PDF 提供 5 个 composite 结构；v4 结构被 Adapter/Candidate 正确读取 |
| F-02b | PARTIAL | U8/U10 仍 map_failed，但原因是 disputed blank / missing image asset，不是 `sub_questions`；保持 fail-closed |
| F-09 | NON_BLOCKING | Q9 源 MD 的 8 个 `(n)` marker 中有 `(3)/(4)` 是引用，不是子题；实际 6 个 |
| F-10 | **BLOCKED** | C1/report/test 的 Git push 被 GitHub HTTPS 重置阻断；本地提交完整，D9 已 push |
| S02 R3 | NOT TOUCHED | 按任务边界保持 NOT_ACCEPTED，未修改 prompt/gate/reslice_pipeline.py |

## 9. 最终状态

```text
D9_GIT_PUSH                    PASS（此前已 push d24a9dcc5）
C1_REPORT_GIT_PUSH             BLOCKED (network; local commits intact)
COMPOSITE_ROOT_CAUSE           FIXED/IDENTIFIED
COMPOSITE_STRUCTURE            FIXED（5/5 sub_questions）
COMPOSITE_END_TO_END           PARTIAL（U9/U11/U12 admitted; U8/U10 non-structural blocks）
FAIL_CLOSED                    PASS
STANDALONE_REGRESSION          PASS
D9_REGRESSION                  PASS
C1_REGRESSION                  PASS
DATA_SAFETY                    PASS

S02_R3                         NOT TOUCHED
RAG                            NOT TOUCHED
DSH_EXECUTION                  COMPLETE
MIMO_REVIEW                    PENDING
OWNER_ACCEPTANCE               PENDING
```

Composite 结构供给已从“旧 Manifest 缺失”恢复为“当前 v4-g3 可生成、Adapter 可消费”；但 U8/U10 的答案冲突/图片资产问题仍为独立阻断，不伪装 12/12。Git push 的网络阻断需在连通性恢复后由 Owner/MIMO 决定重试。
