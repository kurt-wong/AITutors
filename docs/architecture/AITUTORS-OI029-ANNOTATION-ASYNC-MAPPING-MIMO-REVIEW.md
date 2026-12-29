# MIMO Independent Re-Review (Revision 2) — AITUTORS-OI029-ANNOTATION-CONTRACT-AND-ASYNC-MAPPING-GAP-ASSESSMENT-01

- Reviewer: MIMO (independent, read-only reviewer role; not the executor)
- Date: 2026-12-26
- Revised DSH report: `D:\Project\AITutors\.workspaces\oi029-annotation-async-assessment\OI029_ANNOTATION_ASYNC_MAPPING_GAP_ASSESSMENT.md` (revision 2, 200 lines)
- First draft preserved: `...\OI029_ANNOTATION_ASYNC_MAPPING_GAP_ASSESSMENT.v1.md` (281 lines)
- First MIMO review: `...\MIMO_INDEPENDENT_REVIEW.md` (verdict FAIL; findings M1–M5 and minors)
- Reviewed state: main root committed baseline `5f892dd98` (dirty); OI-029 root worktree `d83e98631` plus its uncommitted/untracked changes; DeepTutor worktree `7b550074` plus uncommitted `qc_learning.py`; current Windows QCore DB `qcore_six_subject_accept_01`; LML DB `qcore_dev_test`.
- Actions by this review: only this report file was created. No code/data/DB/test/deployment/Git change. No tests were run by DSH or by this re-review; saved evidence and current files were inspected.
- Re-review read-only checks: live QCore/LML counts; QKM asset/manifest/validation/result inspection and v0.2-vs-v0.3 error coverage analysis; target-contract and runtime-coordination code inspection; provenance/git-state checks; evidence-locator checks; current live counts.

## 1. Verdict

**PASS WITH DOCUMENTED LIMITATIONS.**

The revised report is acceptable as the OI-029 annotation-contract / async-mapping gap assessment, subject to the remaining recorded limitations and factual corrections below. It now addresses the first review's M1–M5 in substance:

- QKM-0.2/0.3 rulebook, validators, anchored evidence, assets and asset index are inventoried, including the local-model/MIMO-only policy decision and the QKM validation limitation;
- `qcore-dt-knowledge-contract/v1`/CORE-V1 and QCore mapping ownership / `EvidenceMappingBinding` / dedupe key are adopted as the semantic baseline instead of a parallel contract;
- LML and student-evidence scope (`student-papers`, `knowledge_point_id`, `QcLearningStore`, `kfc-learning-0.1`, mapping-version-at-attempt-time) is included as a separate minimum slice;
- existing DeepTutor runtime coordination/task-board/workers are inventoried and explicitly non-reused, and a concrete job/attempt + result identity/dedupe/supersession model is proposed;
- worktree/SHA/uncommitted/ignored provenance, hard-coded paths and pipeline evidence timing are pinned;
- the Foundation 53-domain map, `learning_evidence_scope` wording, evidence locators and QKM local-model policy are corrected.

No Critical finding remains. The remaining findings are (a) a QKM validation limitation that the report identifies correctly in kind but under-quantifies, and (b) minor factual/record-keeping corrections. None changes the safe dispositions or the direction of the minimum proposal.

This verdict is for the **assessment only**. It does not approve implementation, OI-029 closure, QKM asset acceptance, mapping/backfill, production deployment or cutover; the Owner decisions in the report's §12 remain open.

## 2. Prior Findings — Disposition

| First-review finding | Status in revision 2 | Independent check |
|---|---|---|
| M1 — missed committed QKM-0.2/0.3 rulebook, validation, anchored evidence, assets | **Addressed** (inventory, §3.3, §6, §9, §13; reference/candidate disposition; local-model policy decision) | Rulebook, README, v0.2/v0.3 manifests/results, validation, asset index and QKM error counts inspected |
| M2 — missed `qcore-dt-knowledge-contract/v1` / ownership | **Addressed** (§3.4, §6.3, §8; target contract adopted; ownership not reopened; first-draft ownership question corrected) | Contract docs/JSON and CORE-V1 checked |
| M3 — OI-029 LML/student-evidence half absent | **Addressed** (§2, §8; LML counts, `student-papers`, `QcLearningStore`, `kfc-learning-0.1`, mapping-version-at-attempt-time; separate minimum slice) | LML DB counts 159/12,973/19,225 re-verified; prior OI-029 evidence/register checked |
| M4 — async inventory / job/result substrate under-specified | **Addressed** (§2, §7.1–7.2, §9 M2/M3; runtime coordination/task-board non-reuse rationale; job_id/attempt id/states/substrate/result identity/dedupe/supersession/worker) | `runtime/coordination`, `task_board.py`, feature workers and QCore job-table absence checked |
| M5 — provenance/pinning + hard-coded paths + pipeline timing | **Addressed** (§13; main/worktree SHAs, uncommitted/untracked, gitignored pipeline, hard-coded paths, pipeline evidence timing) | Git state and `.gitignore:88` re-checked; minor node-endpoint wording correction in R2 |
| Minors — domain map, `learning_evidence_scope`, evidence locators, KFC API wording, `_json_hash`, QKM model policy | **Addressed** (§2, §3.1, §5, §13) | Domain map 53/1,120, query.py behavior, absolute sibling evidence paths and code inspected |

## 3. Independently Verified in Revision 2

### 3.1 Live state unchanged / matches the report

- QCore `qcore_six_subject_accept_01` (read-only): questions **228,506**, revisions **246,164**, instances **228,506**; latest state published **228,492**, unpublished **14**; review approved **228,492**, not_ready **13**, pending_review **1**; completeness complete **228,493**, incomplete **13**.
- LML `qcore_dev_test`: **159** materials / **12,973** units / **19,225** chunks.
- Legacy mapping: **169** rows; the earlier 169/169 published/approved/revision-match check still applies.
- No new DSH code/asset/Git changes were found during re-review; the OI-029 worktree status is unchanged from the first review (`evolution.py`/`api.py` and tests untracked; `__init__.py`, `student_api.py`, its test modified; pipeline gitignored under `Question Core/runs/`; DeepTutor `qc_learning.py` modified). The assessment workspace contains only the v1 report, revision 2, first MIMO review and this re-review.

### 3.2 QKM-0.2 / QKM-0.3 (the main new content)

- QKM-0.2: 169 inputs; results 144 `rule_accepted` / 24 `needs_review` / 1 `no_match`; 322 refs; roles 129 primary / 115 secondary / 78 supporting; model `qwythos-9b:latest` (Ollama); prompt QKMP-0.2; rulebook QKM-0.2; input/output hashes. Verified.
- QKM-0.3: 25 inputs (24 `needs_review` + 1 `no_match` from QKM-0.2); results 22 `rule_accepted` / 2 `needs_review` / 1 `no_match`; `all_anchored: true`; all 22 accepted rows have `evidence_verified: true`; the 2 needs_review rows have `evidence_verified: false`; the 1 no_match has no evidence. Verified.
- QKM-0.2 validation errors verified: `validation.json` has **167 errors**: **132** `evidence quote not in question text`, **24** `rule_accepted without valid mapping`, **11** `unknown/candidate-miss node`. 86 distinct error qids. In the final `results.jsonl`, **62 of the 144 `rule_accepted` qids** are in the error set (57 with quote errors, 7 with unknown/candidate-miss node errors; overlap), while the 24 `rule_accepted without valid mapping` qids ended as `needs_review`. Manifest says `validation_status: passed` and `ok: true` despite the errors.
- QKM-0.3 error coverage: the 25 v0.3 input qids include **24 of the 24** needs_review error qids but **0 of the 62** error-affected `rule_accepted` qids. So QKM-0.3's anchored re-review did not clear the quote/unknown-node errors on the 62 final `rule_accepted` rows.
- The report's limitation statement is accurate in kind (§2 row, §3.3, §13) and its safe disposition is correct: QKM assets are "REFERENCE/CANDIDATE ONLY until reconciliation", "do not treat every `rule_accepted` as verified or production-ready", and QKM local-model outputs are not production MIMO mappings. The exact scope below (R1) should be recorded for the Owner.

### 3.3 Target contract / boundary / async / policy

- `qcore-dt-knowledge-contract/v1`/CORE-V1: checked matching fields and constraints in §3.4 (QuestionNodeMapping identity, immutable mapping_version, roles, parent_primary, confidence, evidence_quote, source_run_id, EvidenceMappingBinding mapping-version-at-attempt-time, dedupe key, ownership). Report's description and "design_only / no schema implementation" status are accurate.
- Runtime inventory: `RuntimeCoordinator` with memory/Redis, `TurnLease`/`LeaderLease` with fencing token/expiry, heartbeat/recovery; `TaskBoardStore` SQLite; feature workers/schedulers (`grading_worker.py`, `async_task.py`, `web_source/scheduler.py`, `knowledge/indexing_run.py`, `cron_tool.py`, etc.). QCore DB has no job/task/attempt/lease tables. Report's "not a mapping job queue / not a backend job ledger" dispositions are supported.
- The proposed job/result model is concrete enough for the assessment stage: job identity formula, attempt id, states, serialized single-writer, append-only job/result journal or QCore-owned table (with explicit Owner ownership decision), result identity `(question_id, revision_id, mapping_version, node_id, role)` / per-version event, rerun idempotency, version retention/supersession, evidence binding to the active mapping_version, parameterized MIMO pipeline + reconciler. Remaining precision notes in R3.
- QKM local-model policy is correctly raised as an Owner decision; the report does not promote QKM results to production MIMO mappings.
- LML/student evidence is correctly scoped as a separate minimum slice; the report does not claim it is implemented or verified.

### 3.4 Provenance / evidence locators

- Revision 2 pins main root `5f892dd98` (dirty), OI-029 worktree `d83e98631` + uncommitted/untracked, DeepTutor `7b550074` + uncommitted `qc_learning.py`, pipeline gitignored under `Question Core/runs/` (`.gitignore:88`), hard-coded paths and pipeline evidence timing. Verified, with the minor correction in R2.
- Evidence locators are now absolute sibling-workspace paths (`D:\Project\AITutors\.workspaces\oi029-runtime-evolution\evidence\...`); files exist and match the cited stats.
- No tests were run by DSH; the report says so and cites saved evidence with the pipeline timing caveat. Consistent with the instruction and with file mtimes.

## 4. Remaining Findings

### Critical
None.

### Major documented limitation (record; does not block this verdict)

**R1 — QKM-0.2 validation defect is reported, but its scope is materially understated and QKM-0.3 does not cover the affected `rule_accepted` rows.**

- The report says "many `evidence quote not in question text` errors and `rule_accepted without valid mapping` errors despite manifest's `validation_status: passed`" and "QKM-0.3 was built to re-review/anchored-evidence 25 rows." That is accurate in kind and the safe disposition is correct, but the actual scope verified is larger:
  - 167 errors total: 132 quote-not-in-text, 24 rule_accepted-without-valid-mapping, 11 unknown/candidate-miss node;
  - **62 of 144 final `rule_accepted` qids** remain affected by errors (57 quote errors, 7 unknown/candidate-miss; overlap), while 24 `rule_accepted without valid mapping` rows were downgraded to `needs_review`;
  - QKM-0.3's 25-row anchored re-review covers 24/24 `needs_review` error qids and **0/62** error-affected `rule_accepted` qids; QKM-0.3's 22 accepted rows are all `evidence_verified: true`, so it validates those 22/25, not the 62.
- Required for the Owner record: add these counts and the QKM-0.3 coverage fact to §2/§3.3/§13; keep `rule_accepted` as rule-level/candidate only (no production consumption), and do not imply QKM-0.2's 144 accepted rows are validated. The report's existing "reference/candidate only until reconciliation" and "do not treat every `rule_accepted` as verified" dispositions are correct and should remain; this is a limitation-recording correction, not a change of recommendation.

### Minor

**R2. Provenance wording: the QCore node endpoint is not uncommitted.** Report §13 says "Evolution `evolution.py`/`api.py` and QCore node endpoint are uncommitted." Verified: `GET /student/knowledge/{node_id}/questions` and `make_knowledge_question_finder` are present in the OI-029 worktree HEAD `d83e98631` (commit line `12a90132b` in the worktree log) and absent from main root `5f892dd`; the uncommitted part is the worktree's `student_api.py` pagination/total modification. `evolution.py`/`api.py` and tests are untracked; DeepTutor `qc_learning.py` is uncommitted. Correct the statement to "committed on the OI-029 worktree branch, absent from main/candidate baseline; evolution.py/api.py and DeepTutor qc_learning.py uncommitted." The assessment's conclusions do not change.

**R3. M2 still leaves the result representation and some identity inputs open.** §7.2 says "one result event for a mapping_version (mappings array + status/reason) **or** one row per node with the target unique key." To make the M2 acceptance ("same mapping_version rerun idempotent") unambiguous, the Owner/contract decision should select one representation (event-level or row-level) or explicitly state they are equivalent views; also pin the `mapping_version` derivation (contract/foundation/model/prompt/input hash — and whether QCore snapshot `content_hash` or canonical payload hash is the input hash) and the job_id/attempt_id derivation. This is a design-precision note, not a rejection of the proposal.

**R4. QKM v0.2/v0.3 manifests also embed hard-coded absolute Windows paths.** The report's §13 hard-coded-path list covers the pipeline (`ROOT/KF/CATALOG`), KFC `DEFAULT_QCORE_MAPPING` and KFC manifest baseline/legacy paths, but QKM `v0.2/manifest.json` and `v0.3/manifest.json` also record absolute `D:\Project\AITutors\...` `files.path` values (while `manifests/asset_index.json` uses relative repository paths). Add the QKM manifests to the path-parameterization list if QKM assets/validators are reused; their hashes are otherwise reproducible.

**R5. Qwen 35B naming precision.** The report's "Qwen3.5-4B/35B/9B experiments" is imprecise for the 35B case: `local-qwen-experiment/local_qwen_config.json` uses `model: qwen4-35b-a3b-compact` (provider `local_qwen`); the Qwen3.5 4B/9B evidence is separate. The "isolated, not production MIMO mappings" point is unaffected; correct the model-family label if precision matters.

**R6. QKM-0.2 limitation wording.** §3.3 says "some `rule_accepted` without valid mapping errors"; the 24 such errors are on rows that end as `needs_review` in results; the remaining 62 affected rows are still `rule_accepted` with quote/unknown-node errors. Clarify in R1's edit so a reader does not think the 62 are all "downgraded" or that the 24 are final `rule_accepted`.

## 5. Focus-Area Conclusions (Revision 2)

- **Missed existing capabilities:** QKM, target contract, LML/evidence, runtime coordination, domain map and provenance are now covered. Remaining gap: exact QKM v0.2 validation scope / v0.3 coverage (R1), QKM absolute paths (R4); QKM generator/pipeline scripts and `knowledge_map.py` are now at least referenced in §2/§4/§13 (legacy generated by `knowledge_map.py`). 
- **Evolution candidate event vs async system:** correct; the report continues to keep the result event separate from job/task/lease semantics and correctly notes the single-writer/reader-lock limits.
- **Revision / idempotency / evidence gaps:** now addresses input hash, mapping_version, target unique key, dedupe/supersession, job/attempt substrate, evidence anchors/offsets and evidence mapping-version-at-attempt-time. Remaining: pin mapping_version/input-hash derivation and select result representation (R3); record the QKM q02 error scope (R1).
- **Duplicate architecture risks:** now explicitly reconciles QKM rulebook + target contract + MIMO pipeline + legacy/QKM assets; precedence is declared; no third annotation contract; ownership aligned to QCore; Evolution journal only a temporary candidate/job store if Owner designates it. Remaining: choose exact result representation/substrate decision (R3); QKM absolute path handling (R4).
- **QCore / LML / DeepTutor boundary:** correct: QCore owns mapping/mapping versions; DeepTutor/integration read; no direct QCore DB; no QCore writes; LML/student evidence is a separate slice; Mastery not rebuilt; no second learning store. The report now includes this, resolving M3.
- **Minimum proposal truly minimal?** Yes, substantially: M1 is reconciliation (no new platform contract), M2 adopts QKM validators/anchors + target identity, M3 is a serialized wrapper with explicit job/attempt model and bounded pilot, M4 is revision/status/evidence read. No new DB/queue/graph/UI/model training. Remaining Owner decisions (QKM model policy, job/result substrate ownership, primary limit, QKM validation reconciliation) are correctly elevated rather than hidden. The first review's "not minimal/duplicate" concern is resolved for the assessment stage; implementation remains unauthorized.

## 6. Conclusion

**PASS WITH DOCUMENTED LIMITATIONS** for the revised assessment, with the QKM-0.2 validation error scope (R1) recorded for the Owner and the minor corrections R2–R6 applied. The assessment now provides a usable reuse-first convergence basis for the Owner's contract/ownership/job-substrate decisions; it does not authorize implementation, QKM asset acceptance, OI-029 closure, full mapping/backfill, production deployment or cutover.

Evidence references: revised report §1–§13; `Knowledge Intelligence/Question Mapping/{README.md,rulebooks/QKM-RULEBOOK-0.2.md,v0.2/*,v0.3/*}`, `Knowledge Intelligence/knowledge_intelligence/validation.py:225-344`, `manifests/asset_index.json`; `docs/quality/AITUTORS-QCORE-DEEPTUTOR-KNOWLEDGE-CONTRACT-01.md` / `...CONTRACT-V1.json` / `...CORE-V1.md`; `DeepTutor/deeptutor/runtime/coordination/`; `DeepTutor/deeptutor/services/task_board.py`; `Knowledge Intelligence/Knowledge Canonical/knowledge_canonical/{evolution.py,api.py,query.py,contracts.py}`; QCore live DB queries; `oi029-runtime-evolution/evidence/` and `oi029-annotation-async-assessment/OI029_ANNOTATION_ASYNC_MAPPING_GAP_ASSESSMENT.v1.md` / `MIMO_INDEPENDENT_REVIEW.md`.
