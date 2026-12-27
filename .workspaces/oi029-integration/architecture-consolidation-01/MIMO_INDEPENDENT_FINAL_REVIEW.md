# MIMO Independent Final Review — C-02 Preprocessing Runtime

- **Task:** `AITUTORS-C02-PREPROCESSING-RUNTIME-IMPLEMENTATION-AND-ACCEPTANCE-01`
- **Parent:** `AITUTORS-UNIFIED-DEVELOPMENT-AND-NAS-ARCHITECTURE-CONSOLIDATION-01`
- **Reviewer:** MIMO (session, independent read-only) — **actual final verdict (replaces REQUEST-ONLY stub)**
- **Date:** 2026-12-27
- **Method:** Read-only inspection of mainline code, C-02 compose, NAS run artifacts under `\\kurtcloud\AITutor\c02\data\preprocessing\runs\`, DSH deliverables. No code/Git/DB/NAS service mutations by MIMO. No live docker exec/SQL this session (run files + compose + source used as evidence).

## 1. Verdict

| Scope | Verdict |
|---|---|
| DSH honesty / PARTIAL self-status | **PASS** |
| Formal code reuse (exam_import + generic_executor; no 2nd pipeline/Writer) | **PASS** |
| Task persistence / worker / idempotency / restart recovery (as implemented) | **PASS WITH DOCUMENTED LIMITATIONS** |
| Real PDF → Admission (C-02 isolated DB) | **PASS** |
| Real exam DOCX native → Admission | **PASS** |
| Real text-only image OCR → Admission | **PASS** |
| Real figure-containing image → Admission | **FAIL for this input class** (`manifest.image_assets` gap) — **open** |
| MinIO raw/derived persistence | **PASS** (run dirs + service config) |
| AI candidates unpublished (no auto-approve) | **PASS** (consistent with pending_review design) |
| DeepTutor / Student API consumption of **new** admitted questions | **NOT VERIFIED** (unpublished by design) |
| Full failure/timeout/retry matrix | **NOT COMPLETE** |
| Task `8c8f7601…` (75KB DOCX) final state | **NOT CONFIRMED** (run dir present; outcome open) |
| Git commit/push of new service code | **NOT DONE** (untracked/uncommitted on main — correct per “after MIMO”) |
| Production Ready / Deployed | **NO** |
| **Overall task** | **`PARTIAL`** — runtime substantially proven for PDF/DOCX/text-image; **not** full acceptance |

**Overall MIMO: `PARTIAL`.**  
Delivered C-02 Preprocessing runtime for the three successful input classes: **`PASS WITH DOCUMENTED LIMITATIONS`.**  
Figure-image path, pending DT consumption, residual task/matrix items, and final baseline/Git pin remain open.

## 2. Code & deployment (independent)

| Check | Evidence | Result |
|---|---|---|
| Service exists | `Preprocessing/c02_service.py` (9.6KB), `Dockerfile.c02`, `.dockerignore` untracked on main Pre @ `fbb702f`+ | **PASS** |
| Thin wrapper, not 2nd pipeline | Docstring + calls `python -m strict_adapter.generic_executor` | **PASS** |
| Task table | `public.preprocessing_tasks` with `file_sha256`, status, attempts, MinIO keys | **PASS** |
| Claimed `FOR UPDATE SKIP LOCKED` | present in worker claim SQL | **PASS** |
| Idempotency | same `file_sha256+subject` → reuse (`idempotent_reuse`) | **PASS** (code) |
| Restart recovery | startup requeue `running`→`queued`; attempts++ | **PASS** (code; DSH also cites attempts=2 on 8c8f) |
| Retry bound | `attempts < 2` requeue else `failed` | **PASS** (limited retry as claimed) |
| C-02 compose | `preprocessing:` service, image `aitutor-preprocessing:${AITUTOR_VERSION:-c02-950ae04}`, bucket `aitutor-preprocessing`, volume `data/preprocessing` | **PASS** |
| TSC OCR direct | `TSC_OCR_PROXY=direct` in compose + `config.py` accepts direct/none/off | **PASS** |
| `image_assets` in exam_import path | **not** present in `exam_import/*`; only `scripts/reslice_pipeline.py` / tests | **gap confirmed** |

## 3. Real run artifacts (NAS `data/preprocessing/runs/`)

| Task ID | Class | Independent read of `qcore/run_summary.json` | Result |
|---|---|---|---|
| `3f96aff6…` | PDF | `target_db=qcore_c02`, `connect.pass=True`, `units_in=14`, `mapped=14`, **`admitted=12`**, `persist_committed=12`, readback ok | **PASS** (PDF admission; 12 committed — DSH did not overclaim all-14 commit) |
| `f31197ca…` | exam DOCX | **20 in / 20 mapped / 20 admitted**; persist 14 + revision_added 6; readback ok | **PASS** (native DOCX) |
| `7a3b9da3…` | text-only image | **4 / 4 / 4 committed**; ocr.md present | **PASS** |
| `ca85ef5e…` | figure image | **3 in / 0 mapped / `map_failed=3` / admitted=0**; mapping text contains `image asset` / `img_in_image_box` | **FAIL — open gap** |
| `8c8f7601…` | 75KB DOCX | run dir exists; final success/fail **not confirmed** in artifacts read | **OPEN** |
| `be39587f…` | large DOCX fail | DSH: LLM max_tokens truncation → failed (dir exists) | **consistent with report** |

All successful admissions used **`qcore_c02` / `qcore_app`**, `dry_run=false` — isolation claim **supported**.

## 4. Business rules

- No second Admission writer; formal `generic_executor` path used.  
- AI results left **`pending_review / unpublished`** (DSH + prior OI-029 rules); MIMO found **no** evidence of auto-publish in these runs.  
- New-question Student API/DT consumption **not claimed** as done — correctly listed incomplete.  
- OI-029 C-02 data retention / no volume wipe: consistent with report; no contrary artifacts.

## 5. Findings

### Critical
None (no production/historical mutation claimed or observed; no fake MIMO verdict in DSH files).

### Major
**M1 — Figure-containing image path not production-viable:** TSC OCR boxes not written to `manifest.image_assets` → mapper fail → 0 admitted. Blocks “all real image classes” acceptance.  
**M2 — Task overall incomplete vs §5 WP5 full matrix + DT new-question consumption + final Git baseline pin** → **PARTIAL**.

### Minor
1. PDF `admitted=12` of `units_in=14` (2 not in persist list; `not_admitted=0` in totals is slightly inconsistent presentation) — PDF still succeeded; clarify in future reports.  
2. `8c8f7601…` outcome still open.  
3. New service code **uncommitted** on main (expected until after this review + Owner go).  
4. `MIMO_INDEPENDENT_FINAL_REVIEW.md` was stub REQUEST; this file is the verdict.  
5. Full timeout/failure matrix not exhausted.

## 6. Explicitly NOT verified this session

- Live SQL on `preprocessing_tasks` / publication flags (no docker/DB session).  
- Live MinIO HTTP listing (run directories used instead).  
- DeepTutor UI flow for newly admitted unpublished questions.  
- End-to-end after a formal human Review/Publication of a test question.

## 7. Recommendation to Owner

| Item | Suggested |
|---|---|
| C-02 PP runtime (PDF / exam DOCX / text-image) | **ACCEPT WITH DOCUMENTED LIMITATIONS** |
| Figure-image `image_assets` propagation | **Open gap** — separate fix (TSC→manifest asset copy) then re-run `ca85…`-class input |
| `8c8f7601…` 75KB DOCX | Confirm final status; treat as ops follow-up |
| New-question DT consumption | Only after **formal Review/Publication** of designated test items — not AI auto-publish |
| Full failure matrix | Optional hardening before calling “complete acceptance” |
| Git pin of `c02_service` / Dockerfile / TSC_OCR_PROXY / llm_understanding | After Owner accepts limitations + optional gap fix |
| Historical stack retirement | **Still separate** (unchanged) |
| Production Ready / Deployed | **NO** |

## 8. Answer to DSH blocked items

| Blocker | MIMO position |
|---|---|
| `image_assets` for figure images | **Real defect** — do not close; fix in mainline then C-02 retest |
| 75KB DOCX running | **Open** — confirm terminal state |
| DT new-question consumption | **Correctly blocked** by pending_review/unpublished; use formal publication path for a test set if Owner wants this closed |
| Failure/timeout matrix | Partial evidence OK for PARTIAL; full matrix for later complete pass |
| MIMO review | **Satisfied by this document** for current scope |

---
**MIMO final independent review complete.**  
**Overall: `PARTIAL`.**  
Runtime for PDF + exam DOCX + text-only image: **PASS WITH DOCUMENTED LIMITATIONS.**  
Figure-image path: **not passed.**  
No production authorization implied.
