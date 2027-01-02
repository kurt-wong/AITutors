# AITutor Engineering Memory Index

- Status: **ACTIVE used for future AITutor tasks; construction formally closed by Owner 2027-01-02; MIMO final review PASS WITH DOCUMENTED LIMITATIONS; Owner accepted that verdict; no further memory-governance rounds; commit/push separately authorized by Owner 2027-01-02**
- Authority: this is an **index and continuity entry**, not a question fact source and not a rule source. `AGENTS.md` and Owner-approved authority documents take precedence.
- Purpose: let a new DSH task load only the relevant prior engineering decisions, fixes, tests and current main-line state; let MIMO independently check whether history was inherited.
- Maintenance cost target: one issue row per change; one generated context manifest per task; no new report system.

## 1. Repository and system map

| System | Primary location | Use |
|---|---|---|
| Agent entry / rules | `AGENTS.md`; `docs/authority/`; `docs/domain/`; `docs/preprocessing/`; `docs/operations/` | current rules and boundaries |
| QCore | `Question Core/` | formal Question/Revision/Instance, Admission, Student API, mapper, assets |
| Preprocessing | `Preprocessing/` | source → OCR → Manifest → Adapter → Admission |
| DeepTutor | `DeepTutor/` | student interaction, practice, chat, learning data |
| LML / Knowledge | `Knowledge Intelligence/`; `Question Core/` references; `runs/` | teaching materials, knowledge/retrieval |
| Assets | `Question Core/strict_adapter/rebuild_ui_maps.py`; `asset_whitelist_server.py`; `runs/qcore_six_subject_accept_01/` | asset map, allowlist, asset service, asset files |
| History / evidence | `docs/history/`; `.workspaces/`; `docs/architecture/`; `docs/reports/` | reports and test evidence; evidence is not current rule |
| This mechanism | `.agents/memory/ENGINEERING-MEMORY-INDEX.md`; `scripts/engineering-memory/`; `tests/engineering_memory/` | index, context generator, check, regression entry |

Round 1/2 evidence workspaces: `.workspaces/knowledge-node-resolver-practical-validation-02/`, `.workspaces/knowledge-node-resolver-student-integration-01/`, `.workspaces/knowledge-node-resolver-student-stabilization-02/`.

## 2. DSH task entry

Before work:

1. Read this index and `AGENTS.md`; only open the related evidence linked here. Do not read all project archives.
2. Generate a short task context (see §4):
   `python scripts/engineering-memory/memory_tool.py context --task "<task>" --keywords "<comma-separated terms>" --out "artifacts/ENGINEERING-CONTEXT-MANIFEST.md"`.
3. Use `--issue EM-001,EM-002` if the task already names an issue.
4. Include the generated manifest's relevant history, current main status and regression commands in the task working context. The manifest is not a new report.
5. Run `python scripts/engineering-memory/memory_tool.py gate --manifest artifacts/ENGINEERING-CONTEXT-MANIFEST.md` before design/implementation; a failed/missing gate or manual summary is a stop-and-report condition.

At close:

- update the affected issue row and status;
- record tests/evidence and MIMO verdict;
- do not mark `VERIFIED` from a historical PASS or a report alone; current code + actual test evidence are required;
- if no history is relevant, state `no relevant historical issue` in the task result; do not invent an issue ID.

## 3. Historical issue and regression register

Every important issue has one stable `EM-###` ID. `OI-*` remains the separate Owner/authority open-issue register; do not reuse those IDs for this register.

| ID | Domain | Issue | First seen | Root cause | Historical fix / current location | Tests / evidence | MIMO | Current main state | Regression |
|---|---|---|---|---|---|---|---|---|---|
| EM-001 | options / adapter | Manifest `options_lines` declared but standalone choice with no `options[]` is silently dropped | T2.4 2026-11-04 (report UNKNOWN); revalidated 2027-01-02 | `mapper._refine_option_specs` only reads `unit.options` or table labels; no text `options_lines` fallback | main not fixed; candidate `.workspaces/knowledge-node-resolver-student-stabilization-02/patches/qcore_mapper_option_fallback.patch`; candidate reports/OPTION_LINEAGE_87.md | `.workspaces/knowledge-node-resolver-student-stabilization-02/reports/OPTION_LINEAGE_87.md`; `.workspaces/knowledge-node-resolver-student-stabilization-02/artifacts/eval/option_candidate_mapper_test.json`; `Question Core/tests/strict_adapter/test_option_same_line_split.py` | Round1 PWDL per Owner-provided context; Round2 NOT PERFORMED | NOT_INTEGRATED | main mapper still returns 0 options for the 87; isolated candidate restores 85/87; no new main regression |
| EM-002 | assets | Asset map and active asset package cover only 9/102 sample rows; 84/85 image questions unserved; global `asset_id` collisions | 2026-12-01 Learning Workflow; revalidated 2027-01-02 | map and active allowlist bound to old 169-question acceptance state; new data has 605 distinct published asset IDs; asset IDs reused across sources | `Question Core/strict_adapter/rebuild_ui_maps.py` (commit `9d628ff24`); asset map commit `60f6b9bfe`; isolated rerun qid 228492 / asset 93; active allowlist 93 entries, root 278 files | `.workspaces/knowledge-node-resolver-student-stabilization-02/reports/ASSET_IDENTITY_REPORT.md`; `.workspaces/knowledge-node-resolver-student-stabilization-02/artifacts/eval/asset_audit_500.json`; `.workspaces/knowledge-node-resolver-student-stabilization-02/artifacts/logs/rebuild_ui_maps.log` | Round1 PWDL per Owner-provided context; Round2 NOT PERFORMED | PARTIALLY_VERIFIED | old 9 assets still served; 84/85 unresolved; map rebuild mechanism works, package/identity contract incomplete; no new main regression |
| EM-003 | Student API / visibility | Student API lacks the documented service-side published/complete visibility rule; zero-option revisions still have `completeness=complete` | 2026-12-23 authority docs; revalidated 2027-01-02 | `student_api.py` `build_student_list` and `build_student_detail` check published only; no trustworthy structural completeness signal | main not implemented; Round 1 DeepTutor gate is a workaround; candidate analysis in stabilization workspace | `.workspaces/knowledge-node-resolver-student-stabilization-02/reports/STUDENT_GATE_REUSE_ANALYSIS.md`; `.workspaces/knowledge-node-resolver-student-stabilization-02/artifacts/eval/backend_error_tests.json`; `docs/domain/QUESTION_DOMAIN_RULES.md` | Round1 PWDL per Owner-provided context; Round2 NOT PERFORMED | UNRESOLVED | current API still has no complete filter; do not treat Round 1 gate as service-side rule; no new main regression |
| EM-004 | cross-repo / Resolver-Student API | Resolver → QCore Student API → Practice integration exists only in isolated workspace; main DeepTutor has no `/student/find` and no rebuilt qid map | 2027-01-02 Round 1/2 | task isolation; no main integration; feature and rebuilt map remain candidate | isolated `deeptutor/` and Round 2 qid-map 228492; no main code change | `.workspaces/knowledge-node-resolver-student-stabilization-02/reports/E2E30.md`; `.workspaces/knowledge-node-resolver-student-stabilization-02/artifacts/eval/e2e30_question_identity.json`; `.workspaces/knowledge-node-resolver-student-stabilization-02/reports/REGRESSION.md` | Round1 PWDL per Owner-provided context; Round2 NOT PERFORMED | NOT_INTEGRATED | isolated 30/30 journeys and 30/30 identity; main feature absent; existing main practice/chat not changed |
| EM-005 | options / image-options | Historical 29,799 published choice questions have no OptionItem because options are in images; no image-option contract | `AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01` (date UNKNOWN); revalidated 2027-01-02 | options expressed only inside image blocks; existing contract has no image-option structure; Owner decision pending | no fix; historical audit only; do not conflate with EM-001 | `docs/architecture/AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01-PART2-AUDIT.md`; `docs/architecture/AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01-PART3-PROGRESS.md`; Round 2 option lineage as contrast | not independently reviewed in this session; historical finding | UNRESOLVED | unresolved; no option contract change; no new main regression |
| EM-006 | identity / contract | QCore Question/Revision identity contract verified | 2027-01-02 Round 1/2 | N/A (verified capability, regression guard) | `Question Core/strict_adapter/student_api.py`; isolated candidate stack; main QCore API unchanged | `.workspaces/knowledge-node-resolver-student-stabilization-02/reports/E2E30.md`; `.workspaces/knowledge-node-resolver-student-stabilization-02/artifacts/eval/e2e30_question_identity.json` | Round1 PWDL per Owner-provided context; Round2 NOT PERFORMED | VERIFIED | 30/30 isolated Question/Revision match; current QCore Student API code unchanged; no mismatch |

Footnote: `MIMO` field records only the evidence available in this checkout; `Round2 NOT PERFORMED` means no independent Round-2 verdict exists and must not be implied.

## 4. DSH context manifest template

Generated by `scripts/engineering-memory/memory_tool.py context`; keep it short (one page). Required fields:

```
# ENGINEERING-CONTEXT-MANIFEST
## Task
## 1. Systems / repositories
## 2. Relevant historical implementations and decisions
## 3. Similar historical issues (EM IDs)
## 4. Current main-line state
## 5. Required regression tests / commands
## 6. Allowed and forbidden operations
## 7. Update required at close
```

If the selected issue is `NOT_INTEGRATED`, the manifest must say so and must not describe the isolated candidate as main-line verified. If the task is unrelated to all issues, the generator returns `NO RELEVANT HISTORICAL ISSUE` and the DSH result records that explicitly.

## 5. MIMO independent review entry

MIMO must independently read this index and the original evidence paths, not only the DSH manifest. Mandatory checks:

1. Did DSH read and use the relevant engineering memory? Check the generated manifest and task context.
2. Did DSH miss a reusable historical implementation or existing fix?
3. Did current code/tests preserve existing verified capabilities (especially EM-006 and the documented invariants)?
4. Do the linked regression tests/evidence exist and were they actually executed for the affected issue?
5. Is any historical issue recurring? If yes, link the existing EM ID; do not create a duplicate.
6. Did DSH update this index row/status/tests/MIMO verdict at close?
7. Is any `VERIFIED` claim backed by current code + test evidence, not historical PASS alone?

Commands for MIMO:

```
python scripts/engineering-memory/memory_tool.py verify
python -m unittest discover -s tests/engineering_memory -v
python scripts/engineering-memory/memory_tool.py mimo-check --manifest <DSH generated manifest>
```

`gate` is the DSH preflight alias of the same mechanical check; `mimo-check`/`gate` are completeness checks, never a substitute for the independent MIMO verdict.

MIMO must not give a full PASS if the historical inheritance checks were not performed. If MIMO is unavailable, the DSH result must record `MIMO NOT PERFORMED`; it must not fabricate a verdict.

## 6. Regression test entry

Use existing tests first; do not rebuild CI.

| Entry | Command | Meaning |
|---|---|---|
| Mechanism self-check | `python -m unittest discover -s tests/engineering_memory -v` | validates index, issue IDs, evidence links, context generation for the four validation scenarios |
| Options parser guard (current main) | `python -m pytest "Question Core/tests/strict_adapter/test_option_same_line_split.py" "Question Core/tests/strict_adapter/test_option_span_clamp.py" "Question Core/tests/strict_adapter/test_manifest_line_range_contract.py" -q` | existing parser tests; does not claim EM-001 fixed in main |
| Option-loss candidate evidence | `.workspaces/knowledge-node-resolver-student-stabilization-02/scripts/...` and `artifacts/eval/option_candidate_mapper_test.json` | isolated candidate; required re-import not done |
| Asset audit (read-only DB + 8812) | `python .workspaces/knowledge-node-resolver-student-stabilization-02/scripts/asset_audit.py` | requires `QCORE_DATABASE_URL`; not a CI test; evidence is recorded |
| Gate boundary | `python .workspaces/knowledge-node-resolver-student-stabilization-02/scripts/test_backend_errors.py` | checks current 502/503 and gate boundary; does not prove a service-side complete filter |
| 30-journey identity | `python .workspaces/knowledge-node-resolver-student-stabilization-02/scripts/audit_e2e30.py` | requires Round-2 stack/evidence; isolated integration |

## 7. Current UNRESOLVED / UNKNOWN

- EM-001: option loss not integrated; 85 formal student-visible option sets still absent.
- EM-002: 84/85 image questions unserved; active asset package and global asset-ID contract unresolved.
- EM-003: service-side completeness contract not implemented.
- EM-004: find/practice integration not in main.
- EM-005: image-option structure gap; Owner decision pending.
- UNKNOWN: T2.4 report not found; Round-2 MIMO not performed; some historical dates; asset files outside tested roots.
- Existing Round-2 search scope remains the 500-question candidate index; not a full catalog.

## 8. Update rules (low cost)

- One issue = one row; never create a second ID for a recurrence. If an old issue recurs, update its `Regression` field and evidence.
- Status values only: `VERIFIED`, `PARTIALLY_VERIFIED`, `REGRESSED`, `NOT_INTEGRATED`, `UNRESOLVED`, `UNKNOWN`.
- A status change requires a current-code and test/evidence note. Historical PASS is not enough.
- A new issue needs a new `EM-###`; update this index only. Do not create a new report file for ordinary work.
- Keep `MEMORY.md` as the project-memory index; this file is the engineering-history entry. Do not copy original reports here.
- If evidence is unavailable, write `UNKNOWN`; do not fill it in by inference.

## 9. Mechanism validation (2027-01-02)

- Round-1 recovery: `.workspaces/aitutor-engineering-memory-continuity-implementation-01/reports/ENGINEERING-MEMORY-RECOVERY-REPORT.md`.
- Round-3 DSH validation: `.workspaces/aitutor-engineering-memory-continuity-implementation-01/reports/ENGINEERING-MEMORY-VALIDATION-REPORT.md`; generated contexts/tests under `artifacts/round3/`.
- Mechanism tests: 5 passed; existing option-parser guard: 19 passed; `verify`: 6 issues, 0 errors.
- Prior mechanism MIMO independent review: **PASS WITH DOCUMENTED LIMITATIONS** (`.workspaces/aitutor-engineering-memory-continuity-implementation-01/reports/MIMO-ENGINEERING-MEMORY-CONTINUITY-REVIEW.md`).
- Enforcement/history update final MIMO review: **PASS WITH DOCUMENTED LIMITATIONS** (`.workspaces/aitutor-engineering-memory-enforcement-and-historical-continuity-01/reports/MIMO-ENGINEERING-MEMORY-FINAL-REVIEW.md`); Owner accepted this verdict on 2027-01-02 and closed engineering-memory construction. Mechanism remains active for future tasks. MIMO fresh-session loader probe limitation remains documented; no further governance rounds; commit/push separately authorized by Owner 2027-01-02.
- The mechanism was delivered in the main working tree uncommitted; Owner/MIMO review and commit decision are pending. No Round 4 is planned.
- Enforcement/history update (2027-01-02): `AGENTS.md` §7.1 and `ENGINEERING_WORKFLOW.md` §2.1/§2.2/§9 now require memory read/context/gate; OD-26 records the Owner source. Historical deliverables §10 (17 tasks) and Owner 2026-12-29 deferral §11 added. DSH fresh-agent probe: `.workspaces/aitutor-engineering-memory-enforcement-and-historical-continuity-01/artifacts/validation/dsh-rule-load-probe.md`; context/gate passed. MIMO independent final review is pending; no MIMO loader verification yet.

## 10. Historical deliverables index

These are completed engineering tasks/decisions, not open issues. They exist to make prior work reusable and to prevent re-investigation or re-development. `当前有效性` is only `ACTIVE`, `SUPERSEDED`, `PARTIALLY_VALID`, or `UNKNOWN`; `集成状态` distinguishes mainline, isolated workspace, uncommitted patch, design-only, and candidate.

| Category | Task ID | 完成目标 | 实际成果 | 仓库及路径 | Commit | Workspace | 验证证据 | MIMO | 集成状态 | 当前有效性 | 后续约束 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A System architecture / contracts | AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01 | QCore→DeepTutor learning workflow, display maps, knowledge map, practice/PDF | `rebuild_ui_maps.py`; qid 169; asset 93/185; knowledge map; Student API teaching content; worksheet PDF; 169-question browser flow | `Question Core/strict_adapter/rebuild_ui_maps.py`; `DeepTutor/web/lib/qcore-adapter/asset-map-current.json`; `DeepTutor/web/lib/qcore-adapter/qid-map-current.json`; `docs/business-flow/AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01.md` | Root `9d628ff24`; DeepTutor `60f6b9bfe` | `UNKNOWN` (report/docs; no task workspace recovered) | `docs/business-flow/AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01.md`; `Question Core/strict_adapter/rebuild_ui_maps.py`; `DeepTutor/web/lib/qcore-adapter/asset-map-current.json`; `DeepTutor/web/lib/qcore-adapter/qid-map-current.json` | MIMO PASS recorded in historical report; not independently re-run in this task | 主线（重建脚本与映射存在；快照已过时） | PARTIALLY_VALID | 93/169 是历史验收快照，不得当作 500 题或当前 228K 全量；优先复用重建机制，不得另造资产映射 |
| A System architecture / contracts | AITUTORS-QCORE-SOURCE-DOCUMENT-PROJECTION-AND-STUDENT-SUMMARY-IMPLEMENTATION-01 | QCore source-document read model + student summary API | 10,600 projection records; 228,054 published count; 438 multi-published omissions; summary API 200/no-store; no DB writes | `.workspaces/aitutors-qcore-projection-and-student-summary-implementation-01/root`; `Question Core/strict_adapter/student_api.py`; `Question Core/strict_adapter/source_document_projection.py`; `Question Core/strict_adapter/generate_source_document_projection.py` | Baseline Root `cc622a749db1018bbb4d8e7971bb3b9938fa2a07`; DeepTutor `006a185bd44c45a184a559713240c3607b1cf76d`; Preprocessing `2144c7560261133a73dad516fe236bcc97fede6e`; no implementation commit | `.workspaces/aitutors-qcore-projection-and-student-summary-implementation-01` | `.workspaces/aitutors-qcore-projection-and-student-summary-implementation-01/implementation-report.md`; `.workspaces/aitutors-qcore-projection-and-student-summary-implementation-01/MIMO-IMPLEMENTATION-REVIEW.md` | PASS WITH DOCUMENTED LIMITATIONS | 仅隔离工作区（未提交） | PARTIALLY_VALID | 不重复设计 projection/summary API；不得把隔离实现当作主线已集成；不得写正式 projection |
| B Preprocessing / formal admission | AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01 | Recover three-subject questions and audit completeness | 103,408-question audit evidence; 29,799 published choice questions without OptionItem (options in images); 3,998 options parse/filter cases | `docs/architecture/AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01-PART2-AUDIT.md`; `docs/architecture/AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01-PART3-PROGRESS.md` | UNKNOWN | UNKNOWN (historical audit; docs/evidence only) | `docs/architecture/AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01-PART2-AUDIT.md`; `docs/architecture/AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01-PART3-PROGRESS.md` | MIMO conclusion UNKNOWN in current checkout | 历史审计/仅设计 | PARTIALLY_VALID | 图片选项为已确认结构缺口；Owner 决策未完成；不得当作新发现；不得与 EM-001 文本选项丢失混淆 |
| B Preprocessing / formal admission | AITUTORS-PREPROCESSING-ADAPTER-ADMISSION-PUBLISH-END-TO-END-CLOSURE-05 | Recover formal Preprocessing→Adapter→Admission→Publish chain | Historical chain recovered; Adapter/Admission reused; no second Admission writer; image-asset and DOC matrices OPEN | `.workspaces/aitutors-preprocessing-adapter-admission-publish-end-to-end-closure-05` | Baseline Root `510384da`; DeepTutor `1f19da589`; Preprocessing `2144c756`; no task commit recorded | `.workspaces/aitutors-preprocessing-adapter-admission-publish-end-to-end-closure-05` | `.workspaces/aitutors-preprocessing-adapter-admission-publish-end-to-end-closure-05/FINAL-REPORT.md`; `.workspaces/aitutors-preprocessing-adapter-admission-publish-end-to-end-closure-05/MIMO-FINAL-CLOSURE-05-REVIEW.md` | PASS WITH DOCUMENTED LIMITATIONS; NAS production not ready | 仅隔离工作区（未提交） | PARTIALLY_VALID | 图像资产和 DOC 恢复矩阵仍 OPEN；不得重造 Admission/API 或声称生产就绪 |
| B Preprocessing / formal admission | AITUTORS-PREPROCESSING-RELIABILITY-AND-PUBLISH-VERIFICATION-CLOSURE-06 | Close image-asset, DOC/DOCX recovery and current-round Publish verification | Real image retry→3 assets; DOCX retry/timeout; formal approve→publish→state snapshot; Student API 200/404 behavior | `.workspaces/aitutors-preprocessing-reliability-and-publish-verification-closure-06` | Baseline Root `510384da`; DeepTutor `1f19da589`; Preprocessing `2144c756`; no task commit recorded | `.workspaces/aitutors-preprocessing-reliability-and-publish-verification-closure-06` | `.workspaces/aitutors-preprocessing-reliability-and-publish-verification-closure-06/FINAL-REPORT.md`; `.workspaces/aitutors-preprocessing-reliability-and-publish-verification-closure-06/MIMO-FINAL-TASK06-REVIEW.md` | Software PASS; NAS readiness READY WITH DOCUMENTED LIMITATIONS; deployment NOT AUTHORIZED | 仅隔离工作区（未提交） | PARTIALLY_VALID | 生产 NAS 未部署；不得把就绪当授权；保留历史失败矩阵证据 |
| C Student flow | AITUTORS-KNOWLEDGE-NODE-RESOLVER-PILOT-01 | First Resolver pilot over 100 real questions and 30 intents | 100 questions; 30 intents; production local Qwen 90 resolved; closed-loop evidence; no formal mapping writes | `.workspaces/knowledge-node-resolver-pilot-01` | No task commit (isolated) | `.workspaces/knowledge-node-resolver-pilot-01` | `.workspaces/knowledge-node-resolver-pilot-01/README.md`; `.workspaces/knowledge-node-resolver-pilot-01/reports/KNOWLEDGE-NODE-RESOLVER-PILOT-01-REPORT.md` | NOT PERFORMED in DSH session | 仅隔离工作区（未提交） | PARTIALLY_VALID | Pilot 结论不替代正式 Mapping；Qwen4 Strata 未修复；不得宣称全量或生产就绪 |
| C Student flow | AITUTORS-KNOWLEDGE-NODE-RESOLVER-PRACTICAL-VALIDATION-02 | Validate Resolver on 500 questions and 60 intents | 500 questions/60 intents; experimental index; local Qwen production/consumption evidence; limits recorded | `.workspaces/knowledge-node-resolver-practical-validation-02` | No task commit (isolated) | `.workspaces/knowledge-node-resolver-practical-validation-02` | `.workspaces/knowledge-node-resolver-practical-validation-02/README.md`; `.workspaces/knowledge-node-resolver-practical-validation-02/reports/KNOWLEDGE-NODE-RESOLVER-PRACTICAL-VALIDATION-02-REPORT.md` | NOT PERFORMED in DSH session | 仅隔离工作区（未提交） | PARTIALLY_VALID | 500 题索引不是正式 QCore Mapping；图像语义未送入 LLM；不得重做已完成的选型/评估 |
| C Student flow | AITUTORS-KNOWLEDGE-NODE-RESOLVER-STUDENT-INTEGRATION-01 | Round-1 student product integration | Isolated `/student/find`; Resolver→Student API→Practice; 20/20 browser journeys; 20/20 identity; existing practice/chat regression | `.workspaces/knowledge-node-resolver-student-integration-01/deeptutor`; `.workspaces/knowledge-node-resolver-student-integration-01/reports` | No task commit (isolated) | `.workspaces/knowledge-node-resolver-student-integration-01` | `.workspaces/knowledge-node-resolver-student-integration-01/README.md`; `.workspaces/knowledge-node-resolver-student-integration-01/reports/E2E20.md` | PWDL per Owner-provided context; independent Round-1 review file not recovered here | 仅隔离工作区（未提交） | PARTIALLY_VALID | Round-1 P0 asset/content limits remain; `/student/find` not in main; do not treat isolated flow as mainline |
| C Student flow | AITUTORS-KNOWLEDGE-NODE-RESOLVER-STUDENT-STABILIZATION-02 | Round-2 historical recovery and stabilization | Recovered rebuild_ui_maps; qid 228,492 in isolated copy; asset 93; 85/87 option loss lineage; candidate mapper patch; 30/30 journeys; 30/30 identity | `.workspaces/knowledge-node-resolver-student-stabilization-02` | No task commit (isolated); candidate patch only | `.workspaces/knowledge-node-resolver-student-stabilization-02` | `.workspaces/knowledge-node-resolver-student-stabilization-02/reports/ROUND2_REPORT.md`; `.workspaces/knowledge-node-resolver-student-stabilization-02/reports/ASSET_IDENTITY_REPORT.md`; `.workspaces/knowledge-node-resolver-student-stabilization-02/reports/OPTION_LINEAGE_87.md` | NOT PERFORMED in DSH session | 仅隔离工作区（未提交） | PARTIALLY_VALID | Formal QCore options/assets not fixed; candidate patch not integrated; do not re-open as new discovery |
| D C-02 / NAS deployment | AITUTORS-C08-CANDIDATE-REMEDIATION-AND-BASELINE-CONSOLIDATION-01 | C-08 candidate remediation and baseline consolidation | C-03 false-Composite fix; C-04 TSC direct OCR fix; candidate image build; C-02 stack update; C-07 candidate readiness | `.workspaces/c08-remediation/evidence`; `.workspaces/c02` | Candidate branch: Root `ee1c2cc3c135882e117c5d5e6ad37fa2247bb93b`; DeepTutor `0f40be3973025603a9b199a1c363cbafea75cdf9`; Preprocessing `dca741f83e960a5c23fa30948f134a4e5f219a13` | `.workspaces/c08-remediation` | `.workspaces/c08-remediation/evidence/C08_FINAL_COMPLETION_REPORT.md`; `.workspaces/c08-remediation/evidence/C08_MIMO_FINAL_INDEPENDENT_REVIEW.md` | PASS WITH DOCUMENTED LIMITATIONS; C-07 READY WITH DOCUMENTED LIMITATIONS; production NOT AUTHORIZED | Candidate/隔离（非当前 main） | PARTIALLY_VALID | C-02/C-08 candidate is not Windows production; production cutover not authorized; do not modify 18687/8668 under memory task |
| D C-02 / NAS deployment | AITUTORS-NAS-DEPLOYMENT-AND-DATA-MIGRATION-PLAN-01 | Define NAS data/asset/deployment boundary | QCore has 56,276 asset refs; active assets include allowlist/files; `/qcore-assets/` same-origin; environment separation | `docs/architecture/AITUTORS-NAS-DEPLOYMENT-AND-DATA-MIGRATION-PLAN-01.md`; `docs/architecture/AITUTORS-NAS-DEPLOYMENT-AND-DATA-MIGRATION-PLAN-02.md`; `docs/architecture/AITUTORS-NAS-DEPLOYMENT-AND-DATA-MIGRATION-PLAN-03.md` | No task commit recorded | UNKNOWN (design docs) | `docs/architecture/AITUTORS-NAS-DEPLOYMENT-AND-DATA-MIGRATION-PLAN-01.md`; `docs/architecture/AITUTORS-NAS-DEPLOYMENT-AND-DATA-MIGRATION-PLAN-02.md`; `docs/architecture/AITUTORS-NAS-DEPLOYMENT-AND-DATA-MIGRATION-PLAN-03.md` | MIMO conclusion UNKNOWN in current checkout | 仅设计（未部署） | ACTIVE | Same-origin `/qcore-assets/` is required; Windows host URLs are not deployment contract; no NAS action from memory task |
| D C-02 / NAS deployment | NAS-P3-CANDIDATE-DEPLOYMENT-AND-ACCEPTANCE | NAS P3 candidate deployment/acceptance | Candidate stack, health checks, acceptance evidence; P3 remains BLOCKED | `docs/operations/NAS-P3-CANDIDATE-DEPLOYMENT-AND-ACCEPTANCE-REPORT.md`; `docs/operations/NAS-P3-CANDIDATE-MIMO-REVIEW-PACKAGE.md` | No task commit recorded | Candidate deployment evidence in docs/operations and `.workspaces` | `docs/operations/NAS-P3-CANDIDATE-DEPLOYMENT-AND-ACCEPTANCE-REPORT.md`; `docs/operations/NAS-P3-CANDIDATE-MIMO-REVIEW-PACKAGE.md` | Candidate review evidence recorded; P3 production promotion NOT AUTHORIZED | 仅Candidate（非生产） | PARTIALLY_VALID | P3 BLOCKED; no production switch; do not reuse candidate acceptance as production acceptance |
| E Knowledge / Resolver | AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01 | Knowledge Foundation, KR/QKM ruled mapping | KFC-0.1 7,230 nodes/5,056 relations; QKM-0.2 mapping; rulebooks; constrained lexical mapping; partial/no_match | `docs/architecture/AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01.md`; `Knowledge Intelligence/` | UNKNOWN (documented in report) | UNKNOWN (workspace not recovered in this check) | `docs/architecture/AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01.md` | MIMO conclusion UNKNOWN in current checkout | 仅隔离/实验 | PARTIALLY_VALID | Owner 2026-12-29 deferred final Knowledge Canonical/graph/vector/Mapping architecture; do not restart as default |
| E Knowledge / Resolver | AITUTORS-QCORE-KNOWLEDGE-CANONICAL-FULL-MAPPING-01 | Full Knowledge Canonical mapping sample/evaluation | 228,054 visible questions; 90-sample; 338 candidates; 227,964 pending; full mapping not run; baseline 0df39056 | `.workspaces/qcore-knowledge-canonical-full-mapping-01` | Baseline Root `0df39056228f0354ab95395f49321cc0054432d7`; no task commit | `.workspaces/qcore-knowledge-canonical-full-mapping-01` | `.workspaces/qcore-knowledge-canonical-full-mapping-01/REPORT_INDEX.md`; `.workspaces/qcore-knowledge-canonical-full-mapping-01/reports/MIMO_INDEPENDENT_REVIEW.md` | PASS_WITH_LIMITATIONS (sampled, not full); full mapping not executed | 仅隔离工作区（未提交） | PARTIALLY_VALID | Owner 2026-12-29 deferral; 227,964 pending; do not resume full mapping without new authorization |
| E Knowledge / Resolver | AITUTORS-GRAPH-INTELLIGENCE-COMPLETE-EVALUATION-AND-ARCHITECTURE-DECISION-01 | Graph Intelligence evaluation and architecture decision | Native-based selected; Graphify rejected; 7 materials/164 units; read-only experiments; no production integration | `.workspaces/graph-intelligence-complete-evaluation-01` | Baseline Root `0df39056228f0354ab95395f49321cc0054432d7`; no task commit | `.workspaces/graph-intelligence-complete-evaluation-01` | `.workspaces/graph-intelligence-complete-evaluation-01/README.md`; `.workspaces/graph-intelligence-complete-evaluation-01/DSH_FINAL_COMPLETE_EVALUATION_REPORT.md` | MIMO final review pending in README; independent review not recovered | 仅设计/实验 | PARTIALLY_VALID | Owner 2026-12-29 deferred final graph/vector architecture; Graphify rejected; no production integration |
| E Knowledge / Resolver | AITUTORS-GRAPH-INTELLIGENCE-NATIVE-IMPLEMENTATION-BATCH-1 | Native Graph Intelligence batch 1 | GI-01..07/12 modules; immutable versioned views; read-only query; 35 tests; GI-05 hardening | `.workspaces/graph-intelligence-native-implementation-batch-1` | Baseline Root `0df39056228f0354ab95395f49321cc0054432d7`; no task commit | `.workspaces/graph-intelligence-native-implementation-batch-1` | `.workspaces/graph-intelligence-native-implementation-batch-1/README.md`; `.workspaces/graph-intelligence-native-implementation-batch-1/reports/OWNER_FINAL_ACCEPTANCE_BATCH1.md` | MIMO PASS for GI-05 hardening; Owner accepted batch 1 with documented limitations 2026-12-28 | 仅隔离工作区（未提交） | PARTIALLY_VALID | Production integration NOT AUTHORIZED; Owner 2026-12-29 deferral remains; do not restart final architecture |
| A System architecture / contracts | AITUTORS-LEARNING-MATERIAL-LIBRARY-P1-END-TO-END-INTEGRATION-01 | LML P1 MinIO + isolated learning_materials | MinIO originals; isolated `learning_materials`; material/unit/chunk; accepted P1 | `docs/architecture/AITUTORS-LEARNING-MATERIAL-LIBRARY-P1-END-TO-END-INTEGRATION-01.md`; `Knowledge Intelligence/Retrieval/` | Root `fbf18c86e`; DeepTutor `68d9c5e74` | `UNKNOWN` (task workspace not recovered in this check) | `docs/architecture/AITUTORS-LEARNING-MATERIAL-LIBRARY-P1-END-TO-END-INTEGRATION-01.md` | MIMO PASS / Owner ACCEPTED (historical memory) | 主线（已提交） | ACTIVE | LML and QCore remain separated; no production QCore writes; do not merge LML DB/MinIO; Owner accepted scope only |

## 11. Owner decisions and deferred direction

| Decision | Date / source | Constraint for future tasks | Repository evidence |
|---|---|---|---|
| Defer final architecture of Knowledge Canonical, knowledge graph, vector retrieval, and Mapping | Owner direct instruction **2026-12-29** (provided in current task); not found in the current repository decision register | Do not treat these directions as default pending implementation; do not restart final architecture, full mapping, vector retrieval or graph work without a new explicit Owner authorization. Existing Canonical/graph/vector/mapping work remains isolated, partial or deferred | No 2026-12-29 record found in repository docs or `OWNER_DECISION_REGISTER.md`; related tasks are listed in §10. This is an evidence gap for Owner to record, not a reason to invent a repo source |
| Source truth, identity, QCore/DeepTutor/LML boundary, roles | `docs/authority/OWNER_DECISION_REGISTER.md` OD-01, OD-03, OD-05, OD-06; `AGENTS.md` | Preserve original source facts; do not conflate Source Element identity with QCore Question identity; QCore is formal question authority; DeepTutor learning data remains protected until separately migrated; DSH executes, MIMO reviews read-only, Owner decides | `docs/authority/OWNER_DECISION_REGISTER.md`; `docs/domain/QUESTION_DOMAIN_RULES.md`; `docs/domain/DATA_AUTHORITY_AND_PROTECTION.md`; `docs/architecture/ARCHITECTURE_OVERVIEW.md` |
| Project memory protocol | `OWNER_DECISION_REGISTER.md` OD-07; `AGENTS.md`; `docs/engineering/ENGINEERING_WORKFLOW.md` §9 | Memory is an index/experience layer, not a fact source; original reports remain evidence; update through the existing memory entry; do not create a second memory system | `.agents/memory/MEMORY.md`; `.agents/memory/README.md`; `docs/engineering/ENGINEERING_WORKFLOW.md` |
| C-08 candidate baseline and production boundary | `docs/operations/` C-08 evidence; `.workspaces/c08-remediation/evidence/C08_FINAL_COMPLETION_REPORT.md` | Candidate readiness is not production authorization; production cutover, NAS and 18687 remain separately authorized | `.workspaces/c08-remediation/evidence/C08_FINAL_COMPLETION_REPORT.md`; `.workspaces/c08-remediation/evidence/C08_MIMO_FINAL_INDEPENDENT_REVIEW.md` |
