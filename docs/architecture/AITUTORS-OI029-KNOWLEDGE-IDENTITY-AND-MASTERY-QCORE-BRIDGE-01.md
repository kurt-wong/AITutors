# OI-029 — Mastery Knowledge Point / QCore Question / Learning Evidence Bridge (C-09)

- Task: `AITUTORS-LEARNING-CONTINUITY-OI029-OI030-AND-BASELINE-SYNCHRONIZATION-01`
- Date: 2026-12-25
- Status: **PARTIALLY_VERIFIED / OI-029 remains OPEN** — mechanism implemented and bounded real sample passed; production mapping/backfill is intentionally not executed.
- Decision authority: Owner.

## 1. Identity contract

The existing identity spaces remain unchanged:

| Object | Identity | Owner | Rule |
|---|---|---|---|
| LML material/unit/chunk | `material_id` / `unit_id` / `chunk_id` | LML | teaching source, never copied to QCore |
| Mastery Path | `topic_...` | DeepTutor LearningStore | learning organization |
| Mastery Knowledge Point | `topic_..._mN_kpX` | DeepTutor LearningStore | stable local objective ID; never replaced by `kfch...` |
| QCore knowledge node | `kfch...` / `kfch2...` | QCore-derived knowledge map | formal question knowledge relation |
| QCore Question/Revision | UUID | QCore | formal question source; only via QCore API |

Association contract:

- A Mastery Knowledge Point may link **zero, one or many** QCore knowledge nodes (`qcore_node_ids` on the existing KnowledgePoint state; no new knowledge master table).
- A QCore node may be linked by **many** Mastery KPs; no 1:1 assumption.
- Empty links remain valid/unmapped; no automatic keyword or LLM mapping is treated as confirmed.
- Mapping source/evidence is explicit in the C-09 path state / API and can be reviewed independently. Existing IDs and local curriculum hierarchy remain intact.

## 2. Implemented bounded bridge

### QCore-owned question lookup

- `Question Core/strict_adapter/student_api.py`: `GET /student/knowledge/{node_id}/questions` (bounded limit/offset) returns question list rows whose derived `knowledge_mappings` include the node.
- `student_api_server.py`: `make_knowledge_question_finder` builds a read-only reverse index from the existing `question_knowledge_v1.jsonl`; absent mapping yields empty results, never invented links.
- Test: `Question Core/tests/test_student_knowledge_questions.py` (2 passed); existing Student API tests (16 passed).

### DeepTutor identity + bridge

- `KnowledgePoint.qcore_node_ids` added with default empty; backward-compatible for legacy paths.
- `deeptutor/learning/knowledge_bridge.py`:
  - validates `kfch:`/`kfch2:` IDs, dedupes;
  - persists explicit links via `set_qcore_node_links` without changing objective IDs;
  - collects questions through a caller-provided QCore API fetch function.
- `PUT /api/mastery-paths/topics/{path_id}/knowledge-points/{kp_id}/qcore-links` stores explicit links.
- `GET /api/question-notebook/practice/qcore/mastery/{path_id}/questions` obtains linked nodes and calls QCore-owned `/student/knowledge/{node}/questions`.
- `QcLearningStore.record_graded_submission` / `record_ungraded_submission` accept optional target Mastery `book_id` and `mastery_knowledge_point_id`; attempts/evidence/errors use the Mastery KP ID. Attempts and evidence preserve the QCore node in `visual_context.qcore_knowledge_point_id`; `ErrorRecord` has no visual-context field and is traceable via `attempt_id`. The original `qcore-practice` path remains the default. Graded submissions recompute the existing Mastery level from graded attempts only; ungraded remains ungraded/no mastery inference.
- `POST /api/question-notebook/practice/qcore/text/submit` and paper submit accept optional paired `mastery_path_id` + `mastery_knowledge_point_id`, validated against the target LearningStore; invalid pairs fail closed.
- DeepTutor still never reads the QCore database; all question content is fetched through QCore-owned API paths.

## 3. Isolated verification

- DeepTutor OI-029 bridge tests: **9 passed** in `test_learning_knowledge_bridge.py`; related LML/practice tests **34 passed, 1 skipped** after MIMO hardening.
- QCore OI-029 tests: **2 passed**; QCore Student API tests **16 passed**; existing knowledge-map/identity tests **9 passed**.
- Bounded real-data verification (`evidence/oi029-real-e2e.txt`), using read-only Windows real data and a temp LearningStore:
  - real Mastery path `topic_ea408eebec894c19887bd7d43430aa43`, 6 modules / 21 KPs, real LML TopicSource links (8 source IDs on the selected KP);
  - explicit link `topic_ea..._m1_kp0` → `kfch2:化学:3a74542918c0b4d8`;
  - fetched 3 real QCore questions from running QCore Student API (`question_id`/`revision_id` real);
  - recorded a synthetic-student correct answer into a temp copy of the Mastery path: attempt/evidence carry the Mastery KP ID, QCore node is preserved in visual context, and Mastery level changed from absent to 0.5;
  - no production LearningStore or QCore data was written.
- The E2E used QCore API detail reads and the new bridge API; the QCore node-filter endpoint itself is covered by its unit tests, not yet by the live Windows 8811 process (which was not restarted).

## 3a. MIMO hardening (post-review)

MIMO's first C-09 review found High defects in the initial implementation; they were fixed before finalization:

- **H1 fixed:** `GET /api/question-notebook/practice/qcore/mastery/{path_id}/questions` now decodes the actual `Response` JSON from `_qcore_proxy_get` and fails with 502 on upstream non-200/invalid JSON. An HTTP route test now covers a linked path; previously only the Python bridge helper was tested.
- **H2 fixed:** mastery correctness filtering now includes only graded attempts (`correct/partial/incorrect`) in both `QcLearningStore` and `LearningService.calculate_mastery`; an ungraded attempt preceding a graded one no longer raises `TypeError`.
- **M2 fixed:** target-Mastery submission validation now requires the submitted QCore question's mapping node to intersect the Mastery KP's explicit `qcore_node_ids`; otherwise 422.
- **M4 fixed:** ungraded evidence now also carries `visual_context.qcore_knowledge_point_id`. `ErrorRecord` has no visual-context field, so error rows are traceable via `attempt_id`; they carry the Mastery KP ID, not a separate QCore node. The earlier statement that errors directly preserve the QCore node was inaccurate.

Remaining documented limitations:

- **M3:** linked QCore attempts are written to the target Mastery book, while existing QCore-practice reader routes summarize only the default `qcore-practice` book. They do not appear in the QCore practice records/summary/SRS queue until a cross-book reader is added. Mastery evidence and mastery levels are present in the target path.
- **M6:** `request_id` idempotency is scoped per target book; replay to a different target book can create a second attempt.
- QCore node endpoint `total` counts the pre-publication filtered mapped IDs, while `questions`/`count` include only published rows.
- `docs/architecture` API/router index is not regenerated for the new routes; router loading falls back.

## 4. Migration / protection

Dry-run against the current read-only Windows state:

- 3 LML-grounded topic paths, 96 Mastery KPs, 283 QCore knowledge nodes, 169 mapped QCore questions;
- 0 exact canonical-name KP matches, 44 substring candidates, 52 no-name candidates;
- current production links applied: **0**; `student-papers` 1,870 evidence/1,821 attempts remain unlinked.
- No production backfill, no automatic mapping, no deletion of existing IDs, no schema migration.

This demonstrates why automatic/substring mapping must not be treated as confirmed. A full mapping policy (scope, provenance, owner approval, coverage of 228,506 current questions, confidence treatment) is still an Owner decision.

## 5. Remaining work / why OI-029 stays open

1. Owner must approve the shared-node mapping policy and coverage scope.
2. Current 228,506 questions are not mapped; only the historical 169-question artifact exists.
3. Existing production Mastery KPs have no explicit links; `student-papers` history remains unmapped.
4. Live QCore 8811 was not restarted with the new endpoint; candidate C-02 validation must verify it after rebuild.
5. Frontend does not yet expose link management or the new practice path; API-only.

OI-029 is therefore **not closed**; the C-09 code is a reusable bridge with a bounded proof, not a claim of full production linkage.
