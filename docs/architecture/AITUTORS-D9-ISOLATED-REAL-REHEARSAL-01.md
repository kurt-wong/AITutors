# AITUTORS-D9-ISOLATED-REAL-REHEARSAL-01 — DSH 执行报告

- Task: `AITUTORS-D9-ISOLATED-REAL-REHEARSAL-01`
- Executor: DSH
- Date: 2026-12-03
- MIMO independent review: PENDING
- Owner acceptance: PENDING
- Scope: real PDF + real sealed OCR/Manifest + isolated QCore DB + Student API + DeepTutor read boundary
- No RAG / Embedding / Teaching Materials batch / production publish

## A. 环境

| 项 | 值 |
|---|---|
| Root HEAD / origin | `91f658f81005d5f6df8dbdd6f3af06ce8f46c14d` / 同值 0/0 |
| DeepTutor HEAD | `d864ff8bf`（未修改） |
| Preprocessing HEAD | `5c3f4d3`（8 tracked dirty 未动） |
| Rehearsal DB | `qcore_d9_drill_01`（PostgreSQL `127.0.0.1:55432`，独立于生产） |
| Rehearsal DB 初始基线 | 184 questions / 184 revisions / 184 instances / 184 candidates；已有旧 D9 drill 数据；**2020 化学卷不在其中** |
| Production DB | `qcore_six_subject_accept_01`（只读核对，零写入） |
| Rehearsal runtime | `Question Core/runs/qcore_d9_isolated_rehearsal_01/`；Student API `127.0.0.1:8815`（验证后已停止） |
| Storage namespace | 无 MinIO/对象存储写入；源 PDF 本地只读，OCR/MD/Manifest 为已封存真实工件 |
| DeepTutor consumption | `QCORE_STUDENT_API_BASE=http://127.0.0.1:8815`，只读调用 `qcore_context.build_qcore_context` |

生产数据库 `qcore_six_subject_accept_01` 与 rehearsal DB 不同；所有演练写入只进 `qcore_d9_drill_01`。

## B. 输入

| 项 | 值 |
|---|---|
| PDF | `2020全国I卷高考真题化学（教师版）(1).pdf` |
| 原始路径 | `Preprocessing/maintainess/PDF/...`（只读） |
| PDF SHA-256 | `e58e921daca6b049214e87d0c2284ca91cc04e62745348ec4b7037b0059ba2be` |
| PDF 页数 | 21 |
| 使用页范围 | 全部 21 页 |
| OCR JSON | `...2020全国I卷高考真题化学（教师版）(1).ocr_raw.jsonl`，21 layout pages，SHA-256 `d3d109c8eb587e86bea947ffacd19c014bbfa6cd78cb3379fb5ebd50eefccb79` |
| OCR Markdown | `...2020全国I卷高考真题化学（教师版）(1).md`，810 lines，SHA-256 `dee902ef16540079ed8eef3fef5a44443ecd58b48c801b229513aebe9524c1ef` |
| Manifest | `...2020全国I卷高考真题化学（教师版）(1).manifest.json`，12 units，SHA-256 `b0d1d8d99b21c7f2a830dbfd544b2807e4af2070e71155471946e9c0d3126048` |
| Sections | 一、选择题；二、解答题；化学——选修3；化学——选修5 |
| Questions | 12 manifest units；7 standalone 成功映射，5 composite 因 manifest 缺 `sub_questions` fail-closed |
| OCR/MD binding | Manifest `source_content_sha256` = MD hash；`source_file` basename 匹配；21 OCR pages 与 PDF 页数一致 |

OCR 说明：本机没有 OCR API token，未重新调用外部 OCR；使用同一 PDF 已封存的真实 PaddleOCR-VL 工件（OCR JSON + MD），逐项校验了页数、MD hash、Manifest 绑定。该限制已记入 Findings。

## C. 完整链路

| 阶段 | 实际结果 |
|---|---|
| Real PDF | 读取 21 页，SHA-256 记录；未修改 |
| OCR JSON | 7 JSONL records / 21 `layoutParsingResults` pages；有 page/bbox/layout 结构 |
| OCR Markdown | 810 lines；manifest source hash 匹配 |
| Manifest | 12 units；4 sections；source binding `source_content_sha256_match=true`、`source_file_basename_match=true` |
| Question Adapter | 7 standalone mapped/admitted；5 composite `map_failed`（`composite unit without sub_questions`，fail-closed，未人工补） |
| Candidate | 7 candidate rows；候选来源含 PDF/MD/Manifest refs 与行范围 |
| D9 Identity | Q1 anchor：`paper_segment_id=seg-a`、`section_id=一、选择题#1`、`question_numbers=[1]`、`source_hash=e58e921d…9ba2be`；`identity_key=qk2_9805e51d…` |
| QCore | 7 Questions / 7 initial Revisions / 7 Instances（seg-a）；seg-b +7；C1 +5 Revisions |
| Revision / Evidence / Answer | Q1 answer D；candidate source refs 含 PDF hash；evidence 记录 answer/explanation 与 line locator |
| Student API | `127.0.0.1:8815` 读取 Q1 rev2 与 seg-b Q1 rev1；200，print number 1，answer D |
| DeepTutor | `build_qcore_context` 读取 `QCORE_FORMAL_FACT`、rev2、variant 文本、answer D；无代码修改 |

## D. D9 专项

### D.1 Identity

Q1 seg-a：

```text
paper_segment_id = seg-a
section_id       = 一、选择题#1
question_numbers = [1]
source_hash      = e58e921daca6b049214e87d0c2284ca91cc04e62745348ec4b7037b0059ba2be
identity_key     = qk2_9805e51d67f2b4b9ef89563b28f01a21d5bdc052
```

同一 anchor 在重复导入中复用同一 Question；不同 segment/PDF 不误合并。

### D.2 Idempotency

| 状态 | Questions | Revisions | Instances | Candidates | Answers | Evidence | State history |
|---|---:|---:|---:|---:|---:|---:|---:|
| rehearsal baseline | 184 | 184 | 184 | 184 | 358 | 760 | 544 |
| after Import #1 (seg-a) | 191 | 191 | 191 | 191 | 372 | 788 | 551 |
| after Import #2 (identical) | 191 | 191 | 191 | 191 | 372 | 788 | 551 |
| delta #2 | **0** | **0** | **0** | **0** | **0** | **0** | **0** |

Import #2：7 units `mapped`、7 `admitted`、**7 `skipped_duplicate`**、0 committed；DB 计数完全不变。幂等成立。

### D.3 C1 — content change / revision

受控变体：复制真实 MD → 仅在第 7 行 Q1 题干末尾追加 `（D9 rehearsal content variant）`；更新 manifest `source_content_sha256`/`source_file`；保留同一 PDF、同一 `paper_segment_id=seg-a`、同一 section/question numbers。变体标记为 `rehearsal_fixture`，原始 PDF/MD/Manifest 未改。

| 项 | 结果 |
|---|---|
| 变体 MD SHA | `39c5ed3af8656e41c3c24e267ecb52c3f3eff90f87f87cd2881960698656c520` |
| 导入结果 | 5 `revision_added`、2 `skipped_duplicate`（Q3/Q5 内容未变）；无新 Question |
| Q1 | revision 1 `5e8b18fd…` → revision 2 `8413662e…` |
| 旧 published Revision | 先 rehearsal-only approve/publish（revision 1），C1 导入后 history 变为 **APPROVED/WITHDRAWN** |
| 新 Revision | 初始 PENDING_REVIEW/UNPUBLISHED；随后为 Student API 验证仅发布 revision 2 |
| Q1 content | revision 2 含 `D9 rehearsal content variant`；answer D 保持 |
| 无重复 Question | Q1 仍为 `4841d2cb…` |

**非阻断 finding**：C1 产生 5 个 revisions（不是仅 Q1）。原因是受控变体改变了源工件绑定，当前 content hash/ingestion 对多个 unit 判定为内容变化；身份未变化、未新建 Question。该“过度 Revision”已记录为 `NON_BLOCKING`，未在本文为本任务扩大修改范围。

### D.4 C2 — paper segment isolation

同一真实 PDF、同一 paper_id、同一 manifest，使用 `paper_segment_id=seg-b` 再导入：

| 指标 | 结果 |
|---|---|
| Questions delta | +7（184→191→198） |
| Q1 seg-a | `4841d2cb-c480-44b3-a674-cb4c9dc92a9c` / rev `8413662e…` |
| Q1 seg-b | `4b7f728d-4d8a-41db-93c8-2ff9618fff06` / rev `63677fba…` |
| 同号题合并 | 否 |
| Student API | 两个 Q1 均 200，printed number 1，answer D；Question/Revision 身份不同 |
| Evidence/Answer 串联 | 未跨 segment 共享 |

## E. 数据安全

### Production `qcore_six_subject_accept_01`

| 表/状态 | before | after | delta |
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
| published / unpublished | 169 / 6 | 169 / 6 | 0 |

### Rehearsal `qcore_d9_drill_01`

| 表 | baseline | after | delta |
|---|---:|---:|---:|
| questions | 184 | 198 | +14 |
| revisions | 184 | 203 | +19 |
| instances | 184 | 198 | +14 |
| answer_rows | 358 | 391 | +33 |
| asset_refs | 424 | 459 | +35 |
| candidates | 184 | 198 | +14 |
| evidence_records | 760 | 826 | +66 |
| material_refs | 116 | 116 | 0 |
| state_history | 544 | 567 | +23 |

### 其他

- DeepTutor 学习数据：Attempts 9 / Evidence 9 / ErrorRecords 2，未变。
- KFC-0.1 manifest：`9cbc31c3…` 未变。
- V0.1-usable manifest：`56076aee…` 未变。
- Preprocessing：8 tracked dirty 未 stage，未修改。

## F. 测试

| 测试 | 结果 |
|---|---|
| D9 identity / resolver / C1 read / C2 plumbing | 通过 |
| Generic executor unit tests（含 totals 修复回归） | 通过 |
| 合计 `tests/test_d9_identity.py tests/strict_adapter/test_generic_executor.py` | **69 passed** |
| 真实 import #1 | 7 committed_new / 7 admitted / 5 map_failed (fail-closed) |
| 真实 import #2 | 7 skipped_duplicate；DB delta 0 |
| C1 real import | 5 revision_added / 2 skipped；Q1 rev2；旧 rev withdrawn |
| C2 real import | +7；Q1 seg-a/seg-b distinct |
| Student API | Q1 rev2 and seg-b Q1 rev1 200；answer D |
| DeepTutor boundary | QCORE_FORMAL_FACT rev2 + variant + answer D |

## G. Git

Root 起始 `91f658f81`，0/0；本轮修改：

- `Question Core/strict_adapter/generic_executor.py`：修复 run totals（`persist_committed` 未统计 `committed_new`，并新增 `persist_revision_added`）；
- `Question Core/tests/strict_adapter/test_generic_executor.py`：新增 totals 回归测试；
- 本报告。

未修改 DeepTutor、Preprocessing、Teaching Materials、KFC、QCore 生产数据。默认只本地 commit，不 push。

## H. Findings

| ID | 类型 | 内容 |
|---|---|---|
| F-01 | FIXED | `persist_committed` 汇总漏计 `committed_new`，`revision_added` 未入 totals；已修复并加测试 |
| F-02 | NON_BLOCKING | 5 个 composite units（Q8–Q12）因 manifest 缺 `sub_questions` 被 fail-closed，未映射；本轮 7 个 standalone 完整通过。未修改 manifest 或 Adapter 规则 |
| F-03 | NON_BLOCKING | C1 受控变体导致 5 个 revisions（Q1/Q2/Q4/Q6/Q7），不是仅 Q1；身份稳定、无重复 Question，但 revision 粒度偏保守 |
| F-04 | NON_BLOCKING | OCR 使用同 PDF 的封存真实 OCR 工件，未重新调用外部 OCR（无 token）；页数/MD/Manifest hash 已验证 |
| F-05 | NON_BLOCKING | DeepTutor `build_qcore_context` 渲染选项出现 `A. A.` 重复（内容 block 已含 label），属消费展示问题，未改 DeepTutor |
| F-06 | NON_BLOCKING | Rehearsal DB 非空（184 条旧 D9 drill 数据）；已确认本卷不在其中，增量可区分 |

## 最终状态

```text
D9_REAL_PDF_INGESTION          PASS
OCR_PIPELINE                   PASS (sealed real artifacts; not re-run)
MANIFEST                       PASS
QUESTION_ADAPTER               PASS (7/12 standalone; 5 composite fail-closed)
CANDIDATE                      PASS
D9_IDENTITY                    PASS
IDEMPOTENCY                    PASS
C1_REVISION                    PASS (with F-03)
C2_SEGMENT_ISOLATION           PASS
EVIDENCE_TRACEABILITY          PASS
ANSWER_TRACEABILITY            PASS
STUDENT_API                    PASS
DEEPTUTOR_BOUNDARY              PASS (with F-05)
PRODUCTION_DB_ISOLATION        PASS
REGRESSION                     PASS
DATA_SAFETY                    PASS

D9_REAL_REHEARSAL              PASS
DSH_EXECUTION                  COMPLETE
MIMO_REVIEW                    PENDING
OWNER_ACCEPTANCE               PENDING
```

`PASS` 仅针对已完成的真实题目闭环（7 个 standalone）与 C1/C2/Idempotency；F-02/F-03/F-04/F-05 均未包装成“全绿”，待 MIMO 判断其是否影响验收口径。本轮未 push。
