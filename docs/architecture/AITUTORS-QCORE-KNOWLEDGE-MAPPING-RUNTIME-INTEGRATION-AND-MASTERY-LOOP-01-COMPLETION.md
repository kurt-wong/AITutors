# AITUTORS — QCore Knowledge Mapping, Runtime Integration & Mastery Loop

- Task: `AITUTORS-QCORE-KNOWLEDGE-MAPPING-RUNTIME-INTEGRATION-AND-MASTERY-LOOP-01`
- Date: 2026-12-25
- Executor: DSH; independent reviewer: MIMO; Owner: User
- Baseline: C-09 `d83e98631661c21817bb39fe88f50a32b427bd13` / DeepTutor `7b550074ec6d2035588ed222ed0d358a1b058b68` / Preprocessing `a87f38e57199334ea9b6b9141f1c26d7126e76a5`
- Worktrees: `.workspaces/oi029-runtime-evolution/worktrees/{root,deeptutor,preprocessing}` (existing OI-029 Stage A–G changes retained; no commit/push/merge/reset/clean/stash)
- **Final status: `PARTIAL — BLOCKED`** — full current-corpus mapping was not executed; only a MIMO-only pilot was executed. The remaining 228,484 published questions are explicitly listed as pending.

## A. Baseline and worktree state

- All three worktrees remain at the C-09 baseline HEADs above; all code changes are uncommitted.
- Existing OI-029 Stage A–G work was retained, not recreated:
  - Root: KFC evolution/read API, QCore knowledge endpoint/D3.
  - DeepTutor: cross-book readers, global request_id, H1 state-book review, C-09 bridge.
- This task added:
  - `Question Core/runs/qcore_knowledge_mapping_mimo_01/mimo_mapping_pipeline.py`
  - `Question Core/tests/test_mimo_mapping_pipeline.py`
  - mapping artifacts under `.workspaces/oi029-runtime-evolution/evidence/mapping-pilot/`
  - full inventory/pending artifacts under `.../evidence/mapping-inventory/`
  - this report.
- No production writes, deployment, NAS or Windows changes.

## B. Current QCore inventory (actual, not historical assumption)

Read-only query of the live database used by the current Windows QCore Student API (`qcore_six_subject_accept_01`):

| Metric | Actual current value |
|---|---:|
| Questions | 228,506 |
| Revisions | 246,164 |
| Instances | 228,506 |
| Latest publication state | published 228,492 / unpublished 14 |
| Eligibility for student mapping pilot | publication = published |
| Published grade distribution | g10 228,317 / other 175 (sum 228,492) |
| Published subject distribution (g10) | 数学 45,004; 化学 39,262; 物理 24,990; 历史 21,964; 生物 20,862; 地理 20,341; 英语 19,919; 语文 18,409; 政治 17,333; elective labels 选择性必修第3册 220 / 必修第2册 13 |
| Revisions per question | 1: 213,135; 2: 13,736; 3: 1,117; 4: 386; 5: 130; 6: 2 |
| Existing legacy lexical mappings | 169 rows, 162 mapped questions, 7 no_match, 283 unique nodes, 439 refs |

Important correction to the prior working assumption: the current published corpus is ~228.5k and is overwhelmingly Grade 10, not a small sample. Historical and current totals happen to be close, but the authoritative denominator for this task is the current published set **228,492** (228,506 questions minus 14 latest-unpublished). All 162 legacy-mapped questions are currently published.

## C. MIMO API verification (hard constraint)

- Provider connection found in `DeepTutor/data/user/settings/model_catalog.json`: provider `xiaomi_mimo`, display name `Xiaomi MIMO`, key present (not printed), base URL empty → existing default `https://api.xiaomimimo.com/v1`.
- Actual non-production probe (`mimo-api-check.txt`): HTTP 200, returned model **`mimo-v2.6-flash`**, usage reported. A previous project file (`Question Core/runs/jojo_practice_import/direct_judge.py`) independently uses `mimo-v2.6-flash`; no model/endpoint was invented.
- Pipeline provider boundary: `MimoOnlyClient` only accepts `xiaomi_mimo`; any other provider raises; there is no DeepSeek import/endpoint or fallback branch. On MIMO failure, the item is recorded as failed and execution does not switch providers. Source boundary test: `tests/test_mimo_mapping_pipeline.py`.
- Pilot runtime: 8 MIMO requests, 0 retries, 30,352 tokens (22,287 prompt + 8,065 completion), provider/model recorded on every mapping record.
- Cost: not fabricated; the provider returned token usage but no billing amount.

## D. Mapping results (pilot only)

Full-current-corpus mapping is **not** complete. Executed: 8 published questions that already had legacy lexical maps (pilot selection only). Results:

| Metric | Value |
|---|---:|
| Eligible current published questions | 228,492 |
| Subject-resolved published questions | 228,259 (politics maps to Foundation subject 思想政治) |
| Blocked subject-label published questions | 233 (选择性必修第3册 220 / 必修第2册 13; not silently processed) |
| MIMO-attempted questions | 8 |
| MIMO-mapped questions | 4 |
| MIMO candidate mapping records | 12 |
| Fields: primary / secondary / contextual | 4 / 7 / 1 |
| MIMO failed questions | 2 (malformed/no JSON) |
| MIMO unmapped questions | 2 (no-match; one ambiguity/coverage reason) |
| Candidate state | all 12 `CANDIDATE` |
| Reviewed state | 0 |
| Full pending | **228,484** = 228,251 processable + 233 blocked_subject_unresolved |
| MIMO candidate records in pilot | 12 (see contract caveat below) |

The 12 mappings all carry `question_id`, `revision_id`, `knowledge_node_id`, mapping type, confidence, evidence quote, reasoning summary, source provenance, provider `xiaomi_mimo`, model `mimo-v2.6-flash`, prompt version and algorithm version. No mapping was written to QCore production. No candidate was promoted to reviewed.

Contract correction after MIMO review: the final validator now requires **exactly one primary mapping per mapped question**. The 8-question pilot was generated before that rule was added and includes 2 questions with 0 primary and 2 with 2 primary; those 12 pilot rows are protocol evidence only, not valid production candidates under the final contract. The pilot is not a coverage sample and must not be used as final mappings.

Pilot artifacts: `.workspaces/oi029-runtime-evolution/evidence/mapping-pilot/{candidate_mappings.jsonl,failed_items.jsonl,execution_manifest.json}`.

### Why full-corpus mapping is blocked

The MIMO-only semantic requirement means each eligible question needs a MIMO adjudication (or an approved batch protocol). The current corpus has 228,492 published questions; the executed pilot used 8 requests and 30k tokens for 8 questions. A full run would require a separately approved MIMO throughput/cost budget and a long-running batch; the provided task gives no budget amount and no authorization to substitute DeepSeek. The pipeline is resumable/checkpointed and the full pending set is explicitly saved; no provider fallback was attempted.

- Full pending file: `.workspaces/oi029-runtime-evolution/evidence/mapping-inventory/unprocessed_questions.jsonl` (228,484 rows; 228,251 `PENDING_MIMO` + 233 `BLOCKED_SUBJECT_UNRESOLVED`; each has question/revision/subject/reason).
- Inventory: `.../mapping-inventory/inventory.json`.
- Existing 162 legacy lexical mappings are **not** MIMO mappings and are not counted as completed MIMO coverage; they remain available as legacy candidate artifacts.

## E. Mapping contract implementation

- Revision-aware: `question_id + revision_id`; no revision inheritance.
- Mapping state: `UNMAPPED`, `CANDIDATE`, `FAILED` recorded; reviewed fields null; no automatic `REVIEWED`.
- Multiple nodes supported; primary/secondary/contextual types; confidence; evidence quote; reasoning summary; source provenance; provider/model/prompt/algorithm version.
- Candidate retrieval: deterministic lexical names/aliases only, then MIMO semantic adjudication; retrieved candidates are not treated as final. Source label `政治` is mapped to Foundation subject `思想政治`; the 233 elective labels are explicitly blocked, not silently skipped.
- Validation: MIMO node IDs must be inside the bounded candidate set; mapping type/confidence/evidence required; duplicate node IDs rejected; no arbitrary DB fields.
- Checkpoint/resume: output records are read at startup; existing `(question_id, revision_id)` records are skipped; budget-request stop; failures recorded in failed queue. The pipeline now supports `--offset`; resume requires increasing `--offset` (or a corpus-sized limit) because SQL fetch happens before done filtering. This is documented rather than claimed as automatic cursor resume.
- Current gap: no formal reviewed-state policy was approved; all valid outputs remain candidates. Full-corpus mapping is not executed. The pilot did not run on a representative random sample; it selected 8 legacy-mapped questions for protocol validation only.

## F. Runtime API / DeepTutor integration (inherited and remaining)

From the prior OI-029 Stage A–G work (still uncommitted):

- KFC evolution overlay and read API exist; `api.py` has health/stats/events/node/contents/question-mapping-candidate endpoints.
- DeepTutor has `KnowledgePoint.qcore_node_ids`, `knowledge_bridge.py`, QCore node question lookup, optional Mastery evidence.
- D1/M3 cross-book readers, H1 state-book review, M6 global request idempotency, D3 publication-filtered total are implemented and tested.

Still not completed for this task:

- Knowledge Foundation read API lacks the required relations endpoint and service-to-service authentication; it is not deployed.
- DeepTutor does not yet consume the Knowledge Foundation API in production; its current question bridge still consumes QCore API mappings (169 legacy).
- No new MIMO mapping artifact was wired into QCore/DeepTutor; the 12 pilot records are candidate artifacts only.
- No frontend integration was added.

## G. Real Mastery → QCore → Practice → Evidence E2E

The existing isolated real-data E2E was rerun on the C-09 baseline + current Stage A–G code (`evidence/e2e-isolated.txt`, script `evidence/e2e_isolated.py`):

- real Mastery path `topic_ea...` and real KP `..._m1_kp0`;
- real QCore node `kfch2:化学:3a74542918c0b4d8` + one Evolution candidate node;
- 3 real QCore questions fetched via running QCore Student API;
- one wrong answer recorded, then a review through the cross-book H1 path;
- readers: 2 records, 2 attempts, 2 evidence, 1 error; review_count=2; mastery 0.0;
- same `request_id` replay across a second book: idempotent, second book 0 attempts;
- production LearningStore unchanged; baseline 7,230 unchanged.

Important limitation: this E2E used the **existing legacy lexical mapping** for the QCore node, not one of the 12 new MIMO candidate mappings. Because the MIMO mapping corpus is only a pilot, the end-to-end MIMO mapping → Mastery learning loop is **not** verified. The student loop itself is verified; the MIMO mapping integration remains partial.

## H. Tests

| Test | Result |
|---|---|
| MIMO mapping pipeline unit tests (provider boundary, candidate set, validation, politics mapping/primary cardinality, source no-DeepSeek) | 5 passed |
| D1/D2/OI-029/bridge/practice regression | 36 passed |
| QCore D3 / Student API / knowledge map | 20 passed |
| Evolution + API | 11 passed |
| Existing KFC canonical/contracts | 29 passed |
| Real-data isolated E2E | passed |

Full-corpus mapping is not tested because it was not executed; unprocessed items are listed.

## I. Independent review

MIMO review of the prior Stage A–G code: first FAIL (H1/H2) → fixes → final `PASS WITH DOCUMENTED LIMITATIONS`. For this task's new MIMO-only mapping work, MIMO's first review FAILed on subject-resolution/pending accounting (17,566 rows at risk, all 17,333 politics + 233 elective labels) and report arithmetic; after fixes (politics→思想政治, 233 blocked rows recorded, report/inventory regenerated, primary-cardinality validator, `--offset`), MIMO's final review returned **PASS WITH DOCUMENTED LIMITATIONS**. MIMO confirmed that the full mapping is honestly **PARTIAL — BLOCKED**; remaining findings (full-corpus budget, API auth/relations/DeepTutor consumption, pilot records protocol-only, E2E not using MIMO mapping, minor offset duplicate behavior) are documented. DSH does not self-approve.

## J. Final status and blockers

**`PARTIAL — BLOCKED`.**

Blocked scope:

1. Full current-corpus MIMO mapping (228,492 published; only 8 attempted; 228,484 pending = 228,251 processable + 233 subject-blocked) — requires an approved MIMO budget/long-running batch; no DeepSeek fallback allowed.
2. Mapping artifacts are candidate-only; no reviewed mapping authority or production integration was authorized.
3. Foundation API auth/relations/deployment and DeepTutor consumption remain incomplete.
4. MIMO mapping → Mastery learning loop E2E is not verified; the existing E2E used legacy mappings.

No commit, push, production DB write, deployment, NAS change or Windows 8668 change was performed.
