# C-02 Unified Deployment and Acceptance — DSH Evidence

- Task: `AITUTORS-C02-PREPROCESSING-RUNTIME-IMPLEMENTATION-AND-ACCEPTANCE-01`
- Date: 2026-12-27
- Status: **`ACCEPTED WITH DOCUMENTED LIMITATIONS` (Owner Option A); MIMO overall final review `PASS WITH DOCUMENTED LIMITATIONS`; 2 failure-matrix cells OPEN; Production Ready / Deployed = NO**

## Deployment

- C-02 compose project `aitutor-c02`; 9 services including new `C02-preprocessing`.
- Preprocessing image: `aitutor-preprocessing:c02-950ae04` built from main Preprocessing source (`a6646412…`); loaded on NAS.
- TSC OCR direct mode: C-02 core image `aitutor-core:c02-950ae04-tscocr`, env `TSC_OCR_PROXY=direct`.
- Running state verified read-only 2026-12-27: all 9 containers healthy (**DSH-reported**; MIMO did not independently execute `docker ps` — see `MIMO_UNIFIED_ARCHITECTURE_FINAL_CLOSEOUT_REVIEW.md` §3.3) (`C02-gateway`, `C02-core`, `C02-deeptutor`, `C02-runner-admin`, `C02-runner-jojo`, `C02-postgres`, `C02-minio`, `C02-redis`, `C02-preprocessing`).
- Service: `Preprocessing/c02_service.py`; tasks persisted in C-02 QCore DB `public.preprocessing_tasks`; MinIO bucket `aitutor-preprocessing`; worker concurrency 2; restart requeues interrupted running tasks.
- No data volumes deleted/reinitialized; OI-029 data retained.

## Verified real inputs

| Input | Task | Result |
|---|---|---|
| real PDF | `3f96aff64466480f96523320dd8edb7b` | succeeded; formal Preprocessing → manifest → `generic_executor` → QCore Admission; pending/unpublished |
| real exam DOCX | `f31197caefcb40249ca5cab8bc50d9b9` | succeeded; 20 units, 20 admitted, 14 committed, 6 revision added |
| real DOCX notes | `2bb098171138450392a2b10d5efcb56b` | native extraction succeeded; 0 units (not an exam) |
| real text-only image | `7a3b9da32b2e4f45903d04c6bc12d979` | OCR succeeded; 4 units mapped/admitted/committed |
| real image with figures (pre-M1) | `ca85ef5e6e50441caeed7dc6d7c6cef9` | OCR+manifest succeeded; mapper failed pre-M1 because TSC figure boxes missing from `manifest.image_assets` |
| real image with figures (M1 retest) | `572ce25a704f4e99844ebd52624f5500` | **M1 fixed & CLOSED**: succeeded; 3 units / 3 mapped / 3 admitted / 3 committed; 3 `_imgs` objects in MinIO |
| large DOCX | `be39587fdbef49848107bf6cfcd401c1` | failed; LLM output truncated at max_tokens=16000 |
| 75KB DOCX | `8c8f7601dd6f40e18b92943e8f8b095f` | failed (attempts=3) |
| D7 PDF regression | `16d61a530c4c4f8bb5f676e461b6f208` | succeeded; 14 units / 14 mapped / 12 admitted; 0 map_failed / 0 rollback |
| D7 text-image regression | `9134985cf21f4886bb4251682351510a` | succeeded; 3 units / 3 mapped / 3 admitted / 2 committed / 1 revision_added; 0 rollback |
| Formal publication + Student API + DT Practice | Q `dba45700-6ecc-4306-a8af-97e345e791a8` / R `32ebb8ac-a9d7-44f0-b16b-2a2be8ef23c9` | `PENDING_REVIEW/UNPUBLISHED` → `APPROVED/PUBLISHED` via formal `approve_revision` → `publish_revision` → `append_state_snapshot`; Student API HTTP 200; Practice submit HTTP 200; attempt `c02-acceptance-image-1` persisted, `ungraded`/`needs_review`, no fabricated answer key |

## Idempotency / persistence / recovery

- Duplicate PDF with same subject returned existing task (`idempotent_reuse=true`).
- MinIO raw + manifest + source + run_summary objects verified.
- Restart requeued an interrupted running task (`attempts` increment).
- No automatic approval/publication of AI candidates.

## Residual limitations

- **Failure/recovery matrix: 2 OPEN cells retained** — (1) Admission failure + transaction rollback isolation test; (2) true worker timeout boundary test.
- M1 figure-image `image_assets` gap: **CLOSED** (see retest task `572ce25a…`); D7 regression: PASS WITH LIMITATIONS.
- Known failures retained as-is: large DOCX `be39587f…` (LLM truncation), 75KB DOCX `8c8f7601…` (failed, attempts=3), old image task `ca85ef5e…` pre-M1 (superseded).
- New admitted AI candidates remain `pending_review / unpublished`; only the designated test question was formally approved/published.
- **MIMO overall final review performed: `PASS WITH DOCUMENTED LIMITATIONS`** (`MIMO_C02_RUNTIME_OVERALL_FINAL_REVIEW.md`); Owner accepted Option A.
- **Production Ready / Production Deployed = NO.**

## Boundary

Historical `aitutor-production` untouched/running; Windows 8668 untouched; no destructive production action.

Git solidification for this task (completed 2026-12-27): Root `a0489cdb764b7ac25bbb34f6230a63325bbf5951` and Preprocessing `a664641270158851c713b166a07de502e594219e` pushed and remote-verified; see `C02_GIT_SOLIDIFICATION_TASK_REPORT.md`.

> Governance baseline document — solidified in task `AITUTORS-UNIFIED-ARCHITECTURE-GOVERNANCE-DOCUMENTS-SOLIDIFICATION-01` (2026-12-27). Status remains `ACCEPTED WITH DOCUMENTED LIMITATIONS`; Production Ready / Deployed = NO; the 2 OPEN cells remain OPEN.
