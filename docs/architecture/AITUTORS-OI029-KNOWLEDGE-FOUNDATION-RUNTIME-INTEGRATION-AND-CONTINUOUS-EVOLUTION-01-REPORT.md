# AITUTORS — OI-029 Knowledge Foundation Runtime Integration and Continuous Evolution (Stage A–G)

- Task: `AITUTORS-OI029-KNOWLEDGE-FOUNDATION-RUNTIME-INTEGRATION-AND-CONTINUOUS-EVOLUTION-01`
- Date: 2026-12-25
- Development baseline (C-09, ACCEPTED WITH DOCUMENTED LIMITATIONS):
  - Root `d83e98631661c21817bb39fe88f50a32b427bd13`
  - DeepTutor `7b550074ec6d2035588ed222ed0d358a1b058b68`
  - Preprocessing `a87f38e57199334ea9b6b9141f1c26d7126e76a5`
- Isolated worktrees: `.workspaces/oi029-runtime-evolution/worktrees/{root,deeptutor,preprocessing}`
- Git: **no commit, no push, no merge, no reset/clean/stash**; changes are uncommitted in the isolated worktrees.
- Production/NAS: read-only only; NAS C-02 and historical production were not updated; Windows 8668 and formal LearningStore/QCore were not written.
- DSH recommendation: **ACCEPTED WITH DOCUMENTED LIMITATIONS** for this bounded implementation; **OI-029 remains OPEN** (owner decision).

## 1. Historical asset audit (Stage A)

### 1.1 Knowledge Foundation — real scale

`Preprocessing/knowledge_foundation/v0.1_usable/`:

| Asset | Verified count |
|---|---:|
| Knowledge nodes | **7,230** |
| Knowledge contents | 12,744 |
| Semantic relations | 5,056 |
| Quarantine records | 3,210 |
| Subjects | 9 |
| Domains | 53 |

Node subjects: biology 754, chemistry 714, Chinese 656, English 456, geography 723, history 1,378, mathematics 678, physics 841, politics 1,030. Node status: candidate 7,199, uncertain 30, unresolved 1. MIMO closure report: PASS; baseline is not all expert-confirmed facts.

`Knowledge Intelligence/Knowledge Canonical` (KFC-0.1) is a read-only normalization/query layer over the same baseline (7,230 canonical nodes, 5,056 relations; 169 QCore mapping rows resolve 283/283 nodes). It has stable IDs, source back-pointers, relation evidence/direction rules and content/learning-evidence contracts.

### 1.2 QCore mapping — what 169/283 means

- `Question Core/data/knowledge_map/question_knowledge_v1.jsonl`: 169 rows, 162 mapped, 7 no_match, 439 references, 283 unique nodes.
- It is a **question-mapping coverage artifact**, not the knowledge-node total. The knowledge node total is 7,230.
- The map is lexical (`knowledge_map.py`), generated from the historical 169-question acceptance set; it covers only a subset of the Foundation.

### 1.3 Runtime assets

- QCore: Student API detail exposes `knowledge_mappings`; C-09 added `GET /student/knowledge/{node_id}/questions`; D3 fixes total to the publication-filtered result.
- DeepTutor: `KnowledgePoint.qcore_node_ids`, `knowledge_bridge.py`, explicit link API, QCore-question endpoint, optional Mastery-target evidence in `QcLearningStore`; this already supports many-to-many links and unmapped KPs.
- LML: native TopicSource/TopicMaterials/native read/citation; current LML data 159 materials / 12,973 units / 19,225 chunks; 3 teaching-material Mastery paths (21/36/39 KPs; 26 sources; 0 evidence), 96 topic KPs overall.
- Existing `student-papers` path: 1,821 attempts / 1,870 evidence; `knowledge_point_id` empty.

### 1.4 Capability disposition

| Capability | Disposition |
|---|---|
| 7,230-node Foundation, contents/relations, 9 subjects | **EXISTS / REUSE** |
| KFC read-only canonical layer | **EXISTS / REUSE** |
| QCore question mapping (169 rows) | **EXISTS, coverage insufficient** |
| LML native source/citation + Mastery KP | **EXISTS / REUSE** |
| C-09 explicit link, bridge, QCore question endpoint | **EXISTS / EXTENDED** |
| Cross-book readers (M3) | **DEFECT; FIXED in this task** |
| Global request_id (M6) | **DEFECT; FIXED in this task** |
| QCore endpoint total consistency (D3) | **DEFECT; FIXED in this task** |
| Knowledge Evolution append-only overlay + read API | **NEW, bounded implementation** |
| Full 228k question mapping/backfill | **NOT IMPLEMENTED; Owner decision** |
| Automatic LML material-to-node extraction | **NOT IMPLEMENTED; candidate ingestion API only** |
| Deployed Knowledge Foundation runtime API / DeepTutor consumption | **API implemented; deployment/consumer wiring not authorized** |
| Frontend link-management UI | **NOT IMPLEMENTED** |

No existing Knowledge Foundation, LML, QCore or Mastery system was rebuilt.

## 2. QCore full coverage analysis (Stage B)

Read-only against current Windows `qcore_six_subject_accept_01`:

| Metric | Value |
|---|---:|
| QCore Questions | 228,506 |
| QCore Revisions | 246,164 |
| Mapped questions (valid mapping in current DB) | 162 |
| Unmapped questions | 228,344 |
| Mapping coverage | 0.0709% |
| Map rows / no_match | 169 / 7 |
| Node references / unique mapped nodes | 439 / 283 |
| Mapped nodes in Foundation | 283 / 7,230 |
| Isolated nodes (by current 169 map) | 6,947 |
| Mapped-node status | 283 candidate |
| Avg mappings per mapped question | 2.71 |
| Questions per mapped node | min 1 / max 12 |
| Cross-subject mapped questions | 0 |

Top mapped nodes include English `one` (12 questions), chemistry nodes (9/8/7), and physics `牛顿第二定律` (5). All 283 mapped nodes are `candidate`; no confirmed node is asserted. The map's question IDs are all present in current DB (0 missing). Detailed JSON evidence: `.workspaces/oi029-runtime-evolution/evidence/qcore-coverage.txt`.

Mapping quality conclusion: the current lexical map is a **bounded candidate artifact**, not a full or certified mapping. Extending to current questions needs semantic candidate generation (existing `knowledge_map.py` + LLM/structured validation), explicit candidate status, and a separate reviewed backfill; this task did not write any mappings to production.

## 3. Mastery ↔ Knowledge Foundation integration (Stage C)

The existing C-09 mechanism is retained, not redesigned:

- Mastery KP retains local `topic_..._mN_kpX` IDs and may link zero/one/many `qcore_node_ids`.
- One Foundation/QCore node may be shared by multiple KPs.
- Unmapped KPs remain valid; no forced identity merge.
- `knowledge_bridge.py` resolves explicit links and asks QCore API for questions; DeepTutor never opens the QCore DB.
- New Evolution candidates can be linked by their `kfch2:evo:...` ID without replacing local IDs or rebuilding the Mastery Path; the E2E used a candidate node with no QCore questions yet (0 questions for that node) while the existing node returned 3 real questions.
- New nodes/content/relations do not auto-update Mastery; links are expanded only through the explicit link contract.

Gap still open: DeepTutor does not yet consume the new Knowledge Foundation read API in production; full Foundation nodes not in the 169-question map cannot yield QCore questions until mapping coverage grows.

## 4. M3 / M6 / D3 defects (Stage D)

### D1 — M3 cross-book readers (fixed)

`QcLearningStore` now reads QCore records across all compatible LearningStore books for:

- `records()`, `attempts()`, `evidence()`, `errors()`
- `state()` / `repetition_state()`
- therefore QCore practice history, mastery summary, recommendations and review state.

Reads dedupe by `request_id` (or stable fallback) and select the most advanced SRS state; no second record store and no copying of attempts was introduced. Existing `qcore-practice` behavior remains the default. Evidence: `test_d1_cross_book_readers_see_linked_attempts`; E2E readers returned 1 record/attempt/evidence/error and review state.

Review-write consistency (MIMO H1): `record_submission` now selects the book that owns the current repetition state and performs its version check/write there, instead of always writing `qcore-practice`. A linked Mastery attempt with `review_count=1` can therefore be reviewed with the version returned by `state()` without a 409; the regression is covered by `test_d1_cross_book_review_uses_state_book_version`.

### D2 — M6 global request_id (fixed)

Writers (`record_submission`, `record_graded_submission`, `record_ungraded_submission`) now check the same `request_id` in other books inside the serialized LearningStore transaction:

- same logical request + same identity → idempotent replay, no second attempt;
- same request + different identity → `RequestIdentityConflict`;
- SQLite's per-database write lock serializes the cross-book check/write path; no new table or second recording system.
- Existing historical data is compatible; no migration/deletion.

Evidence: `test_d2_request_id_is_global_across_books`, `test_d2_concurrent_cross_book_replay_stays_single` (2 concurrent books → exactly 1 attempt), and the D1 review regression; 36 tests passed in the D1/D2/OI-029 regression run.

### D3 — QCore `total` publication consistency (fixed)

`GET /student/knowledge/{node_id}/questions` now computes total and page from the same publication-filtered `build_student_list` result; unpublished mapped IDs are not counted and no unpublished question is returned. Tests: QCore knowledge/Student API/knowledge-map 20 passed.

## 5. Knowledge Foundation continuous evolution (Stage E)

New module: `Knowledge Intelligence/Knowledge Canonical/knowledge_canonical/evolution.py`.

Architecture: the V0.1-usable baseline remains immutable; an **append-only candidate evolution journal** records observations and decisions. The effective read view is baseline + active events. It is not a second graph and not a replacement authoritative node store.

Implemented operations:

- create candidate node from a new material observation (`local_key + source` deterministic ID; status `candidate`; source/provenance retained);
- add content to an existing baseline/overlay node without overwriting;
- add a typed relation with evidence level; `prerequisite` requires `source_evidence`;
- explicit status change with actor + evidence; new nodes never auto-confirm;
- explicit merge (old ID preserved as `merged_into`; no deletion) and split (new children, parent retained);
- question mapping candidate keyed by `(question_id, revision_id)`; a new revision does not inherit old candidates;
- append-only rollback with dependency safety (a created node with active dependents cannot be rolled back; no history erasure);
- version ID (`kevo-...`), event sequence, incremental `list_events(after_seq=...)` and stats over baseline + overlay.

Minimal read runtime interface: `knowledge_canonical/api.py` exposes `GET /health`, `/knowledge/v1/evolution/stats`, `/knowledge/v1/evolution/events`, `/knowledge/v1/nodes/{id}`, `/knowledge/v1/nodes/{id}/contents`, `/knowledge/v1/question-mappings/{qid}/{rev}`. Writes stay in the service layer (ingestion/review jobs), not an unauthenticated HTTP surface. It is not deployed or wired to DeepTutor in this task.

MIMO H2 hardening: the store refreshes from the journal on reads; append uses a file lock + reload so another instance/process sees new events and `after_seq` remains a valid incremental cursor; no read-only API startup directory is created. Its `stats()` now computes the actual baseline manifest hash and reports `baseline_manifest_unchanged` from that comparison (not from the stored field). Separate-instance/event-cursor and multi-instance append tests were added.

Tests: 10 evolution tests + 1 API test passed; existing KFC tests 29 passed. Evidence: `evolution-tests-final.txt`, `kfc-existing-pytest.txt`.

Additional safety fixes from the MIMO review: node split/merge rollback dependency checks now cover affected children/endpoints; duplicate split local keys and already-merged merge endpoints are rejected; relation/content/mapping IDs canonicalize dict key order. Rollback remains append-only and node IDs remain stable.

Limitations (also documented for MIMO):

- **Single-writer/serialized-job assumption:** validation and rollback dependency checks happen before the journal append lock; file locking protects append/sequence allocation, not the entire read-validate-write operation. Concurrent conflicting multi-instance evolution writers are not yet supported; use one serialized ingestion/review job per evolution root.
- Readers do not take the journal lock; a concurrent writer could expose a partial trailing line. This is acceptable only under the same single-writer assumption.
- Material ingestion still needs a reviewed extractor to produce candidate observations; no automatic merge/confirmation; no full incremental rebuild of the legacy Preprocessing builder; overlay is not yet a deployed service.
- The read API has no auth and no relations endpoint; it must sit behind the gateway; it is not deployed or consumed by DeepTutor yet.

## 6. Full learning loop E2E (Stage F)

Read-only real data + isolated temp LearningStore, evidence `e2e-isolated.txt`:

- real Mastery path `topic_ea408eebec894c19887bd7d43430aa43`, real KP `..._m1_kp0`;
- linked to real QCore node `kfch2:化学:3a74542918c0b4d8` and a new Evolution candidate `kfch2:evo:...` (candidate status; baseline still 7,230);
- 3 real QCore questions fetched through the running QCore Student API (detail reads);
- one synthetic student incorrect answer recorded into a temp copy of the Mastery path, then the same attempt reviewed with the cross-book state version (H1 path);
- readers saw 2 records, 2 attempts, 2 evidence, 1 error, review_count=2, mastery=0.0; the review succeeded with version 2;
- replay of the same request into a second book was idempotent (`existing_book` = original), and the second book received 0 attempts;
- no production LearningStore/QCore writes; test did not mutate the 7,230 baseline.

The E2E did not call a live Knowledge Foundation API or the new QCore node endpoint (Windows 8811 was not restarted); those are boundary limitations.

The final E2E was rerun after the final code edits (`e2e-isolated.txt`, script `evidence/e2e_isolated.py`).

## 7. Tests and regression

| Area | Result |
|---|---|
| Knowledge Evolution overlay | 10 passed |
| Evolution read API | 1 passed |
| Existing KFC canonical/contracts | 29 passed |
| D1/D2 + OI-029/bridge/practice | 36 passed |
| QCore D3/Student API/knowledge map | 20 passed |
| Real-data isolated E2E | passed; evidence file |

`tests/test_qc_cross_book_consistency.py` is new; known C-09 tests continue to pass in the targeted suites. Evidence was rerun after the final evolution edit. No production writes were involved in tests.

## 8. Modified files (uncommitted)

Root worktree:
- `Knowledge Intelligence/Knowledge Canonical/knowledge_canonical/__init__.py`
- `Knowledge Intelligence/Knowledge Canonical/knowledge_canonical/evolution.py` (new)
- `Knowledge Intelligence/Knowledge Canonical/knowledge_canonical/api.py` (new)
- `Knowledge Intelligence/Knowledge Canonical/tests/test_knowledge_evolution.py` (new)
- `Knowledge Intelligence/Knowledge Canonical/tests/test_knowledge_evolution_api.py` (new)
- `Question Core/strict_adapter/student_api.py`
- `Question Core/tests/test_student_knowledge_questions.py`
- this report.

DeepTutor worktree:
- `deeptutor/services/practice/qc_learning.py`
- `tests/test_qc_cross_book_consistency.py` (new)

Preprocessing: no code changes in this task (C-09 baseline reused).

## 9. Protection / Git

- No commit, push, merge, reset, clean, stash or branch changes.
- No Windows 8668, formal QCore/LearningStore, NAS C-02, NAS historical production or volume changes.
- QCore database was queried read-only for coverage; no QCore/Question/Revision/instance/state mutation.
- No secrets recorded; no production data copied.

## 10. Remaining gaps / next owner decisions

1. Full mapping of 228,506 current questions to 7,230 nodes (candidate generation, LLM/structured review, confidence policy, incremental backfill).
2. Owner-approved runtime deployment of the Knowledge Foundation API and DeepTutor consumer; current API is code/test-only. D3 currently resolves all mapped qids per request (max 12 per node today); this will need pagination/indexing when mapping coverage grows to 228k.
3. Review/approval workflow and UI for candidate nodes, status transitions, merges/splits and mapping candidates.
4. Automatic extraction from new LML materials (current Evolution accepts reviewed candidate observations, not raw material ingestion).
5. Full production consumption of Knowledge Foundation by Mastery/Practice; current QCore API remains the only question source.
6. OI-029 remains OPEN; no claim of full closure. OI-030 and production cutover remain out of scope.

## 11. Final status

**Bounded Stage A–G work complete; DSH recommendation `ACCEPTED WITH DOCUMENTED LIMITATIONS`; OI-029 remains OPEN.** The full 7,230-node knowledge asset is acknowledged; 169/283 is its QCore question-mapping coverage, not knowledge-node total. MIMO first review FAILed on H1/H2; both were fixed with tests. Final MIMO re-review verdict: **PASS WITH DOCUMENTED LIMITATIONS** (H1/H2 and Medium findings closed; single-writer/reader-lock, D3 scalability and deployment/API limits documented).
