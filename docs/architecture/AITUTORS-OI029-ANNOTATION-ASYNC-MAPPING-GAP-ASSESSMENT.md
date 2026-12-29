# AITUTORS-OI029-ANNOTATION-CONTRACT-AND-ASYNC-MAPPING-GAP-ASSESSMENT-01

- **Task ID:** `AITUTORS-OI029-ANNOTATION-CONTRACT-AND-ASYNC-MAPPING-GAP-ASSESSMENT-01`
- **Type:** Bounded read-only assessment / reuse-first gap analysis
- **Executor:** DSH; **independent reviewer:** MIMO (separate report)
- **Date:** 2026-12-26 (revision 2 after MIMO's first review)
- **Code / DB / production / Git change:** NONE
- **Assessment basis:** read-only inspection of committed assets, OI-029 worktrees, live QCore, saved evidence, and MIMO's independent review. MIMO's first review is preserved at `MIMO_INDEPENDENT_REVIEW.md`; this revision does not claim MIMO has passed it again.

## §1 Executive Summary

**OI-029 already has substantially more reusable annotation/mapping capability than the first DSH draft recognized.** The correct convergence direction is to reuse and reconcile three existing layers, not create a new annotation platform:

1. **QKM-0.2/0.3** (`Knowledge Intelligence/Question Mapping/`): an existing rulebook, deterministic validation, anchored verbatim evidence, versioned assets, input hashes and manifests. It defines roles `primary/secondary/supporting`, statuses `rule_accepted/no_match/needs_review/invalid`, verbatim evidence, rule IDs and revision/input-hash checks. QKM-0.2 covers 169 questions; QKM-0.3 re-reviews 25 with anchored evidence and `all_anchored: true`.
2. **`qcore-dt-knowledge-contract/v1` / CORE-V1** (`docs/quality/`): the existing target integration contract. It already defines `QuestionNodeMapping` identity `(question_id, revision_id, mapping_version, node_id, role)`, immutable `mapping_version`, `parent_primary_node_id`, confidence, evidence quote, `source_run_id`, and `EvidenceMappingBinding` with mapping-version-at-attempt-time and the dedupe key `source_type + question_id + revision_id + attempt_id`; QCore owns mapping/mapping versions.
3. **Existing runtime assets:** Foundation V0.1, KFC-0.1 read/query, Evolution's append-only journal and read API, the MIMO-only mapping pipeline (and the experiment-only Qwen line), DeepTutor's Mastery `qcore_node_ids` bridge, and existing runtime/coordination/task-board mechanisms. These must be dispositioned explicitly; the first draft omitted QKM, the target contract, LML/student evidence and the runtime inventory.

**What is genuinely missing is not another contract or graph.** It is:

- one reconciled contract/asset identity and versioning policy across QKM, MIMO pipeline/numeric confidence, legacy `km-v1`, and the target contract;
- a durable mapping **job/attempt** substrate and concrete result identity/dedupe/supersession semantics;
- revision-and-status-aware read/evidence-binding implementation (target contract is design-only; KFC/Evolution are partial and not consumed by DeepTutor);
- provenance pinning and path parameterization for reusable pipeline assets;
- an LML/student-evidence convergence path (LML 159 materials / 12,973 units / 19,225 chunks; `student-papers` 1,870 evidence / 1,821 attempts with empty `knowledge_point_id`; 3 LML-grounded Mastery paths / 96 KPs; no evidence-to-node binding consumer).

**Recommended minimum slice:** adopt the QKM Rulebook and target contract as the semantic baseline; do **not** write a parallel contract. Define one versioned result identity and job/attempt model; reuse the MIMO pipeline as the production model path; reuse QKM validators/anchored evidence; implement the minimum QCore-owned mapping job/result/read path (or explicitly designate the existing Evolution journal as the temporarily owned mapping store); then add revision-aware evidence binding and DeepTutor consumption only after separate authorization. Do not introduce Redis/Kafka/Celery, a new graph/DB, UI, full backfill or model training.

**Policy issue requiring Owner decision:** QKM assets were produced with local Ollama `qwythos-9b:latest`; current production mapping policy is MIMO-only. QKM's rulebook, validators, anchored-evidence format and asset conventions are reusable; QKM model results must not be treated as production MIMO mappings or auto-promoted without an explicit Owner decision (re-generate with MIMO or authorize consumption).

## §2 Current Implementation Inventory

| Capability | Repository / path | Entry/data | Status | Evidence | Reuse disposition |
|---|---|---|---|---|---|
| Knowledge Foundation V0.1 | `Preprocessing/knowledge_foundation/v0.1_usable/` | manifest, nodes/contents/relations, domain maps | EXISTS; immutable historical baseline | manifest; 7,230 nodes/12,744 contents/5,056 relations/3,210 quarantine | **REUSE** |
| Foundation domain asset | `.../v0.1_usable/quality/*_map.json` | 53 domains; 1,121 memberships / 1,120 unique nodes (15.5%) | EXISTS but not loaded into KFC canonical nodes | Foundation FINAL_REPORT §2.4; MIMO review | **REUSE for covered nodes; mark partial/not loaded** |
| KFC-0.1 canonical read layer | `Knowledge Intelligence/Knowledge Canonical/knowledge_canonical/` | `query.py`, `api.py`, `contracts.py` | EXISTS; 29 KFC tests saved | `kfc-existing-pytest.txt` | **REUSE** |
| Knowledge Evolution overlay | same package | `evolution.py`; append-only journal | EXISTS; 11 evolution/API tests saved | `evolution-tests-final.txt` | **REUSE as audit/candidate overlay; extend only after ownership decision** |
| QKM rulebook + validators | `Knowledge Intelligence/Question Mapping/`; `Knowledge Intelligence/knowledge_intelligence/` | `rulebooks/QKM-RULEBOOK-0.2.md`; `validation.py:225-344`; `anchors.py`; `anchored.py` | EXISTS committed; QKM-0.2/0.3 assets; MIMO/Owner pending | README, manifests, validation, asset index | **REUSE Rulebook/validation/anchors; results policy decision** |
| QKM-0.2/0.3 assets | `Knowledge Intelligence/Question Mapping/v0.2/`, `v0.3/` | 169 rows (144/24/1); 25 anchored (22/2/1); 322 + refs | EXISTS; local Ollama model; QKM-0.2 validation shows evidence-quote errors and some `rule_accepted` without valid mapping; QKM-0.3 anchored re-review 25 | manifests and validation files | **REFERENCE/CANDIDATE ONLY until reconciliation** |
| QCore↔DeepTutor target contract | `docs/quality/AITUTORS-QCORE-DEEPTUTOR-KNOWLEDGE-CONTRACT-01.md`; `...CONTRACT-V1.json`; `...CORE-V1.md` | `qcore-dt-knowledge-contract/v1` | DEFINED, **design_only / target architecture**, not schema implementation | contract §§4-5, 9; CORE-V1 | **BASELINE CONTRACT; align, do not re-specify** |
| Legacy mapping artifact | `Question Core/data/knowledge_map/question_knowledge_v1.jsonl` | 169 rows; 162 mapped/7 no_match; 439 refs/283 nodes; roles 162/144/133 | EXISTS; lexical; question-level; generated by `knowledge_map.py` | current file/DB verification | **LEGACY INPUT; not authoritative revision mapping** |
| MIMO-only pipeline | `Question Core/runs/qcore_knowledge_mapping_mimo_01/mimo_mapping_pipeline.py` | CLI, `MimoOnlyClient`, retrieval, prompt, validation, JSONL | EXISTS in OI-029 worktree; **gitignored under runs/**; final pipeline test evidence timing issue | pipeline + saved evidence | **REUSE as engine after provenance/path work** |
| QCore read API | `Question Core/strict_adapter/{student_api.py,student_api_server.py}` | knowledge detail, node endpoint, legacy JSONL reader | EXISTS in worktree; question-level; node endpoint D3 | code/tests | **REUSE; need revision/status read path** |
| DeepTutor Mastery bridge | `DeepTutor/deeptutor/learning/knowledge_bridge.py`; `models.py`; `practice.py` | `qcore_node_ids`, explicit links, QCore node questions | EXISTS; isolated tests; not live KFC consumer | code/tests; Stage C/F | **REUSE** |
| LML / student evidence | LML DB; DeepTutor LearningStore/QcLearningStore | 159/12,973/19,225; `student-papers` 1,870/1,821; 3 Mastery paths/96 KPs | EXISTS; evidence→node/mapping-version binding not implemented | OI-029 report; MIMO review; LML read-only query | **ASSESS as separate minimum slice; no new learning store** |
| DeepTutor runtime coordination | `deeptutor/runtime/coordination/` | `RuntimeCoordinator`, `TurnLease`, `LeaderLease`, fencing, Redis/memory, commands | EXISTS for turns/background/leader | `types.py`, `protocol.py`, `settings.py`, `redis.py` | **NOT a mapping job queue; do not force-reuse; explicit non-reuse rationale** |
| DeepTutor task board | `deeptutor/services/task_board.py` | SQLite `TaskBoardStore` UI cards | EXISTS for user task-board UI | code | **NOT a backend job/attempt ledger** |
| Mapping job/attempt layer | none located for QCore/Knowledge mapping | no durable job id, lease, attempt ledger, revision trigger | **MISSING** | code search; Evolution only result events | **BUILD MINIMUM (and define substrate)** |
| DeepTutor feature workers/schedulers | `grading_worker`, `async_task`, web-source/cron/indexing services | service-local background workers | EXISTS but service-specific | code search; MIMO review | **NOT reused without a concrete boundary/lease justification** |

## §3 Knowledge Foundation / KFC / Evolution / QKM / Target Contract Assessment

### 3.1 Foundation and KFC

Verified baseline: **7,230 nodes**, **12,744 contents**, **5,056 relations**, **3,210 quarantine**; statuses candidate 7,199 / uncertain 30 / unresolved 1 / confirmed 0; 9 subjects; 53 domains (1,121 memberships / 1,120 nodes, 15.5%), **not loaded into KFC `canonical_nodes.jsonl`**. KFC nodes have `curriculum_path`/`chapter_name` but no `domain` field. The Node Context must therefore either load the existing domain map for covered nodes or mark domain partial; it must not invent domains.

KFC fields available through `get_node`: node id/name/aliases/subject, node_type/object_category, curriculum path/chapter, parent/structure, status, semantic_status, confidence, source_version, source_refs, baseline manifest SHA, definition_source, definition (`description`), scope, original type/record hash. **Missing at KFC-node level:** explicit `exclusion_scope`; node `domain` (asset exists); contract version. `get_node` succeeds for definition/scope; no exclusion scope should be fabricated.

KFC capabilities: relations/children/parents/relation evidence/sources/contents/name resolution; legacy `question_nodes` (question-level, revision mismatch rejected); `learning_evidence_scope` only checks mapping availability and returns a policy string (it does **not** inspect or enforce an ungraded student result); material/learning binding validators are not persisted.

### 3.2 Evolution boundary

Evolution's `question_mapping_candidate` is a **result candidate event**, not a job system: qid/rev key, non-empty node_ids, hardcoded candidate status, generic source/actor, dedupe on node_ids+source, new revision does not inherit, single-writer/reader-lock limitations. It has no role/evidence/confidence/input hash/versions, no status vocabulary other than candidate, no job/attempt/lease, no task query. Its API is read-only and undeployed, without auth or relations endpoint. This distinction remains correct and must be stated separately from QKM/target-contract completeness.

### 3.3 QKM (must be part of the baseline)

QKM-0.2 is a committed mapping rulebook and dataset for the 169 published questions:

- Rulebook QKM-1..QKM-10: explicit qid/rev, current published revision, input snapshot SHA-256, roles `primary/secondary/supporting`, exclusion rules, `no_match`/`needs_review`, verbatim `evidence_quote`, `reason`, `rule_ids`, `confidence_level` high/medium/low, output with `input_sha256` and status, program validation, QCore boundary.
- QKM-0.2 manifest: 169 inputs, 144 `rule_accepted`, 24 `needs_review`, 1 `no_match`, 322 refs, roles 129/115/78, model `qwythos-9b:latest` (Ollama), prompt QKMP-0.2; input/output/rulebook hashes.
- QKM-0.3: 25 anchored-evidence re-review rows (22/2/1), `all_anchored: true`, evidence anchors/offsets and `evidence_verified`.
- Deterministic validation `validate_mappings` checks revision/input hash/candidate/subject/roles/evidence quote in text/role order/primary count and downgrades low confidence/abstain. Anchors/offset checks are implemented.
- **Important observed limitation:** the checked `v0.2/validation.json` has **167 errors** — 132 `evidence quote not in question text`, 24 `rule_accepted without valid mapping`, 11 `unknown/candidate-miss node` — despite the manifest's `validation_status: passed` / `ok: true`. In final results, **62 of 144 `rule_accepted` qids are error-affected** (57 quote errors, 7 unknown-node; overlap); the 24 invalid-mapping rows ended as `needs_review`. QKM-0.3's 25-row anchored re-review covers **24/24** `needs_review` error qids and **0/62** error-affected `rule_accepted` qids; its 22 accepted rows are `evidence_verified: true`. Do not treat every `rule_accepted` as verified or production-ready; the asset needs reconciliation and its own MIMO/Owner review is pending.
- QKM model is local Ollama, not MIMO; under the current MIMO-only production policy, QKM rulebook/validator/anchors are reusable, but QKM model outputs are reference/experimental unless Owner decides otherwise or MIMO regenerates them.

**Decision required:** reconcile QKM Rulebook + target `QuestionNodeMapping` + MIMO pipeline schema into one versioned contract. Do not create a third "Annotation Contract v1" with silently different roles/statuses. Specifically decide: primary limit (QKM allows up to 2 with justification; MIMO pipeline enforces exactly 1), role mapping (`contextual` pipeline vs `supporting` QKM/target), numeric confidence vs QKM confidence levels, and whether QKM assets are consumed or regenerated under MIMO.

### 3.4 Target contract and ownership

`qcore-dt-knowledge-contract/v1` is **TARGET ARCHITECTURE / NOT FOR IMPLEMENTATION**; CORE-V1 says contract defined, no schema implementation. It already defines:

- `QuestionNodeMapping`: qid, rev, `mapping_version`, node_id, role primary/secondary/supporting, `parent_primary_node_id` (secondary), confidence, exact evidence_quote, `source_run_id`, created_at; unique `(qid, rev, mapping_version, node_id, role)`; immutable mapping_version; new mapping = new version.
- `EvidenceMappingBinding`: evidence id, qid, rev, mapping_version active at attempt/review time; old evidence keeps old version; no mapping => null; binding derived, never written back; same evidence multiple nodes counts once; dedupe key `source_type + qid + rev + attempt_id`.
- Ownership: QCore owns Question/Revision and QuestionNodeMapping/mapping versions; QCore mapping job writes; DeepTutor/integration read; DeepTutor owns Mastery/Attempt/Evidence; integration owns links/bindings/projections; no QCore writes to DeepTutor; no DeepTutor writes to QCore; no direct QCore DB access.

Therefore the minimum design should align to this target, not reopen "QCore vs KFC" as an arbitrary ownership choice. KFC is a read/normalization layer; any Evolution/candidate journal used for mapping staging must not be described as the authoritative QCore mapping layer unless Owner/contract explicitly designates it. The first draft's open question on ownership was wrong to reopen without noting the target contract.

## §4 QCore Mapping Pipeline and QKM/Legacy Relationship

- MIMO pipeline: reads current published QCore state (read-only), full question content/answers/explanations, lexical candidate retrieval, MIMO-only client, one-primary validation, JSONL results/failures/manifest. It writes no DB/Evolution events; no input hash/contract/foundation version; candidate `done` set ignores failures; client retries 3; no durable job/attempt; `_json_hash` exists but unused.
- The Qwen3.5-4B/9B and Qwen4-35B-A3B (`qwen4-35b-a3b-compact`) experiments are isolated evidence scripts and do not enter the MIMO-only path. The 1,000-question MIMO pilot is valid MIMO evidence; Qwen experiments are not production mappings.
- Legacy `km-v1` (169 rows, lexical, question-level) remains input/target for QKM 0.2; QKM does not overwrite it. QKM outputs are versioned assets; MIMO pipeline outputs are a separate experiment; Evolution events are a third candidate representation; the target contract is a fourth contract-level representation. **Precedence must be declared**: target contract/QCore mapping is authoritative; QKM/MIMO/legacy are inputs/candidate assets with explicit version lineage; no blind union or silent promotion.

## §5 Current QCore Data Scope

Read-only current query (`qcore_six_subject_accept_01`, 2026-12-26):

- Questions **228,506**; revisions **246,164**; instances **228,506**; latest state published **228,492** / unpublished **14**; review approved **228,492** / not_ready **13** / pending_review **1**; completeness complete **228,493** / incomplete **13**; distinct source documents **10,600**.
- Published grade: g10 **228,317**, other **175**. Published subject labels: 数学 45,004; 化学 39,262; 物理 24,990; 历史 21,964; 生物 20,862; 地理 20,341; 英语 19,919; 语文 18,409; 政治 17,333; 选择性必修第3册 220; 必修第2册 13; UNKNOWN 175.
- Legacy mapping: **169 rows**, 162 mapped / 7 no_match, 439 refs, 283 nodes; all 169 exist, are published/approved and match latest revision. Coverage **162 / 228,492 = 0.0709%**; published without mapped node **228,330**. Mapped nodes / Foundation nodes = 283 / 7,230 = 3.91%.
- QKM-0.2/0.3 and MIMO 1,000 experiments are not current production mapping; no full mapping/backfill executed.

Evidence files (absolute sibling workspace): `D:\Project\AITutors\.workspaces\oi029-runtime-evolution\evidence\current-qcore-stats-2026-12-26.json`, `current-qcore-published-subjects.json`, `mapping-1000\summary.json`, `qcore-coverage.txt`.

## §6 Contract Reconciliation Proposal

This replaces the first draft's parallel field list. It is a **reconciliation/extension** of QKM Rulebook + `qcore-dt-knowledge-contract/v1`, not a new platform contract.

### 6.1 Node Context

Reuse KFC fields: node_id, subject, canonical_name/aliases, definition, semantic_scope (`scope`), status, source refs, foundation version + manifest SHA. Domain: load the existing 53-domain map for the 1,120 covered nodes or mark partial; do not invent. Exclusion: use QKM-4 rules and existing scope; no new node field is required in phase 1 unless evidence shows need. `exclusion_scope` remains a named missing field, not a fabricated value.

### 6.2 Question Context

Use target/QKM: qid, revision_id, current published revision, input snapshot SHA-256, full content/materials/answers/explanations, candidate node set, subject. Composite questions retain full parent and internal sub-question/material context; QKM-2 already requires materials/sub-questions; MIMO `_text_from_payload` flattens but includes content/answers/explanations. Add an explicit composite/material reference field only if the mapping job cannot guarantee preservation; no new composite classification.

### 6.3 Mapping Result / Identity

Adopt target-contract identity:

```
(question_id, revision_id, mapping_version, node_id, role)
```

with `mapping_version` immutable; `role` primary/secondary/supporting; `parent_primary_node_id` for secondary; `confidence`; exact `evidence_quote` (prefer anchored evidence: evidence_anchor_ids/offsets, `evidence_verified`); `reason`; `rule_ids`; `source_run_id`; `input_sha256`; contract/rulebook/foundation/model/prompt versions; `created_at`; `status`. QKM high/medium/low confidence must be explicitly mapped to the contract's confidence representation; do not silently conflate with numeric model confidence.

**Status mapping:** QKM `rule_accepted` → candidate accepted by rules (not expert/confirmed); `no_match` → UNMAPPED/NO_MATCH; `needs_review` → NEEDS_REVIEW; `invalid` → INVALID. MIMO pipeline `CANDIDATE` → CANDIDATE; `UNMAPPED` → no candidate/no match; `FAILED`/`BLOCKED_SUBJECT_UNRESOLVED` → execution/input failure, not quality status; `INSUFFICIENT_EVIDENCE` → needs-review/low-evidence unless no candidate. `rule_accepted` must never auto-upgrade to Confirmed. Legacy roles `primary/secondary/supporting` are canonical; pipeline `contextual` needs an explicit mapping (likely supporting/background only after QKM rule review), not silent rename.

**Primary policy:** QKM allows 1 (preferred) and at most 2 with separately justified core asks; MIMO pipeline enforces exactly 1. This is a real mismatch requiring a contract decision. Minimal recommendation: automated `CANDIDATE` generation uses exactly one primary; a second primary is review-only (`needs_review`) unless Owner/QKM explicitly permits an automated two-primary rule. Do not claim QKM and MIMO already agree.

### 6.4 Quality validation

Reuse QKM `validate_mappings`: duplicate/missing outputs, revision mismatch, input hash, status whitelist, candidate/subject, roles, reason/rule_ids/confidence, evidence quote in question, role order, primary count, low-confidence/abstain downgrade. Reuse anchored evidence for quote offsets. Gaps: target-contract role constraints (`secondary` parent primary), `mapping_version` immutability, evidence-binding at attempt time, `source_run_id`; MIMO pipeline must adopt input hash, verbatim/anchored evidence, version fields and QKM status/role conventions. Existing MIMO evidence nonempty check is insufficient.

## §7 Async Mapping Gap Analysis and Minimum Substrate

### 7.1 Existing runtime inventory

- DeepTutor `RuntimeCoordinator` (memory/Redis): turn/session leases with fencing token/expiry, background commands, recovery, leader leases; designed for chat/turn coordination, Redis optional/required by worker count. It is **not** a QCore/Knowledge mapping job queue; its identity is turn/session/owner, not qid/revision/mapping_version; using it would couple mapping to DeepTutor runtime and Redis. Disposition: **not reusable for this mapping job unless a future explicit cross-service design proves otherwise**.
- `TaskBoardStore` SQLite: user-facing todo/doing/done cards and session links; **not** a durable machine job ledger.
- Feature workers/schedulers (web-source, grading, cron, indexing): service-local execution; **not** a general mapping job substrate.
- QCore: no mapping job table/lease/attempt found. Evolution: result-event journal only; no job/attempt/lease. Preprocessing: no generic mapping job system found in inspected scope.

### 7.2 Concrete minimum job/result model (proposal)

To avoid an unowned "job record":

- **Job identity:** `job_id = sha256(question_id, revision_id, input_sha256, mapping_version, contract_version)`; **attempt id:** job_id + attempt ordinal + worker id/started_at; job states `QUEUED/RUNNING/SUCCEEDED/FAILED/RETRY_WAIT` with bounded attempts; no lease claim for the first single-writer worker; one serialized writer.
- **Durable substrate:** phase 1 single-writer append-only job/result journal (same append+lock discipline as Evolution, or a QCore-owned table if Owner chooses), not Redis/Kafka/Celery. Do not add a new mapping database; the target contract's QCore ownership must be honored. The Owner must decide whether Evolution's existing journal is temporarily designated as the QCore-owned candidate/job audit store or whether QCore must own a separate job/result table; this is a real ownership decision, not a technical detail.
- **Result identity/dedupe/supersession (chosen representation):** **one result event per `(question_id, revision_id, mapping_version)`** carrying the QKM-shaped `status`, `mappings` array and reason; the per-node unique key remains `(question_id, revision_id, mapping_version, node_id, role)` inside that event. This matches QKM's one-row-per-question asset shape and avoids one event per node. Rerun of the same `mapping_version` is idempotent; new contract/rulebook/foundation/model/prompt/input hash produces a new `mapping_version`; old versions are retained, never overwritten; "current" selection is explicit by version policy; `needs_review` rows are retained for audit but not consumer-eligible; evidence binds to the mapping_version active at attempt time.
- **Mapping-version and input-hash derivation:** `input_sha256` is the QKM-1 canonical input-snapshot SHA-256 (the current QCore revision content plus candidate context); QCore revision `content_hash` is retained separately as the question revision identity. `mapping_version` is an immutable hash of the policy inputs `contract_version + rulebook_version + foundation_manifest_sha256 + input_sha256 + model_version + prompt_version`; `source_run_id` is provenance and must **not** by itself create a new version (otherwise an idempotent rerun would change version). The exact recipe must be fixed in the accepted contract before implementation.
- **Worker:** parameterized MIMO pipeline/CLI; reconciler scans current published QCore revisions and finds revisions without a result for the current mapping_version; dispatches serially, records attempts, retries bounded failures; no QCore write; no DeepTutor scheduler dependency; no model fallback. Reuse QKM validators/anchors and MIMO-only client; Qwen remains experimental.

If this is considered too much for the first slice, the minimum can stop at **contract reconciliation + result identity + one serialized pilot job**; but it must not claim durable async task capability without the job/attempt substrate.

## §8 DeepTutor / Evidence Consumption Assessment

- Existing: `KnowledgePoint.qcore_node_ids`; `knowledge_bridge.py` explicit links and QCore node-question fetch; `practice.py` `/qcore/mastery/{path_id}/questions`; QCore node endpoint uses legacy JSONL; QCore detail `knowledge_mappings` is question-level via legacy reader. No KFC/Evolution API consumer found in QCore/DeepTutor/Preprocessing/Infrastructure.
- `kfc-learning-0.1` (contracts) requires evidence_id, result, gradable, node_ids, roles, mapping_version and calls legacy `question_nodes`; it is code/tests only, not persisted/consumed. It can validate shape but not provide historical mapping-version binding.
- LML/student-evidence status: LML `qcore_dev_test` 159 materials / 12,973 units / 19,225 chunks; OI-029 records 3 LML-grounded Mastery paths, 96 topic KPs; `student-papers` 1,870 evidence / 1,821 attempts with empty `knowledge_point_id` (from OI-029/MIMO evidence). `QcLearningStore` cross-book/request-id work exists uncommitted; no evidence→node/mapping-version binding consumer. This half of OI-029 is **not implemented** and must be a separate scope after mapping contract/job.
- Minimum later slice: QCore-owned revision/mapping-version read + evidence binding (derived, not written back) per target contract; DeepTutor/integration consumes it; no QCore DB access by DeepTutor; no Mastery rebuild; no second learning store. Mapping-version-at-attempt-time is required so old evidence is never reinterpreted under a new mapping.

## §9 Minimum Implementation Proposal

1. **M1 — Contract reconciliation (no code beyond docs/fixtures):** reconcile QKM Rulebook, target `QuestionNodeMapping`/`EvidenceMappingBinding`, MIMO pipeline, legacy `km-v1`, QKM local-model policy. Acceptance: all four legacy/QKM/MIMO/Evolution representations have explicit version lineage and status/role/confidence/primary mapping; QKM-0.2 169 rows and QKM-0.3 25 anchored rows are explicitly dispositioned; no parallel contract.
2. **M2 — One versioned result representation + read API:** define mapping_version, input hash, evidence anchors, status, QKM validator reuse, result identity/dedupe/supersession; implement the minimum QCore-owned or explicitly designated store/read API; align with target contract ownership. Acceptance: same mapping_version rerun idempotent, new version retained as new, no-match/needs-review/invalid representable, old evidence bindings stable.
3. **M3 — Serialized mapping job/attempt wrapper:** parameterized MIMO pipeline; job/attempt journal/table and reconciler; single-writer; bounded retries; no QCore write; no new middleware; no DeepTutor scheduler dependency. Acceptance: 100–200 real published revisions; restart does not duplicate same mapping_version; failures recorded/retried; old revisions isolated; QKM validation/anchored evidence applied.
4. **M4 — Revision/status read + evidence binding:** QCore-owned read per target contract; DeepTutor/integration read only; mapping-version-at-attempt-time; no direct QCore DB. Acceptance: no mapping/unpublished returns explicit status; old evidence retains old version; consumer never reads unapproved/needs_review as accepted.

**Explicit non-goals:** full 228k mapping/backfill; new graph/database/queue/UI; model training/LoRA; Qwen promotion; auto-confirm; Admission/Publication changes; Mastery redesign; production deployment; DeepSeek fallback.

## §10 Explicit Non-Goals

As in §9 plus no new mapping platform, no new knowledge database, no second learning record, no full mapping, no model experiments, no production/Git/env changes in this assessment.

## §11 Recommended Execution Sequence

1. Owner accepts contract reconciliation decision (QKM/target/MIMO; QKM model policy; primary limit; ownership of job/result store).
2. Define/implement mapping_version/result identity and read path; adopt QKM validators/anchors.
3. Add serialized job/attempt wrapper and run a bounded real-data pilot.
4. Add revision-aware evidence binding and controlled DeepTutor consumption.
5. Only then evaluate incremental evolution and small-model optimization.

## §12 Open Questions / Owner Decisions

1. Accept QKM Rulebook + target contract reconciliation; choose primary policy and status/role/confidence mapping.
2. QKM local-model assets: reference-only/regenerate with MIMO, or explicitly authorize consumption (this is a policy decision, not assumed).
3. Confirm QCore-owned mapping result/job substrate (and whether Evolution journal is designated as temporary QCore-owned candidate/job audit; unavoidable ownership decision).
4. Approve bounded pilot size and QCore/KFC read API boundary; later DeepTutor evidence binding.
5. Approve any full mapping/backfill/model optimization separately.

## §13 Verification Evidence and Provenance

- **Provenance:** main root committed baseline `5f892dd98` (dirty); OI-029 root worktree `d83e98631`; QCore's `GET /student/knowledge/{node_id}/questions` and `make_knowledge_question_finder` are committed on that worktree branch (`12a90132b`), not in main `5f892dd`; Evolution `evolution.py`/`api.py`/tests and DeepTutor `qc_learning.py` are uncommitted/untracked. Pipeline is gitignored under `Question Core/runs/` (`.gitignore:88`). This assessment is of that explicitly pinned worktree state, not of the committed candidate baseline.
- Hard-coded paths: pipeline `ROOT/KF/CATALOG`; KFC `DEFAULT_QCORE_MAPPING`; KFC manifest baseline/legacy paths; **QKM `v0.2/manifest.json` and `v0.3/manifest.json` absolute `D:\Project\AITutors\...` paths** (asset index uses relative paths). Before worker implementation, parameterize paths or pin them; current baseline manifest hashes match, but reuse is not reproducible from a clean checkout.
- Saved tests: evolution 11 passed, KFC 29, D3/QCore 20, D1/D2 36, H1/H2 4, pipeline 5 (pipeline evidence predates the final pipeline edit; rerun if relied on). No tests were run by this revision; no code/data/Git/DB writes.
- Read-only live DB checks: QCore counts/publication/review/completeness/subjects/grades; legacy 169 rows all exist/published/approved/revision-matched; LML counts and student-papers counts cited from read-only evidence/MIMO review.
- QKM validation observation: `v0.2/validation.json` **167 errors** (132 quote-not-in-text, 24 invalid-mapping, 11 unknown-node) vs manifest `validation_status: passed`; 62 of 144 final `rule_accepted` qids are error-affected (57 quote, 7 unknown-node; overlap); the 24 invalid-mapping rows ended as `needs_review`; `v0.3` anchored re-review covers 24/24 needs_review error qids and 0/62 error-affected accepted qids, with 22 accepted anchored rows verified. This is a limitation, not a production acceptance.
- MIMO independent review: first verdict **FAIL**; findings M1–M5 and minors are addressed in this revision; MIMO re-review is required before claiming PASS. DSH does not sign for MIMO.

**Assessment status:** read-only assessment complete for this revision; implementation not authorized. Recommended next step: Owner decision on contract/ownership/job substrate, then a bounded contract/result/job pilot.
