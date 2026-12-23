# Question Domain Rules (QCore)

- Status: **ACTIVE — OWNER-APPROVED**
- Date: 2026-12-23
- Owner confirmation: 2026-12-23 — AITUTORS-P1-FINAL-AUTHORITY-CONFIRMATION-AND-CLOSEOUT-01 (OD-24)
- Authority class: AUTHORITATIVE
- Revision: 2026-12-23 — P1 final authority confirmation (v3); see `P1_FINAL_CLOSEOUT_REPORT.md` and `P1_FINAL_DIFF.patch`
- Revision history: v1 initial draft (2026-12-23) → v2 Owner P1 review revision (2026-12-23) → v3 final Owner confirmation (2026-12-23)
- Code/data baseline: NOT FINAL — P0 snapshot only; P2 six-dimensional baseline NOT AUTHORIZED/pending
- Applies to: QCore question domain, strict_adapter, Student API, Admission and any consumer of QCore question data.
- Basis: `AGENTS.md`; Owner decisions OD-01…OD-05, OD-14…OD-19; Owner final confirmation OD-24 (2026-12-23); MIMO historical domain review; accepted QCore baselines.
- Vocabulary: `IMPLEMENTED` describes current code/data; `RULE` is an Owner-confirmed domain rule; `TARGET` is not implemented yet.

## 1. Core entities and responsibilities

| Entity | Responsibility | Does not mean |
|---|---|---|
| **Question** | Logical identity of a question, carried across occurrences/versions. | A particular scan or an updated content version. |
| **Revision** | A content version of a Question. Content change creates a new Revision; prior revisions remain history. | A mutable editor buffer that overwrites prior content. |
| **Instance / Occurrence** | An occurrence of a Question in a paper/source document (including multiple appearances/cross-volume occurrences). | A new Question identity merely because it appears again. |
| **Answer / Explanation / Evidence** | Structured business content and evidence attached to the correct revision/question, with source location/conflict status where applicable. | Free text guessed or silently “corrected” by an agent. |
| **Candidate** | An Admission input awaiting deterministic mapping/decision. | A published Question. |

**RULE:** QCore is the sole authority for formal question content, revisions, occurrences, identity, answers/explanations, evidence and publication state. DeepTutor/LML/Preprocessing must not create a parallel question bank (OD-05, OD-19).

**RULE:** Do not manually patch QCore data to hide an upstream formatting/OCR/Manifest/Adapter defect. Fix the responsible layer and re-import the affected unit (AGENTS.md §4; OD-01/OD-02/OD-17).

## 2. Identity, content and occurrence

1. **Separate identifiers:** `question_id` (logical identity), `identity_fingerprint` (identity evidence) and `content_hash` (content) are distinct. Content changes do not by themselves change logical identity; identity changes do not silently rewrite content (MIMO domain rules; accepted identity work).
2. **Occurrence vs identity:** A Question may have multiple Instances across papers/sources. `qcore_question_instances.source_document_id` and the identity/attribution chain must not be conflated (see AGENTS.md §4; PREPROCESSING_AND_ADMISSION_RULES.md §3).
3. **Same vs similar:** Content equality/equivalence supported by deterministic evidence may inform identity, but “similar” is not “same”. Embedding/lexical similarity is recall only and must not auto-merge. Do not merge based on filename, page adjacency or appearance (OD-14).
4. **No cross-source identity shortcuts:** Document-level pairing is optional corroboration and is not Question-level SAME. Question-level identity requires its own evidence (OD-14).
5. **Two distinct identity systems (do not conflate):**
   - **(a) Preprocessing Source Element / OCR Run identity:** within a sealed OCR Run, `source_document_id + page + element_ref` (prefer JSONL `block_id`) identifies a source element; do not build cross-run identity inheritance/merging infrastructure or an independent provenance database (OD-03).
   - **(b) QCore Question Identity / Occurrence:** identifies the logical Question across sources/papers and its Instances. It is not limited to a single OCR Run. The sealed-Run restriction in (a) applies only to source-element provenance and must not be read as prohibiting QCore cross-source Question/occurrence identification.
6. **Protected identity data:** When a conflict cannot be resolved, preserve the competing facts with locators and an explicit unresolved/pending state; do not silently pick one or delete the other (OD-02).

## 3. Revision, review and publication state

The three state dimensions are independent:

- **Completeness:** complete / incomplete.
- **Review:** not_ready / pending_review / changes_requested / approved / rejected.
- **Publication:** unpublished / published / withdrawn.

Rules:

1. `incomplete` must not become `approved`; `approved` is not automatically `published`; `rejected` must not be `published`.
2. Approval/publication are bound to a specific `revision_id` and content hash. A new Revision does not inherit prior approval; a changed content version must be reviewed/published according to its own state.
3. A Question may have at most one current published Revision; prior published/historical Revisions remain traceable.
4. **Current status authority:** the latest row in `qcore_state_history` for a question (ordered by latest id/version) is authoritative. `qcore_revisions.state/publication_state` are creation-time snapshots and must not be treated as current state. Counts/reports must state which authority they use (MIMO §3; AGENTS.md §5). Example: Windows published question count at P0 is measured from latest state history, not from the all-unpublished creation snapshot column.
5. Keep `rejected`, `withdrawn`, `unpublished`, `incomplete`, `pending_review` and `UNRESOLVED` distinct; do not collapse them into a generic “failed” for reporting or cleanup.
6. Unpublished is not the same as invisible: review/authoring views must show full content; student-facing views apply server-side visibility/publication filtering. Do not implement visibility by deleting data.

## 4. Composite Questions

**RULE — exact Composite semantics (OD-16):**

1. **Standard A:** an explicit shared-material instruction binds the same material/context to multiple specified question numbers/answer items. Semantic interdependence of subparts is **not** required for A.
2. **Standard B:** there is no explicit shared-material instruction, but multiple items genuinely depend on the same implicit material/context; understanding is incomplete without the shared material.
3. If A **or** B is satisfied, identify it as a Composite.
4. Same-page multiple questions, multiple options, multiple blanks or multiple subquestion numbers alone do **not** prove Composite.
5. “No shared material dependency” is not by itself sufficient to call Standalone without first checking A; it is never a reason for B.
6. The assigned label must agree with the stated reason. Do not mix A/B/Standalone reasoning; reuse recorded LLM/evidence where available rather than blindly rerunning classification.
7. **One Composite = one complete Question.** Internal subquestions remain inside the parent; do not split them into fake independent Questions or make missing `sub_questions` a default admission block. The parent structure, material associations, assets and internal numbering must be preserved.
8. Composite is a question-structure rule, not a duplicate/identity rule. It does not merge distinct questions or justify dropping source evidence.

The historical 983-candidate classification (73 A / 649 B / 259 S / 2 U) and 862 composite revisions in accepted baselines are closed evidence with limitations; do not re-open or recompute them as part of unrelated cleanup (MIMO accepted history).

The two additional subclauses in rules 5–6 above (label/reason consistency; after checking Standard A, the absence of shared material cannot alone imply Standard B) are historical Owner rules recovered by MIMO-HIST, not MIMO-created rules. Owner final confirmation 2026-12-23 retained them and the closed 983 classification; no reopen of the closed Composite task is authorized.

## 5. Answer, explanation and evidence

1. Answers are structured domain data (type, value, accepted alternatives, grading rule/unit/tolerance/display) rather than an unvalidated ad-hoc string. If a source fact (image answer, verbatim answer, compressed answer, missing answer) cannot be represented, fix the contract/representation; do not narrow source meaning to fit an adapter (MIMO domain rules).
2. Preserve answer/explanation/source relationships, including conflicts and insufficiency. An answer or explanation absent from the source must be marked missing/pending as appropriate, not invented or silently dropped.
3. Evidence is formal business data with target path, role, source hash/page/line/region where available, status and visibility. One fact may have multiple evidence records; conflicting statements remain with their own locators.
4. `OCR_SOURCE_ERROR` must remain an independent `pending` Admission block; never present as a normal passed item, never patch/redraw/hide content. Re-OCR from the original source is the repair path (OD-04).
5. The source document is not “corrected” if it contains an error or internal contradiction. Preserve source truth and record the conflict/defect; do not import a domain-expert correction as source text.

## 6. Delivery acceptance for a Question

Every delivered Question must satisfy all four (AGENTS.md §5):

1. **Content completeness:** all source content belonging to it is present.
2. **Structure correctness:** material/subquestion/option/image/formula/table relationships are correct.
3. **Faithfulness:** no unapproved rewrite, addition, loss or mismatch against the source.
4. **Source traceability:** page/region/source element can be located and the processing stage of a defect can be identified.

Counts matching is not content/structure proof. `resolved: true` is not proof a file exists. L1 (file/field presence) is a gate, not correctness proof; L2 source consistency is currently the weakest and must be strengthened; L3 is Question fidelity (AGENTS.md §5).

## 7. Student visibility and API boundary

- QCore exposes a read-only Student API for student consumption; service-side filtering enforces published/complete visibility. Do not rely on client-side hiding.
- DeepTutor consumes QCore via API only. Direct QCore DB access, including Paper Library metadata, is forbidden by OD-19.
- The formal Paper Library API (listing, detail, lookup, errors, auth) is a QCore-owned API contract; exact implementation is OPEN pending P2/P4.
- Mastery/learning paths/chat evidence are DeepTutor data today; QCore becoming their final unified authority is a `TARGET` direction (OD-05), not a current fact. Do not migrate or delete current learning data as part of question-domain work.

## 8. What is not decided here

- Final DeepTutor code baseline and Paper Library implementation SHA (OD-O-01/02).
- Whether an individual source conflict is correct/wrong (source truth is preserved either way).
- Migration of learning data authority to QCore (future Owner task).
- New identity/ontology or element-identity services (explicitly out of scope unless a new Owner task proves necessity; AGENTS.md §4).
