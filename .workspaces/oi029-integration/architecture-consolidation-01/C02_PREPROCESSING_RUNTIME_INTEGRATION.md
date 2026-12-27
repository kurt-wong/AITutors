# C-02 Preprocessing Runtime Integration — Final Accepted State (with implementation history)

- Task: `AITUTORS-UNIFIED-DEVELOPMENT-AND-NAS-ARCHITECTURE-CONSOLIDATION-01`
- Date: 2026-12-27
- Status: **`ACCEPTED WITH DOCUMENTED LIMITATIONS` (Owner Option A) — MIMO overall final review: `PASS WITH DOCUMENTED LIMITATIONS`; 2 failure-matrix cells remain OPEN**

> The sections below preserve the chronological implementation history. Items described there as
> "remaining/open" were subsequently verified and closed as recorded in the final closeout section at
> the end of this file; only the two OPEN matrix cells below remain open.

## Verified facts

- C-02 compose currently runs 8 services: Gateway, Core, DeepTutor, runner-admin, runner-jojo, PostgreSQL, MinIO, Redis.
- `C02-runner-admin` entrypoint is `python /app/server.py`; its image contains `/app/DeepTutor` and runner files, not `/app/Preprocessing`.
- C-02 has no Preprocessing service/worker and no formal Preprocessing API.
- Preprocessing repo currently exposes CLI/pipeline entrypoints, including:
  - `exam_import/llm_pipeline.py`
  - `exam_import/batch.py`
  - `exam_import/extract.py`
  - `exam_import/knowledge_candidates.py`
- No Preprocessing FastAPI/service entrypoint or deployment Dockerfile was found in the current repo scan.
- C-02 Redis/Postgres/MinIO exist, but no Preprocessing task schema, queue consumer, task state persistence, retry, or recovery route has been implemented.
- Therefore, current C-02 Preprocessing capability is **not proven**; runner presence is not equivalent to the formal Preprocessing pipeline.

## Required implementation before WP3 can pass

1. Define the formal Preprocessing worker/service from existing Preprocessing code (no second pipeline).
2. Add a reproducible image/build source and C-02 compose service/worker, with formal dependencies.
3. Implement persistent task intake and storage (file upload/task identity, status, retries, idempotency, restart recovery) using C-02 Redis/Postgres/MinIO.
4. Wire the worker to the existing Manifest/Question Unit/Composite/Evidence and QCore Admission paths.
5. Validate real PDF, DOCX, and image inputs through the formal pipeline to QCore Admission and DeepTutor consumption.
6. Test restart, retry, duplicate-task idempotency and storage persistence.

## Boundary

No production/historical data changed. No new Preprocessing pipeline was created. C-02 historical images and data remain untouched.

## 2026-12-27 implementation update

- Added `Preprocessing/c02_service.py` and `Preprocessing/Dockerfile.c02`.
- Built image `aitutor-preprocessing:c02-950ae04` (base `aitutor-core:c02-950ae04`; added `python-docx` via reachable mirror; recovered missing `exam_import/llm_understanding.py` into main Preprocessing source).
- Loaded image on NAS and added C-02 service `C02-preprocessing` on `c02-net`; C-02 PostgreSQL table `public.preprocessing_tasks` created.
- Real task `3f96aff64466480f96523320dd8edb7b` (`source.pdf`, 物理) completed `succeeded`.
- Formal `exam_import/llm_pipeline.py` produced artifacts; `generic_executor` persisted target DB `qcore_c02`.
- Result: question `3c1f6503-28a0-4097-858f-85efca735d8f`, revision `a9e170b5-a026-4310-9fde-9da268fa6de8`, state `pending_review / unpublished`; admission was not auto-approved.
- Earlier failures were fixed: build dependency mirror, task-dir permissions, missing `llm_understanding.py`, and `scripts` on `PYTHONPATH`.

Remaining for WP3 completion: real DOCX and image inputs, QCore Student API/DeepTutor consumption for the new pending question, restart/timeout/duplicate-task tests, MinIO persistence (currently local C-02 volume under `data/preprocessing`), and MIMO review.

### Additional implementation progress (same day, later pass)

- Worker concurrency increased to two threads with PostgreSQL row locking (`FOR UPDATE SKIP LOCKED`).
- Duplicate-task idempotency implemented by `file_sha256 + subject`; duplicate PDF request returned the existing succeeded task (`3f96...`, `idempotent_reuse=true`) instead of creating another.
- MinIO support added to the service (raw uploads and manifest/source/run_summary artifacts); `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET` added to the C-02 service environment.
- Large real DOCX (`docx-test.docx`) failed with LLM output truncation at `max_tokens=16000`; recorded as `failed`, not claimed successful. A second small DOCX test was interrupted/failed during deployment; DOCX native success remains open.
- New pending question is not auto-approved/published; DeepTutor consumption of the new question is not yet verified.

### Later verification

- Tiny real DOCX `docx-20k.docx` task `2bb098171138450392a2b10d5efcb56b` completed `succeeded`; native DOCX extraction/manifest generation and MinIO artifacts worked, but `run_summary` reports `units: []` / `no_units_mapped` because the input was study notes, not an exam.
- Exam DOCX `docx-218k.docx` task `f31197caefcb40249ca5cab8bc50d9b9` was submitted and remained `running` past the expected window; it is not claimed successful.
- MinIO bucket `aitutor-preprocessing` currently has 9 objects including raw PDFs and `runs/<task>/manifest.json`, `source.md`, `qcore/run_summary.json` for completed tasks; raw+derived persistence is verified for those tasks.

### Exam DOCX native success (later result)

- Task `f31197caefcb40249ca5cab8bc50d9b9` (`docx-218k.docx`, 化学) later completed `succeeded` via native DOCX extraction.
- `run_summary`: `units_in=20`, `mapped=20`, `admitted=20`, `persist_committed=14`, `persist_revision_added=6`, `map_failed=0`, `not_admitted=0`.
- Example admitted unit: Question `9d9cdd5d-98c8-4021-9cad-f5786c3930fa`, Revision `ffcb7f42-c729-4c5a-a76d-6ab6cd9ea8fa`, `pending_review / unpublished`.
- Thus real exam DOCX native parsing + Question Unit + QCore Admission is verified; AI candidates remain unpublished, as required.

### Restart recovery test

- On service startup, all persisted `running` tasks are reset to `queued` before workers start (single-service C-02 topology).
- After rebuilding/recreating the service, task `8c8f7601dd6f40e18b92943e8f8b095f` changed from interrupted running to a new attempt (`attempts=2`) and was reclaimed by a worker. This demonstrates persisted-task recovery rather than an in-memory-only queue.

### Image/OCR attempt

- Added image path: PNG/JPEG is sent to existing C-02 TSC OCR service, OCR text is written as an OCR Markdown source, then formal Preprocessing/`generic_executor` runs.
- Real rendered-page image task `961705ef19d443a0ad93db96fb672525` failed at TSC OCR:
  - TSC OCR returned HTTP 503 `ocr_failed`;
  - external OCR call through proxy `127.0.0.1:58182` failed with connection refused inside C-02 network;
  - task marked `failed` after retries.
- Thus image/OCR is not verified; remaining fix is C-02 OCR network/proxy configuration, not the Preprocessing image request path itself.
- Root cause refined: TSC `Settings.ocr_proxy` defaults to `http://127.0.0.1:58182`; C-02 has no such local proxy, and the C-02 core environment has `TSC_OCR_PROXY` set empty, which falls back to the default. This must be resolved to a reachable OCR route (or direct network access) before image OCR can work; no image success is claimed.
- Later fix: TSC config now accepts `TSC_OCR_PROXY=direct`; C-02 core was rebuilt as `aitutor-core:c02-950ae04-tscocr` with that config and `TSC_OCR_PROXY=direct`. Image task `ca85ef5e6e50441caeed7dc6d7c6cef9` then reached OCR and Manifest successfully (3 units), but all 3 QCore mapping attempts failed: `image asset 'img_in_image_box_*' not found in manifest.image_assets`. No image unit was admitted; image downstream mapper/asset evidence remains open.
- A text-only real image page (`image-page8.png`) task `7a3b9da32b2e4f45903d04c6bc12d979` then completed `succeeded`: 4 units mapped, 4 admitted, 4 committed. Thus image OCR → Manifest → QCore Admission works when no unrepresented image assets are referenced. Images that contain figures still fail mapping because TSC OCR figure boxes are not copied into `manifest.image_assets`; this is a remaining image-assets/evidence gap, not an OCR/network failure.
- MIMO checklist fix implemented in `c02_service.py`: crop TSC `img_in_*_box_*` boxes from the uploaded page, write `_imgs/<stem>.jpg`, populate `manifest.image_assets` (src/line_no/resolved/sha256/bytes/artifact_path), and upload `_imgs` to MinIO. Retest task `572ce25a704f4e99844ebd52624f5500` (`image-test.png`, figure page) completed `succeeded` with 3 units, 3 mapped, 3 admitted, 3 committed; 3 `_imgs` objects verified in MinIO. Figure-image gap closed for this class; MIMO re-check still required.
- 75KB DOCX task `8c8f7601dd6f40e18b92943e8f8b095f` eventually reached terminal `failed` (attempts 3) after LLM failure; it is not claimed successful.

### D7 regression after M1 fix

- PDF task `16d61a530c4c4f8bb5f676e461b6f208`: succeeded; 14 units in, 14 mapped, 12 admitted, 0 map_failed, 0 persist rollback.
- Text-image task `9134985cf21f4886bb4251682351510a`: succeeded; 3 units in, 3 mapped, 3 admitted, 2 committed + 1 revision added.
- Both used C-02 `qcore_c02`; no cross-environment write. D7 regression evidence now complete for MIMO read-only check.

### Formal publication and DeepTutor consumption (new test item)

- Designated test question: image task `572ce25a...` U1, question `dba45700-6ecc-4306-a8af-97e345e791a8`, revision `32ebb8ac-a9d7-44f0-b16b-2a2be8ef23c9`.
- Formal QCore path used: `state.approve_revision` → `state.publish_revision` → `repository.append_state_snapshot`; no direct DB state update.
- State before: `COMPLETE / PENDING_REVIEW / UNPUBLISHED`; after: `APPROVED / PUBLISHED` (content_hash `851fb187...`).
- Student API proxy `GET .../qcore/proxy/student/questions/{qid}` returned HTTP 200 with the published revision.
- DeepTutor `POST /api/question-notebook/practice/qcore/text/submit` returned HTTP 200; Attempt/Evidence `c02-acceptance-image-1` persisted in `/api/question-notebook/practice/qcore/learning/records` (result `ungraded`, `needs_review`, feedback `no QCore answer key`).
- No answer key was fabricated; the attempt/evidence chain is verified, while grading remains ungraded for this generated test item.

### Final closeout status (2026-12-27, unified architecture closeout)

- **Owner decision:** Option A — C-02 Preprocessing Runtime **`ACCEPTED WITH DOCUMENTED LIMITATIONS`**.
- **MIMO overall final review:** `PASS WITH DOCUMENTED LIMITATIONS` (`MIMO_C02_RUNTIME_OVERALL_FINAL_REVIEW.md`).
  - M1 figure-image `image_assets`: **CLOSED** (task `572ce25a704f4e99844ebd52624f5500`: 3 units / 3 mapped / 3 admitted / 3 committed; 3 `_imgs` objects in MinIO).
  - D7 PDF + text-image smoke: **PASS WITH DOCUMENTED LIMITATIONS** (tasks `16d61a530c4c4f8bb5f676e461b6f208`, `9134985cf21f4886bb4251682351510a`).
  - Formal Review/Publication + Student API + DeepTutor Practice/Attempt/LearningEvidence: **PASS** (question `dba45700-6ecc-4306-a8af-97e345e791a8`, revision `32ebb8ac-a9d7-44f0-b16b-2a2be8ef23c9`; attempt `c02-acceptance-image-1`; ungraded / no fabricated answer key).
  - Failure/recovery matrix: most PASS; **2 OPEN retained**:
    1. Admission failure + transaction rollback isolation test — NOT FULLY EXERCISED.
    2. True worker timeout boundary test — NOT FULLY EXERCISED.
- **Known retained failures (not hidden):** large DOCX `be39587fdbef49848107bf6cfcd401c1` (LLM `max_tokens=16000` truncation, failed); 75KB DOCX `8c8f7601dd6f40e18b92943e8f8b095f` (failed, attempts=3); old image task `ca85ef5e6e50441caeed7dc6d7c6cef9` pre-M1 `map_failed=3` (superseded by M1 fix).
- **Git solidification:** Root `a0489cdb764b7ac25bbb34f6230a63325bbf5951` and Preprocessing `a664641270158851c713b166a07de502e594219e` pushed and remote-verified; details in `C02_GIT_SOLIDIFICATION_TASK_REPORT.md`.
- **Not Production Ready / not Production Deployed.** M1/D7/OI-029 were not reopened or reimplemented during closeout.

> Governance baseline document — solidified in task `AITUTORS-UNIFIED-ARCHITECTURE-GOVERNANCE-DOCUMENTS-SOLIDIFICATION-01` (2026-12-27). Status remains `ACCEPTED WITH DOCUMENTED LIMITATIONS`; the 2 OPEN cells remain OPEN.
