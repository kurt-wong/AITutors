# WP3 Legacy Capability Reuse Matrix

- Task: `AITUTORS-UNIFIED-DEVELOPMENT-AND-NAS-ARCHITECTURE-CONSOLIDATION-01`
- Date: 2026-12-27
- Scope: read-only review of historical Aitutors-stack and formal repo capabilities before new implementation.
- Status: **COMPLETE — decision record used for the C-02 Preprocessing Runtime implementation; C-02 Runtime is now `ACCEPTED WITH DOCUMENTED LIMITATIONS`.**
- Note: this matrix is the pre-implementation reuse decision; the new Preprocessing service/image/task table mentioned as absent below were created afterwards under C-02 (accepted with limitations), not as a second pipeline or second QCore Admission writer.

## Verified reusable capabilities

| Capability | Existing location | Classification | Evidence / limitation |
|---|---|---|---|
| File upload + async job + OCR client + job status | `Teaching Script Compiler/tsc_compiler/api.py`; running in C-02 core and historical `Aitutor-core` | **REUSE WITH ADAPTATION** | Real endpoints `/api/search/photo/jobs`, `/api/search/jobs/{id}`, OCR client; but jobs are JSON files, thread-pool, 24h retention, intended photo/lesson search, not question import or durable Preprocessing. |
| TSC OCR transport and image/PDF handling | TSC `photo/ocr_client.py`, `api.py` | **REUSE WITH ADAPTATION** | C-02 `/tsc/health` returns 200; old and C-02 core both contain TSC. Not equal to Preprocessing question understanding. |
| Formal Preprocessing PDF/DOCX/image extraction and Question Unit pipeline | `Preprocessing/exam_import/llm_pipeline.py`, `extract.py`, `candidate.py`, `segment.py`, `knowledge_candidates.py` | **REUSE AS-IS + SERVICE WRAPPER** | Real CLI and MIMO/Manifest pipeline; no FastAPI service/Dockerfile/requirements packaging; `llm_pipeline` does not write QCore DB. |
| Manifest → QCore Admission persistence | `Question Core/strict_adapter/generic_executor.py` + `admission.py` + `ingest.py` (`persist_mapping`) | **REUSE AS-IS** | `generic_executor.py` is the formal general execution entry: input descriptor → MappingContext → Mapper → Admission → persistence (`save_candidate_with_question`), with dry-run and target-DB guard. It is CLI/script, not an HTTP worker. A C-02 worker should call this existing path; no second Admission writer is needed. |
| C-02 PostgreSQL / Redis / MinIO | C-02 compose | **REUSE AS-IS** | Existing independent C-02 services; no production connection. No Preprocessing task schema/consumer. |
| Historical production stack Preprocessing service | `Aitutor-*` containers / Core image | **NOT PRESENT** | Historical production core has Knowledge Intelligence, Question Core, TSC, data; no `/app/Preprocessing`; runner is sandbox. No reusable Preprocessing service was found. |
| Historical database/object data | production Postgres/MinIO/backups | **REUSE ONLY AS DATA SOURCE UNDER OWNER APPROVAL** | Must not become a live C-02 runtime dependency; data protection and restore checks still required. |

## Important distinction

- There **is** reusable formal business code and QCore Admission persistence code.
- There is **no** historical Preprocessing service that can simply be lifted as-is.
- The missing part is primarily a **C-02 deployment wrapper + durable task execution/worker + orchestration**, not a second Preprocessing algorithm or a second QCore admission writer.
- The TSC job facility is reusable for upload/OCR job patterns but cannot be called a durable question-import task system without adaptation (PostgreSQL task state, MinIO persistence, retry/idempotency/recovery).

## Required next implementation (based on reuse) — implemented under C-02

1. Wrap the existing Preprocessing CLI/business modules.
2. Reuse `strict_adapter.generic_executor` (which calls `persist_mapping`) for QCore persistence rather than writing new admission semantics. C-02 target DB must pass `generic_executor`'s DB guard.
3. Add C-02 task persistence and worker/consumer; decide Redis vs PostgreSQL polling; add retry/idempotency/recovery.
4. Adapt/reuse TSC upload/OCR plumbing only where it fits; do not treat TSC photo search as question import.
5. Build C-02 Preprocessing worker image from formal Preprocessing code; C-02 Postgres/Redis/MinIO only.

Historical `aitutor-production` remains running and untouched. This matrix is a reuse decision; the subsequent C-02 implementation reused the existing formal business code and `strict_adapter.generic_executor` admission path, and was accepted with documented limitations (see `FINAL_UNIFIED_BASELINE.md`).

> Governance baseline document — solidified in task `AITUTORS-UNIFIED-ARCHITECTURE-GOVERNANCE-DOCUMENTS-SOLIDIFICATION-01` (2026-12-27). Historical production retirement remains `NOT AUTHORIZED`; Knowledge Canonical integration remains `PENDING INDEPENDENT INTEGRATION ASSESSMENT`.
