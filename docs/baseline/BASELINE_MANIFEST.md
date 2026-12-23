# AITutors Phase A Baseline Manifest

- Status: **BASELINE CANDIDATE — not Owner-accepted; not a production baseline**
- Date: 2026-12-24
- Task: `AITUTORS-PHASE-A04-UNIFIED-BASELINE-PINNING-AND-MANIFEST-01`
- Authority: Owner Phase A authorization (local commits allowed; remote Push prohibited)
- This manifest is committed in the A-04 root commit. Because a Git commit cannot contain its own SHA, the A-04 commit ID is recorded in `A04_UNIFIED_BASELINE_REPORT.md` and in the commit log. The root code baseline commit is `cf18b1f4c85f820f7354db2346df693ef705b213`.

## 1. Repository and version pinning

| Component | Repository | Branch | Commit | Parent / base |
|---|---|---|---|---|
| AITutors / QCore root code baseline | `kurt-wong/AITutors` | `baseline/phase-a-qcore` | `cf18b1f4c85f820f7354db2346df693ef705b213` | `5f892dd98a406db31b0d1da95181bb0290a9d276` |
| AITutors / QCore A-04 manifest gitlink pin | same root commit tree | `baseline/phase-a-qcore` | A-04 commit (ID recorded in report) | `cf18b1f4c...` |
| DeepTutor | `kurt-wong/DeepTutor` | `baseline/phase-a-deeptutor` | `925c69b9f891890bed112f5a97c33760fdafbf49` | `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654` |
| Preprocessing | `kurt-wong/Aitutors-preprocessing` | `baseline/phase-a-preprocessing` | `e3636c2088cfbcf905a433c240d17555a407d2c1` | `8c77e6ca10f1ef04df3433662d049f8c4ac3aa75` |

**Gitlinks (Root tree):**

```
160000 commit 925c69b9f891890bed112f5a97c33760fdafbf49  DeepTutor
160000 commit e3636c2088cfbcf905a433c240d17555a407d2c1  Preprocessing
```

- The original dirty worktrees were not used as submodule source or baselines.
- All three candidate commits are local only; **no remote Push** was executed.
- A-01/A-02/A-03 remain candidates with MIMO node verdicts `PASS WITH DOCUMENTED LIMITATIONS`; they are not Owner-accepted production baselines.

## 2. API and contract versions

| Contract | Version / identity | Notes |
|---|---|---|
| QCore Student API | FastAPI title `qcore-student-api`, version `0.1.0` | Routes `/student/questions`, `/student/questions/{id}`, `/student/identity/high-frequency`, `/student/questions/{id}/identity`, `/internal/published/{id}` |
| QCore internal Paper Library API | Unversioned path prefix `/internal/paper-library`; pinned by QCore SHA | Endpoints list/get/by-sha/create/question-links; `X-Aitutors-Internal-Token`; QCore DB schema `aitutors_library` |
| DeepTutor Paper Library client | `deeptutor/services/paper_library.py` at `925c69b9f...` | HTTP client only; no QCore PostgreSQL direct path; MinIO paper object access |
| QCore/Preprocessing Admission contract | `question_core.contracts.v1`; `strict_adapter.admission`, `strict_adapter.ingest`, `strict_adapter.mapper` | Preprocessing `exam_import/candidate.py` + `batch.py` pin; in-process QCore Admission; no parallel HTTP ingestion channel |
| DeepTutor LML access | `deeptutor/learning/lml.py`, `tools/teaching_material.py`; `LEARNING_MATERIAL_DB_URL` | Isolated LML DB only; not QCore question DB |
| Retrieval interface | Root `Knowledge Intelligence/Retrieval/server.py` / DeepTutor `AITUTORS_RETRIEVAL_URL` | Host/port env support present; NAS cross-container acceptance remains B-02/C-02 |

A-04 paired test evidence: `.workspaces/phase-a/evidence/a04/A04-paper-library-contract.txt` — **3 passed, no skip**, with `DEEPTUTOR_ROOT` explicitly set to the A-02 worktree and the actual QCore FastAPI router running over HTTP against in-memory fake DB/MinIO. That test is a minimal interface check only, not full token/auth/production acceptance.

Admission contract evidence: `.workspaces/phase-a/evidence/a04/A04-admission-contract.txt` — imports resolve to the A-01 QCore worktree; `admit_unit`, `admit`, `persist_mapping`, `MappingContext` and `UnitMapping` signatures exist and match. No formal Admission was executed.

## 3. Environment and dependencies

- Python runtime used for tests: 3.12.9 (DeepTutor `.venv`).
- Key Python packages observed: FastAPI 0.162.0; Uvicorn 0.54.0; httpx 0.28.1; boto3 1.43.126; psycopg2 2.9.13; pydantic 2.14.3.
- Node 24.21.0 / npm 11.19.1; DeepTutor release 1.7.3; DeepTutor web package version 1.0.0.
- Web build: `npm run typecheck` passed; `server-health.spec.ts` 6 tests passed; `npm run build` exit 0. Build used an untracked junction to the existing `node_modules`; a test-only synthetic `data/user/settings/main.yaml` was used in the isolated worktree. Neither is part of this baseline commit.
- These are the verified execution-environment versions, not a newly generated lockfile for every transitive dependency. Pin/closure work remains part of normal release/build verification.

## 4. Test evidence (actual results)

| Node | Check | Result |
|---|---|---|
| A-01 | QCore existing Student API/identity tests | 25 passed |
| A-01 | New Paper Library route/token and paired tests | 3 passed (with `DEEPTUTOR_ROOT` set) |
| A-02 | Selected changed/practice/sqlite/student-paper/P1-related tests | 446 passed, 1 skipped, 11 subtests passed |
| A-02 | Web typecheck / server-health / build | pass / 6 passed / exit 0 |
| A-03 | Narrowed retained 3 tests | 37 passed |
| A-03 | Additional targeted regressions | 40 passed |
| A-03 | QC/rule regressions | 20 passed, 5 skipped |
| A-03 | 12 `exam_import` imports | 12/12 OK |
| A-03 | TLS/magic targeted verification | pass (default `verify` True; JPEG/PNG/GIF/WEBP/TIFF-LE/TIFF-BE/BMP accepted; random rejected) |
| A-03 | Admission contract check | OK |
| A-04 | Paper Library paired HTTP contract | 3 passed, no skip |
| A-04 | Admission contract / direct-QCore-DB scan | OK / only isolated LML psycopg2 paths found in DeepTutor |

Evidence directory: `.workspaces/phase-a/evidence/pre/` and `.workspaces/phase-a/evidence/a04/`. The results are DSH evidence; the MIMO reviews do not claim to have re-executed every suite.

## 5. Included changes / exclusions

- Root: A-01 formalized QCore Paper Library API + student API registration, Retrieval env host/port, accepted startup scripts, and minimal route/paired tests.
- DeepTutor: 52 accepted tracked changes plus accepted untracked service modules, student-paper package, tests and web readiness assets; QCore HTTP Paper Library client; no direct QCore DB path.
- Preprocessing: 4 functional tracked changes; 12 `exam_import` modules; 3 retained tests.
- **Excluded from A-03:** `test_chapter_build_isolated.py`, `test_chapter_guards.py`, `test_ocr_tls_guard.py`, their historical Knowledge Foundation dependencies (`chapter_build.py`, `chapter_guards.py`, `_ocr_work/ocr_parts.py`), absent `pilot`, and historical data/paths. These are deferred, not deleted or deprecated.
- **Excluded from Preprocessing A-03:** `pac_ocr_runner.py` and its new `~/.aitutors/ocr_token` fallback; the pre-existing `batch_convert_pdf.py` local-token fallback remains unchanged and is B-06 debt.
- Excluded from root/DeepTutor: 23 historical Infrastructure scripts, historical reconciliation test, P1-only variants (CSRF/relative paths), scratch/locks, runs, build/cache artifacts, user data, and dirty docs/OD-25.
- No Knowledge Foundation historical code/data, `pilot`, data fixtures or production DB/MinIO objects were introduced by A-03.

## 6. Known security and functional limitations (must remain visible)

- Paper Library API token behavior is **not production hardened**: `_require_internal_token` only enforces when `AITUTORS_INTERNAL_TOKEN` is non-empty; the Windows process environment for internal tokens was not verified. No full token rotation/provisioning/fail-closed policy in A-04; B-01/C-01.
- `_ensure_schema()` has a database schema-creation side effect; it was not exercised against production. Production security/behavior remains B-01/C-01.
- `batch_convert_pdf.py` pre-existing local-token fallback is still present (B-06); `pac_ocr_runner` new fallback is excluded.
- Retrieval NAS cross-container binding is not solved by A-04; B-02/C-02.
- Windows 8668 host-service lifecycle/startup reliability is not solved by A-04; B-04.
- Native JPG/TIFF/BMP full multi-format and Composite acceptance remains B-05; only existing DOC/DOCX/PDF paths are in this baseline.
- NAS MinIO historical object-level verification (including the 621→661 question) remains D-01/unresolved; no cleanup.
- The A-03 excluded OCR TLS test is **not** evidence of full OCR security; targeted TLS/magic verification is limited.
- No remote Push; remote recovery from a fresh clone is not yet verified because the local candidate commits are not on the remotes. Local SHA reachability/gitlinks are verified.
- No production acceptance, image build, deployment, data migration or P3 promotion is implied.

## 7. Protection and next steps

- Windows QCore production data, NAS QCore data, the 498 T8 questions, DeepTutor SQLite/Notebook/Practice/Mastery, LML, MinIO and orphan objects, originals, OCR/Admission evidence and backups remain untouched.
- No remote Push, production/NAS/container/image/config operation, data migration, cleanup or deletion was performed for this manifest.
- P2 remains **NOT AUTHORIZED**; P3 remains **BLOCKED**; Windows 8668 remains the sole production entry.
- Follow-ups: B-01 API/Auth, B-02 Retrieval, B-03 P1 variants, B-04 Windows lifecycle, B-05 native multi-format, B-06 OCR token policy; C-01 Windows validation; C-02 NAS candidate rebuild/re-acceptance; D-01 data protection verification. A-04 MIMO review and Owner acceptance remain required.

## 8. Recovery anchors

Local branches: `baseline/phase-a-qcore` (root), `baseline/phase-a-deeptutor` (DeepTutor), `baseline/phase-a-preprocessing` (Preprocessing). The three commits above are the candidate component versions; the root A-04 commit pins both submodule gitlinks. Original `main` checkouts and their dirty worktrees remain preserved and are not part of this baseline.
