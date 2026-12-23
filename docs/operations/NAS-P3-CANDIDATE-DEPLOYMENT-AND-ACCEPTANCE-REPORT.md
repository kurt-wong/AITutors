# NAS P3 Candidate Deployment and Functional Acceptance Report

Date: 2026-12-23 (Asia/Shanghai)
Task:
- `AITUTORS-ACCEPTED-WORKSPACE-INTEGRATION-WINDOWS-BASELINE-AND-NAS-P3-CANDIDATE-VALIDATION-01`
- `AITUTORS-NAS-P3-CANDIDATE-DEPLOYMENT-FUNCTIONAL-ACCEPTANCE-AND-MIMO-REVIEW-01`

Executor: DSH
Independent review: MIMO — **PENDING** (read-only package: `NAS-P3-CANDIDATE-MIMO-REVIEW-PACKAGE.md`)
Final authority: Owner
Current delivery status: **FUNCTIONAL ACCEPTANCE EVIDENCE COMPLETE — PENDING MIMO INDEPENDENT REVIEW**
P3 status: **P3 BLOCKED** (no production switch; Windows 8668 remains the sole authoritative production entry)

## 1. Scope and safety boundaries

- Authorized NAS path: `/volume1/AITutor/` only. Candidate target: `/volume1/AITutor/production/`, Compose project `aitutor-production`, port `18687`.
- P2 (`aitutor-p2-staging`), Windows 8668, Windows formal database, NAS DB29/31/6/9, and the existing 498-question dataset were not modified.
- No production switch, no `docker compose down -v`, no data-volume deletion/recreation, no old P1 image/backup deletion, no other NAS shares or Docker Socket mounts.
- No NAS secret values are written to this report or to Git.

## 2. Root cause of the failed `baseline-e502` DeepTutor deployment

Previous symptom: `Aitutor-deeptutor` started but the frontend returned `connect ECONNREFUSED 127.0.0.1:18010`; Gateway returned 500.

Diagnosis on the rebuildable fixed baseline:

1. The fixed DeepTutor SHA `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654` has `deeptutor/services/paper_library.py:16 import psycopg2`.
2. The new deployment Dockerfile (commit `29bdb8cb`) omitted the `psycopg2-binary==2.9.12` install that the historical P1 build definition contained.
3. Result: the backend process failed during `deeptutor.api.main` import (`ModuleNotFoundError: No module named 'psycopg2'`) and never listened on `18010`; the Next.js frontend (3782) was up and failed its backend calls with `ECONNREFUSED 127.0.0.1:18010`.
4. The clean-checkout build context was also affected by global `core.autocrlf=true`: `entrypoint.sh` and `supervisord.conf` were CRLF in the build context. `entrypoint.sh` had previously been fixed manually; `supervisord.conf` was still CRLF.

Additional regressions found in the same deployment-asset set while validating the fixed baseline:

5. Core image omitted `python-multipart` (P1 build definition had it) → TSC process crashed at FastAPI route analysis: `Form data requires "python-multipart" to be installed`.
6. Core image omitted `Teaching Script Compiler/schema` copy and the Retrieval `.index -> /app/retrieval-index` symlink that the P1 build definition had.
7. Gateway healthcheck used `/api/health`, which the fixed DeepTutor SHA does not expose (P1's newer uncommitted code did). The fixed SHA exposes `/health/ready` (proxied to backend through the frontend) → returning 200; `/api/health` → 404. The gateway repeatedly became unhealthy because of this path mismatch.

All fixes are deployment-asset fixes. The three implementation SHAs were not changed.

## 3. Fixed code baseline and deployment asset commits

Implementation / baseline SHAs (unchanged):

| Project | Branch | Commit |
|---|---|---|
| AITutors / QCore | `main` | `b744c6ba011ed1c82dd0f43cb546fb976450f2a2` |
| Preprocessing | `main` | `8c77e6ca10f1ef04df3433662d049f8c4ac3aa75` |
| DeepTutor | `aitutor/deeptutor-integration` | `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654` |

New deployment-asset commits on AITutors `main` (pushed to `origin/main`):

| Commit | Change |
|---|---|
| `16a683a7f80e3b6f9923b798e48f5e14ec9524b8` | `Infrastructure/deploy/nas/deeptutor/Dockerfile`: restore `psycopg2-binary==2.9.12`; normalize CRLF on entrypoint and supervisor config at image build; add `Infrastructure/deploy/nas/.gitattributes` for LF-preserving NAS assets |
| `17521765ce42d5f29da3bf7f1440511bcb8f194f` | `Infrastructure/deploy/nas/core/Dockerfile`: restore `python-multipart`, `Teaching Script Compiler/schema` copy and Retrieval `.index` symlink; `prepare_build_context.py` copies the TSC schema; gateway readiness path changed from `/api/health` to `/health/ready` in NAS Compose assets |

### Historical P1 image provenance finding (documented limitation, not changed here)

The historical `aitutor-deeptutor:p1` image does **not** equal fixed SHA `7dab9a07`: it contained uncommitted DeepTutor working-tree changes (52 dirty files; e.g. `paper_library.py` using the QCore internal API instead of `psycopg2`, `/api/health`, CSRF guard). File-hash comparison: P1 image matched 19 of 52 currently dirty files directly and had context-specific additions (e.g. CSRF middleware). The new Candidate image is built strictly from `7dab9a07` plus deployment assets, as required. Consequences: the fixed SHA lacks `/api/health` and some newer P1 working-tree features; `paper_library.py` at this SHA expects direct PostgreSQL connection via `QCORE_DATABASE_URL`, which the NAS DeepTutor environment intentionally does not provide. This is a baseline-scope decision for MIMO/Owner; the three code SHAs were not altered.

## 4. Image build provenance and digests

Clean worktrees used (no dirty workspace in any build context):

- Root commit `16a683a7` + clean DeepTutor worktree `7dab9a07` → DeepTutor context `context-deeptutor-16a683a`. Verified: 2,711 context source files, 0 mismatches, 0 extra vs `7dab9a07`; runtime files match root commit `16a683a7`.
- Root commit `17521765c` → core context `context-core-1752176`; no diff in `Question Core`, `Teaching Script Compiler`, `Knowledge Intelligence` between `b744c6b` and `17521765c`.
- Preprocessing validation used clean worktree at `8c77e6c`.

NAS candidate images (tag `baseline-e502`):

| Image | Image ID | OCI revision label | Deployment-assets label | Local tar SHA-256 |
|---|---|---|---|---|
| `aitutor-core:baseline-e502` | `sha256:fdb5ae6424495d7e9bcd7195fad11c5d4226fb6c84b31664264a9d5dfe20b54a` | `b744c6ba011ed1c82dd0f43cb546fb976450f2a2` | `17521765ce42d5f29da3bf7f1440511bcb8f194f` | `0576443282f3ec18da0778ded2045efd98977bf22683094e216d60a554da85de` |
| `aitutor-deeptutor:baseline-e502` | `sha256:0d084c3d18b217b6b85976f58debb7b459afd9993938f4e70545d2953b0794f9` | `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654` | `16a683a7f80e3b6f9923b798e48f5e14ec9524b8` | `70684eaf16a746a5f2eb6776f6bb799621ca96772a2bde1ffa31b9b0e431ecfd` |
| `aitutor-runner:baseline-e502` | `sha256:c9cd40cf67376de1ee35de882d8c687b906405967b0460bab6e84107bdade96b` | `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654` | (not set by this continuation) | (existing verified bundle) |

All three carry `org.opencontainers.image.version=nas-p3-e502`. Locally built images have no `RepoDigests`; content identity is the Image ID plus exported tar SHA-256 above. The superseded broken DeepTutor image (`sha256:138bce6989419d5376abd9968f8bee2b77dd7ee5f31496b78f396a760f2671a1`) was replaced by loading the fixed tar under the same tag; the superseded broken core image (`sha256:a239f2485a2a0f39356a4dc8cbf1ca868c17ab74333fda5aed8d3f5c3879f504`) was replaced likewise.

Running container ↔ image consistency at final Candidate state:

| Container | Running image | Running image ID |
|---|---|---|
| `Aitutor-core` | `aitutor-core:baseline-e502` | `sha256:fdb5ae64…20b54a` |
| `Aitutor-deeptutor` | `aitutor-deeptutor:baseline-e502` | `sha256:0d084c3d…794f9` |
| `Aitutor-runner-admin` / `Aitutor-runner-jojo` | `aitutor-runner:baseline-e502` | `sha256:c9cd40cf…de96b` |
| `Aitutor-gateway` | `nginx:1.27-alpine` | `sha256:6769dc3a…50ea` |
| `Aitutor-postgres` | `postgres:16.15` | `sha256:ba07bdb1…e381` |
| `Aitutor-minio` | `quay.io/minio/minio:RELEASE.2025-09-07T16-13-09Z` | `sha256:69b2ec20…93a9` |
| `Aitutor-redis` | `redis:8.10.1-alpine` | `sha256:d1e21a26…94ad` |

## 5. Pre-deployment backups and migration compatibility

Pre-deployment backups (all under `/volume1/AITutor/production/backups/`):

| Artifact | Size (bytes) | SHA-256 |
|---|---|---|
| `qcore_six_subject_accept_01_pre_p3_e502_r1.dump` | 566,415,618 | `6f9c9e166903dc269df86b665034930001faacc4efe7036f17f305a2ecfc4fe1` |
| `qcore_dev_test_pre_p3_e502_r1.dump` (LML) | 12,909,816 | `96e93812300118ceceb49929a42a86f79ebc52d5b14557d1371599349d81cfd6` |
| `docker-compose.pre-p3-e502-r1.yml` | 10,219 | `82fb8282594eb067813a2961c631941ac1984b894bacfa5daa7897020d83b50a` |
| `aitutor.env.pre-p3-e502-r1` | 1,804 | `dc42e25a4e572ee272e9147d6a0689638a875fbb32e3f067d42b9a0bec6c2065` |
| `deep-tutor.pre-p3-e502-r1.tar.gz` (container quiesced during tar) | 400,045,609 | `807d46ae3c365a86b70d7a1b0bf792957398cb28b3b0270cf7aefae63b81bfff` |

- `pg_restore -l` verification: QCore dump TOC readable (137 TOC entries; archive DB `qcore_six_subject_accept_01`); LML dump readable (127 TOC entries; DB `qcore_dev_test`).
- `qcore_dev_test_pre_p3_e502_r1.dump` restored to an isolated scratch DB and exact row counts matched the live LML DB (then scratch DB dropped).
- Original earlier backups (`aitutor.env.pre-p3-e502`, `docker-compose.pre-p3-e502.yml`, `qcore_six_subject_accept_01_pre_p3_e502.dump`, P1 images) were retained. The earlier env backup and r1 env backup differ only by a CR on the `AITUTOR_VERSION=p1` line; values are identical.
- Candidate config snapshot saved as `docker-compose.p3-e502-candidate.yml` (`0f27dee45714c25c0d39314f3690438f7f3fc1758abf0aebbf2416bd975362ca`) and `aitutor.env.p3-e502-candidate` (`6c084b032b78413256400019e108d40d0ef178c52146afa4684483e78ded463f`).
- Migration compatibility: QCore startup path has no automatic DDL/Alembic invocation (no `create_all`/`alembic upgrade` in the running Student API startup; `student_api_server.py` only reads configuration and starts uvicorn). The isolated test DB schema was bootstrapped explicitly from the candidate core image via `Base.metadata.create_all` (14 tables). DeepTutor startup runs its existing idempotent data migrations against the mounted data directory; no irreversible schema migration was required, and the full DeepTutor data directory was backed up with the container quiesced. Rollback was tested and passed (below).

## 6. Candidate deployment and health

- `AITUTOR_VERSION` set to `baseline-e502`; application services `core`, `deeptutor`, `runner-admin`, `runner-jojo` recreated from the baseline images; Gateway recreated to apply the readiness path change.
- Three NAS config differences preserved (not code):
  - `private_login_hosts` remains in `/app/DeepTutor/data/user/settings/auth.json` (mounted data).
  - Asset allowlist root remains `/app/qcore-assets/execution/asset_allowlist_175.json` with root `/app/qcore-assets/production/ocr` (same in P1 and candidate core supervisord).
  - `TSC_OCR_PROXY=` remains empty in `aitutor.env`.
- Final state: all 8 containers healthy (`Aitutor-core`, `Aitutor-deeptutor`, `Aitutor-runner-admin`, `Aitutor-runner-jojo`, `Aitutor-gateway`, `Aitutor-postgres`, `Aitutor-minio`, `Aitutor-redis`).
- Gateway: `/health/ready` → 200, `/api/auth/status` → 200, `/api/health` → 404 (expected for fixed SHA), `/internal` and `/internal/` → 404. Student API `GET /student/questions?limit=1&offset=0` → 200; `POST` → 405. Only Gateway publishes a port (`18687`); core has no published ports.

## 7. Functional acceptance on isolated data

Isolated namespace: PostgreSQL database `qcore_p3_candidate_accept_01` (created on the existing PostgreSQL instance, owned by `qcore_app`, 14 tables bootstrapped by the candidate core image). Test inputs under `/volume1/AITutor/production/acceptance/p3-candidate-e502/acceptance-189/`. No production DB was written.

189-package admission via candidate core image (`strict_adapter.generic_executor`, adapter `strict-adapter/0.2.0`), run 1 and run 2:

| Metric | Run 1 (`p3-candidate-accept-01-run1`) | Run 2 (`p3-candidate-accept-01-run2`) | Accepted DB9 baseline |
|---|---|---|---|
| papers | 189 | 189 | 189 |
| units_in | 6,290 | 6,290 | 6,290 |
| excluded | 0 | 0 | 0 |
| mapped | 6,274 | 6,274 | 6,274 |
| map_failed | 16 | 16 | 16 |
| admitted | 6,274 | 6,274 | 6,274 |
| not_admitted | 0 | 0 | 0 |
| persist_committed | 6,258 | 0 | 6,258 |
| persist_revision_added | 15 | 0 | 15 |
| persist_skipped_duplicate | 0 | 6,274 | 0 / 6,274 |
| paper_input_failed | 0 | 0 | 0 |

Post-run test DB counts: `qcore_questions=6,258`, `qcore_revisions=6,273`, `qcore_question_instances=6,274`, `qcore_state_history=6,273`, `qcore_candidates=6,274`, `qcore_asset_refs=2,468`. Multi-revision question groups = 15. Revision `question_type` distribution: single_choice 2,720; fill_blank 1,959; short_answer 1,472; essay 91; multi_choice 31. Composite payload revisions (`unit_type=composite_question`) = 862. All of these exactly match local accepted DB9 (`qcore_closeout_09`), verified read-only.

- Manifest / Mapper / Adapter / Admission: exercised end-to-end for all 189 accepted packages; totals and per-paper persistence equal the accepted DB9 baseline.
- Composite Standard A/B: 862 composite-question revisions and the full question-type distribution are identical between DB9 and the NAS test DB.
- Revision idempotency: second run of the identical package set committed 0, added 0 revisions, and skipped all 6,274 duplicates.
- File-level SHA dedup and Preprocessing multi-format pairing: direct validation against clean Preprocessing commit `8c77e6c` passed all assertions — duplicate SHA file pair dropped (8→7 files) with audit record; DOCX+PDF → `MATCHED_EXACT`; DOC+PDF → `MATCHED_EQUIVALENT`; PDF-only and DOCX-only groups preserved; distinct-SHA count in the multi-format group = 2.
- Multi-format input set: the 189 accepted packages cover T7 PDF (28), T7 DOCX (22) and T8 DOCX (141) per the accepted inventory.
- Student API read boundary: read-only endpoints only (POST→405), core not published; Gateway blocks `/internal` and `/internal/`; existing question read returns data.
- Scope limitation: the image-format (JPG/TIFF/BMP) full OCR pipeline was not re-executed in this NAS candidate run; Preprocessing is not a deployed runtime service and the accepted multi-format artifacts were reused. This is left for MIMO/Owner evaluation.

## 8. Data reconciliation and isolation proof

- QCore production DB `qcore_six_subject_accept_01`: before and after identical — questions 229,004; revisions 246,662; instances 229,004; state_history 751,329; candidates 230,204; asset_refs 56,276.
- LML DB `qcore_dev_test`: exact counts equal the pre-deployment dump restored to a scratch DB — material 193; material_unit 13,817; material_chunk 20,440; material_kfc_link 8; material_ocr_run 31; material_relation 1; material_unit_relation 10.
- Redis: DBSIZE 0 before and after.
- MinIO: before 621 files / 8,732,275,436 bytes; after 661 files / 8,732,474,687 bytes. Only `.minio.sys` housekeeping metadata (`.usage.json`, `.usage-cache.bin`, `.bloomcycle.bin`, `tmp`) was modified; no bucket object writes are evidenced.
- Compose/env changes are limited to `AITUTOR_VERSION`, the Gateway readiness path and the recorded deployment-asset image builds; P2, Windows 8668, DB29/31/6/9 and existing 498 were not touched.

## 9. Rollback validation and final state

Rollback drill:

1. Restored original Compose (`docker-compose.pre-p3-e502-r1.yml`) and env (`aitutor.env.pre-p3-e502-r1`, `AITUTOR_VERSION=p1`).
2. Recreated P1 application services and Gateway; all original P1 containers became healthy.
3. Verified old version still accesses persisted data: Gateway `/api/health` 200, `/api/auth/status` 200, `/health/ready` 200; DeepTutor `/api/health` 200; Student API 200; QCore/LML row counts unchanged.
4. Then restored the Candidate snapshot config (`docker-compose.p3-e502-candidate.yml`, `aitutor.env.p3-e502-candidate`), recreated Candidate services and Gateway, and re-verified all 8 containers healthy, Gateway `/health/ready` 200, Student API 200, and unchanged production data counts.

Final state: Candidate baseline-e502 stack running on NAS (all 8 healthy), ready for MIMO read-only review. P1 images and backups remain available for rollback. P3 remains BLOCKED and no production switch was performed.

## 10. Evidence index

Local workspace (`D:\Project\AITutors\.workspaces\p3-production-migration\round3\llm-multiformat\`):
- `nas-p3-build\build-core-1752176.log`, `nas-p3-build\build-deeptutor-16a683a.log`
- `nas-p3-build\context-core-1752176`, `nas-p3-build\context-deeptutor-16a683a` (build contexts)
- `nas-p3-build\aitutor-core-e502-1752176.tar(.sha256)`, `nas-p3-build\aitutor-deeptutor-e502-16a683a.tar(.sha256)`
- `nas-p3-build\make_acceptance_189.py`, `nas-p3-build\validate_preprocessing_pairing.py`
- `nas-p3-build\preprocessing-pairing-validation.json`
- `nas-p3-build\acceptance-evidence\run1-summary.json`, `run2-summary.json`

NAS (`/volume1/AITutor/production/`):
- `backups/pre-p3-e502-r1.sha256`, `qcore_six_subject_accept_01_pre_p3_e502_r1.dump`, `qcore_dev_test_pre_p3_e502_r1.dump`, `deep-tutor.pre-p3-e502-r1.tar.gz`, `docker-compose.pre-p3-e502-r1.yml`, `aitutor.env.pre-p3-e502-r1`, `docker-compose.p3-e502-candidate.yml`, `aitutor.env.p3-e502-candidate`
- `acceptance/p3-candidate-e502/acceptance-189/out/run1/run_summary.json`, `run2/run_summary.json`
- PostgreSQL test DB `qcore_p3_candidate_accept_01`

Git: AITutors `main` contains the two deployment-asset fixes above (`16a683a7`, `17521765c`); a subsequent documentation commit carries this report, the baseline update and the MIMO review package. Three implementation code SHAs unchanged.

## 11. Open items for MIMO / Owner

1. Independent read-only review of image provenance, backups, isolated acceptance results, data reconciliation and rollback evidence.
2. Decide whether the fixed DeepTutor SHA `7dab9a07` (older than the historical P1 working tree; lacks `/api/health` and newer uncommitted features) is acceptable as the unified baseline, or whether a future authorized task should commit the accepted DeepTutor workspace changes as a new DeepTutor SHA and rebuild. This report does not change code SHAs.
3. Decide P3 promotion/rollback policy; P3 remains BLOCKED and no production switch is authorized by this report.
4. Confirm whether the image-format preprocessing path needs a separate acceptance run in a future task.
