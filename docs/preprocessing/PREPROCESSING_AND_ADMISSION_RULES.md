# Preprocessing and Admission Rules

- Status: **ACTIVE — OWNER-APPROVED**
- Date: 2026-12-23
- Owner confirmation: 2026-12-23 — AITUTORS-P1-FINAL-AUTHORITY-CONFIRMATION-AND-CLOSEOUT-01 (OD-24)
- Authority class: AUTHORITATIVE
- Revision: 2026-12-23 — P1 final authority confirmation (v3); see `P1_FINAL_CLOSEOUT_REPORT.md` and `P1_FINAL_DIFF.patch`
- Revision history: v1 initial draft (2026-12-23) → v2 Owner P1 review revision (2026-12-23) → v3 final Owner confirmation (2026-12-23)
- Code/data baseline: NOT FINAL — P0 snapshot only; P2 six-dimensional baseline NOT AUTHORIZED/pending
- Scope: source preservation, OCR, semantic structure, Manifest, schema validation, deterministic Adapter/Admission.
- Basis: `AGENTS.md`; Owner decisions OD-01…OD-04, OD-13…OD-17, OD-22; Owner final confirmation OD-24 (2026-12-23); P0 findings; MIMO historical review.
- Related: `docs/domain/QUESTION_DOMAIN_RULES.md`, `docs/architecture/ARCHITECTURE_OVERVIEW.md`.

## 1. Pipeline boundary

```
Original source files (protected)
        │
        ▼
OCR (restore what is visible; do not correct source content)
        │
        ▼
LLM semantic understanding and structure recognition
        │
        ▼
Manifest with source content/locators/conflict/unknown state
        │
        ▼
Deterministic schema validation + Adapter/candidate package
        │
        ▼
QCore Admission (existing contract) → Question/Revision/Instance/State/Answer/Evidence
```

Responsibilities are layered. OCR does not determine question business structure; LLM does not silently correct source facts; Adapter does not re-recognize/re-segment; Admission does not relax rules or invent data (AGENTS.md §4–§5; OD-17).

## 2. Source formats and original material

**RULE:** Original source content is the sole content fact source. All source files are read-only inputs; derived Markdown/OCR JSON/Manifest/Image/Admission outputs must never overwrite or replace them (OD-01/OD-02).

**RULE:** Source formats include **PDF, DOC, DOCX, JPG, TIFF and BMP** (OD-13). JPG must be processable directly as a source document/page, not only as an extracted asset or student answer photo. Converting DOCX/other formats to PDF and only then running PDF is not by itself evidence of native multi-format support.

Current implementation gap (P0, 2026-12-23): `Preprocessing/exam_import/inventory.py` accepts only `.doc`, `.docx`, `.pdf`; there is no full JPG/TIFF/BMP source-document pipeline or acceptance evidence found. This is an implementation gap to repair/verify in P4, not a reason to redefine the format rule.

## 3. OCR, source fidelity and conflict preservation

1. OCR restores source content; it does not correct the source. If OCR differs from the source, fix OCR; if the source itself contains an error or contradiction, preserve it and record the conflict/locator. Do not use the Manifest or Adapter to “fix” the source (AGENTS.md §4; OD-01/02).
2. Preserve source facts at their true location: `verbatim` content, page/region/column/element reference, conflict state, determinable mapping and `NOT_OBSERVABLE`/`UNRESOLVED` where evidence is insufficient.
3. Root-cause vocabulary (`OCR_SOURCE_ERROR`, `MANIFEST_LLM_UNDERSTANDING`, `MANIFEST_POSTPROCESSING`, `MANIFEST_VALIDATION_GAP`, `ADAPTER_FIELD_OMISSION`, `ADAPTER_CONDITION_ERROR`, `ADAPTER_STRUCTURE_LOSS`, `CONTRACT_EXPRESSION_GAP`, `SOURCE_DOCUMENT_INTERNAL_CONFLICT`, `SOURCE_DOCUMENT_DEFECT`, `DISPLAY_MAPPING_ISSUE`, `NOT_OBSERVABLE`, `UNRESOLVED`) must be used to separate source defects from pipeline defects (AGENTS.md §5).
4. Source element identity: within a sealed OCR Run, `source_document_id + page + element_ref` (prefer JSONL `block_id`) must be unique. Do not use `block_order` across runs, coordinates/labels/hashes as identity, or create a cross-run identity lifecycle. Missing evidence fails closed as `provenance_missing`/unresolved, not inferred (OD-03). **This Run-scoped identity is only for source-element provenance; it does not limit QCore cross-source Question Identity/Occurrence, which is a separate system (see `QUESTION_DOMAIN_RULES.md` §2).**
5. Do not count heterogeneous layers as the same denominator (Markdown image references, OCR image blocks, asset_refs, physical image files). `resolved: true` does not prove file existence (AGENTS.md §4–§5).

## 4. LLM, Manifest and deterministic Adapter

- **LLM:** understands question semantics, material dependencies, subquestions, structure and relationships; builds semantic values. It must preserve source verbatim/conflict and must not silently correct. Reuse recorded LLM outputs/evidence where adequate; avoid unnecessary paid calls.
- **Manifest:** expresses source content, structure, material/question relations, source evidence and missing/conflict state. If actual structure cannot be represented, fix the contract/representation; do not narrow the source meaning or drop the record. A `resolved` flag alone is not evidence.
- **Deterministic program:** validates schema and constraints, maps known Manifest facts through Adapter/importer, preserves source references, records failures and Admission state. The Adapter does not re-OCR, re-segment, guess ownership or create new semantics.
- **No parallel ingestion channel:** do not create another admission path to bypass the Manifest/Adapter/QCore contract. Map failures must be diagnosed as package/source gaps or importer/contract gaps, and fixed at the responsible layer (OD-15/OD-17).
- **Boundary confirmation scope:** the responsibility boundary above does not mean all Accepted Package Schemas, Adapter/Importer interfaces and QCore Admission interfaces are implemented; implementation completeness requires separate verification.

## 5. Composite

Composite detection/consumption follows `docs/domain/QUESTION_DOMAIN_RULES.md` §4 exactly (Standard A/B/Standalone; one Composite = one Question; preserve subquestion/material/asset structure; missing `sub_questions` is not a block; no fake-single). Classification is semantic but must not invent shared dependencies from same-page layout, shared option markers or frequency alone (AGENTS.md; OD-16). Reuse recorded evidence; do not rerun closed classification in unrelated work.

## 6. Deduplication, pairing and identity layers

These layers are distinct and cannot substitute for each other (OD-14):

| Layer | Purpose | Non-equivalence |
|---|---|---|
| File-level SHA dedup | Same source file/content hash should not be ingested as a duplicate batch item. | Same hash does not prove same logical Question; different hashes do not mean different Questions. |
| Document-level pairing | Optional cross-format/independent evidence that two documents correspond (e.g., PDF/DOCX). | Not an Admission precondition; not Question-level SAME; filename/extension is not proof. |
| Question-level identity | Determine whether questions across occurrences are the same logical Question (one Question, multiple Instances). | Requires its own deterministic/evidence-based identity path; pairing is not identity. |

Do not merge/split identity or delete source documents because one layer appears to cover another.

## 7. Admission outcomes and error handling

- **Distinct state systems — do not fabricate a single unified enum.** Preprocessing Resolver / Admission Disposition (e.g. `Preprocessing/scripts/resolver_reference.py`) uses disposition strings such as `ADMITTED`, `ADMITTED_PENDING_REVIEW`, `REJECTED_V1`, `REJECTED_STALE`, `REJECTED_QC_FAIL`, `REJECTED_QC_UNCOMPUTABLE`, `REJECTED_UNCOMPUTABLE`, and `MISSING`. QCore `ReviewState` (`Question Core/question_core/contracts/v1/common.py`) uses `NOT_READY`, `PENDING_REVIEW`, `CHANGES_REQUESTED`, `APPROVED`, and `REJECTED`; `Completeness` (`COMPLETE`/`INCOMPLETE`) and `PublicationState` (`UNPUBLISHED`/`PUBLISHED`/`WITHDRAWN`) are separate enums. `UNRESOLVED` is used as an audit/case label, not a member of either enum. Do not present these as one unified state enum; when reporting, name the source system.
- `OCR_SOURCE_ERROR` is an independent Admission block: Admission pending; retain raw evidence/Candidate/Revision; do not publish or silently repair. Only new OCR from original source followed by the full chain may improve it (OD-04).
- Incomplete answer/explanation/structure/evidence must use explicit existing state (`incomplete`, `pending_review`, `UNRESOLVED`, etc.) rather than being silently dropped, fabricated or turned into a passed item.
- A single problematic unit should be carried in the appropriate state and investigated; do **not** turn it into a universal batch block or a universal human-review gate. Human review is QA sampling/investigation, not Admission infrastructure (OD-15).
- Admission must not mutate the source or override QCore review/publication rules. Failed map/admit cases must remain traceable with reason and source location.
- Test Admission is not formal production Admission. Candidate/test results must not be automatically written to formal QCore; test accounts, test questions, test materials and test data must remain isolated from formal data (OD-22).

## 8. Idempotency and reruns

- Re-running admission for the same valid package must not create duplicate Candidates/Questions/Revisions/Instances; the accepted DB9/NAS 189-package run demonstrated idempotency for that set (6,274 skipped_duplicate on rerun). This is evidence for that set, not a claim that every future package is automatable without regression tests.
- Content revisions (e.g., answer/explanation supplementation) must be created as new Revisions via the Manifest/Adapter flow when semantically required; do not overwrite prior Revision data or manually mutate the DB.
- Tests must state the exact dataset/corpus and scope; closed acceptance counts (e.g., 983 composite classification) must not be silently replaced by new or partial runs.

## 9. Acceptance evidence required for multi-format (P4)

Multi-format acceptance must include real, independent samples for **PDF, DOC, DOCX, JPG, TIFF, BMP**, with:

- original files unchanged and hash/evidence recorded;
- explicit Source/Asset evidence per file format (no hidden format conversion as the only proof);
- LLM semantic understanding, material dependency and structure recognition;
- Manifest capable of carrying the produced structure and source locators;
- Composite handling per Standard A/B and existing Admission contract;
- end-to-end Admission and idempotent rerun;
- failure/exception states inspected and documented;
- no special parallel ingestion path.

JPG/TIFF/BMP evidence from reused old OCR artifacts is not sufficient for this independent acceptance. No paid LLM/OCR calls may be made without explicit budget/authorization.

## 10. Current P0 gaps and OPEN items

- **P0 gap:** no native JPG/TIFF/BMP source-document acceptance; current P0 source code inventory supports `.doc/.docx/.pdf`.
- Preprocessing working tree has 10 modified tracked files and 1,013 source-like untracked files (of 1,767 untracked files in total, including data/test artifacts); 12 `exam_import/*.py` modules are untracked. They are neither automatically accepted nor disposable — review in P2/P3 under Owner authorization.
- MD dual-track (sealed R1 copy vs Ocr-markdown working copy) lacks automatic consistency checking; historical `extra_image_blocks` lacks a code rebuilder. Treat as known technical gaps to investigate under the relevant task, not as proof to delete artifacts.
- Image answer/composite internal ownership contract gaps remain; do not invent ad-hoc fields or a second bank.
- MinIO object-level verification and source/image provenance are part of P4 acceptance, not solved by this P1 rule document.

## 11. Changes and review

Proposed rule changes require Owner approval recorded in the Owner Decision Register. This document was formally confirmed by Owner on 2026-12-23 (OD-24). Historical 983 classification and 189-package DB9/NAS evidence remain closed accepted evidence with limitations; they must not be reopened or rewritten by ordinary P1/P2 work.
