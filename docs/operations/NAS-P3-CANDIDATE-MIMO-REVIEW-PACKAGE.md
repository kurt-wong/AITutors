# NAS P3 Candidate — MIMO Independent Read-Only Review Package

Date: 2026-12-23 (Asia/Shanghai)
Reviewer: MIMO (independent, read-only)
Executor report: `docs/operations/NAS-P3-CANDIDATE-DEPLOYMENT-AND-ACCEPTANCE-REPORT.md`
Status: **PENDING MIMO REVIEW — DSH does not self-sign PASS; P3 remains BLOCKED; no production switch.**

## 1. Review scope

Verify independently, without modifying NAS data/containers or any production/P2/Windows environment:

1. Fixed code SHAs and deployment-asset fix commits/provenance.
2. Candidate image build provenance (clean fixed-commit contexts, OCI labels, image IDs, tar SHA-256).
3. Pre-deployment backups and their integrity.
4. Migration compatibility conclusion.
5. Isolated functional acceptance results and data-isolation proof.
6. Running Candidate health and version consistency.
7. Rollback drill evidence (P1 compatibility with persisted data) and final Candidate state.
8. Open baseline question: fixed DeepTutor SHA `7dab9a07` vs historical P1 working-tree code.

Access (authorization already granted by Owner): SSH to NAS `kurt@192.168.0.100` port 99 using the established deployment key; only `/volume1/AITutor/`. Docker commands require `sudo -n /usr/local/bin/docker`. Stay read-only for review.

## 2. Fixed baseline and fix commits

| Item | Value |
|---|---|
| AITutors/QCore SHA | `b744c6ba011ed1c82dd0f43cb546fb976450f2a2` |
| Preprocessing SHA | `8c77e6ca10f1ef04df3433662d049f8c4ac3aa75` |
| DeepTutor SHA | `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654` |
| Deployment-asset fix commit 1 | `16a683a7f80e3b6f9923b798e48f5e14ec9524b8` (DeepTutor psycopg2 + LF normalization) |
| Deployment-asset fix commit 2 | `17521765ce42d5f29da3bf7f1440511bcb8f194f` (core deps/schema/index; gateway `/health/ready`) |
| Root baseline docs commits (prior) | `91b3c750cc2a4478194fb96e4600bcbac0796abb`, `29bdb8cb220847490b1221a0a6fafeff112778a2`, `e502355cf6e65f987ebc949c8774613e4cd412bd` |

GitHub: `kurt-wong/AITutors` branch `main` (verify remote head at least `17521765c`; a later docs commit may exist).

## 3. Image evidence to verify (read-only)

On NAS: `sudo -n /usr/local/bin/docker image inspect <tag>` and `docker ps --format '{{.Names}}\t{{.Image}}\t{{.Status}}' | grep Aitutor`.

| Tag | Expected Image ID | Expected OCI revision | Expected deploy-assets label |
|---|---|---|---|
| `aitutor-core:baseline-e502` | `sha256:fdb5ae6424495d7e9bcd7195fad11c5d4226fb6c84b31664264a9d5dfe20b54a` | `b744c6ba…2a2` | `17521765ce42d5f29da3bf7f1440511bcb8f194f` |
| `aitutor-deeptutor:baseline-e502` | `sha256:0d084c3d18b217b6b85976f58debb7b459afd9993938f4e70545d2953b0794f9` | `7dab9a07…654` | `16a683a7f80e3b6f9923b798e48f5e14ec9524b8` |
| `aitutor-runner:baseline-e502` | `sha256:c9cd40cf67376de1ee35de882d8c687b906405967b0460bab6e84107bdade96b` | `7dab9a07…654` | (not set) |

All three expected labels `org.opencontainers.image.version=nas-p3-e502`. Running `Aitutor-core`, `Aitutor-deeptutor`, `Aitutor-runner-admin`, `Aitutor-runner-jojo` must resolve to the matching image IDs above.

Tar SHA-256 on NAS:
- `backups/aitutor-core-e502-1752176.tar` = `0576443282f3ec18da0778ded2045efd98977bf22683094e216d60a554da85de`
- `backups/aitutor-deeptutor-e502-16a683a.tar` = `70684eaf16a746a5f2eb6776f6bb799621ca96772a2bde1ffa31b9b0e431ecfd`

Build contexts and logs (Windows workspace `...\llm-multiformat\nas-p3-build\`):
- `context-deeptutor-16a683a` (2,711 source files vs DeepTutor `7dab9a07`: 0 mismatch/extra), `build-deeptutor-16a683a.log`
- `context-core-1752176`, `build-core-1752176.log` (no diff in code dirs from `b744c6b` to `17521765c`)
- `aitutor-deeptutor-e502-16a683a.tar(.sha256)`, `aitutor-core-e502-1752176.tar(.sha256)`

## 4. Backups to verify (read-only)

Under `/volume1/AITutor/production/backups/`, verify `sha256sum` and `pg_restore -l`:

| File | Expected SHA-256 |
|---|---|
| `qcore_six_subject_accept_01_pre_p3_e502_r1.dump` | `6f9c9e166903dc269df86b665034930001faacc4efe7036f17f305a2ecfc4fe1` |
| `qcore_dev_test_pre_p3_e502_r1.dump` | `96e93812300118ceceb49929a42a86f79ebc52d5b14557d1371599349d81cfd6` |
| `docker-compose.pre-p3-e502-r1.yml` | `82fb8282594eb067813a2961c631941ac1984b894bacfa5daa7897020d83b50a` |
| `aitutor.env.pre-p3-e502-r1` | `dc42e25a4e572ee272e9147d6a0689638a875fbb32e3f067d42b9a0bec6c2065` |
| `deep-tutor.pre-p3-e502-r1.tar.gz` | `807d46ae3c365a86b70d7a1b0bf792957398cb28b3b0270cf7aefae63b81bfff` |
| `docker-compose.p3-e502-candidate.yml` | `0f27dee45714c25c0d39314f3690438f7f3fc1758abf0aebbf2416bd975362ca` |
| `aitutor.env.p3-e502-candidate` | `6c084b032b78413256400019e108d40d0ef178c52146afa4684483e78ded463f` |

Original earlier backups (`aitutor.env.pre-p3-e502`, `docker-compose.pre-p3-e502.yml`, `qcore_six_subject_accept_01_pre_p3_e502.dump`, P1 images) must still exist.

## 5. Functional acceptance evidence

Isolated test DB: `qcore_p3_candidate_accept_01` on NAS PostgreSQL.
Expected row counts: questions 6,258; revisions 6,273; instances 6,274; state_history 6,273; candidates 6,274; asset_refs 2,468; multi-revision groups 15; composite_question revisions 862; question_type distribution single_choice 2,720 / fill_blank 1,959 / short_answer 1,472 / essay 91 / multi_choice 31.

Accepted admission summaries (copied locally and on NAS):
- NAS: `/volume1/AITutor/production/acceptance/p3-candidate-e502/acceptance-189/out/run1/run_summary.json` and `run2/run_summary.json`
- Local: `nas-p3-build\acceptance-evidence\run1-summary.json`, `run2-summary.json`
- Run1 totals: papers 189, units_in 6,290, mapped 6,274, map_failed 16, admitted 6,274, committed 6,258, revision_added 15, skipped_duplicate 0.
- Run2 totals: committed 0, revision_added 0, skipped_duplicate 6,274.
- Local accepted DB9 `qcore_closeout_09` was compared read-only and matches all counts/distributions above.

Preprocessing file-level SHA dedup + multi-format pairing evidence: `nas-p3-build\preprocessing-pairing-validation.json` (fixed commit `8c77e6c`; all assertions passed; 8→7 files with one duplicate dropped; MATCHED_EXACT DOCX+PDF; MATCHED_EQUIVALENT DOC+PDF; PDF_ONLY and DOCX_ONLY groups preserved).

Data reconciliation:
- QCore production DB `qcore_six_subject_accept_01`: questions 229,004; revisions 246,662; instances 229,004; state_history 751,329; candidates 230,204; asset_refs 56,276 — same before/after.
- LML DB `qcore_dev_test`: material 193; material_unit 13,817; material_chunk 20,440; kfc_link 8; ocr_run 31; relation 1; unit_relation 10; equal to pre-deployment dump restored to scratch DB.
- Redis DBSIZE 0. MinIO change limited to `.minio.sys` internal metadata (621→661 files; no bucket object writes evidenced).
- Production P2/Windows/DB29/31/6/9/498 untouched.

## 6. Health and boundary checks (read-only)

Expected while Candidate is deployed (`baseline-e502`):

- `docker ps`: all 8 Aitutor containers healthy.
- `curl http://127.0.0.1:18687/health/ready` → 200; `/api/auth/status` → 200; `/api/health` → 404 (fixed SHA has no such route); `/internal` and `/internal/` → 404.
- `docker exec Aitutor-core curl -s -o /dev/null -w '%{http_code}' 'http://127.0.0.1:8811/student/questions?limit=1&offset=0'` → 200; POST → 405.
- `docker port Aitutor-core` → empty; `Aitutor-gateway` → `18687`.
- `Aitutor-deeptutor` internal `http://127.0.0.1:18010/openapi.json` → 200 and `3782` → 307.

## 7. Rollback drill evidence

Rollback was executed 2026-12-23: original Compose + env + P1 images restored (`Aitutor-core/deeptutor/runner:baseline…` → `…:p1`); all P1 containers healthy; Gateway `/api/health` 200, `/api/auth/status` 200, `/health/ready` 200; DeepTutor `/api/health` 200; Student API 200; QCore/LML row counts unchanged. Candidate snapshot was then restored and all 8 containers re-verified healthy. P1 images and backups remain.

## 8. Open decisions for MIMO / Owner

1. Accept or reject fixed DeepTutor SHA `7dab9a07` as the unified baseline given the historical P1 image contained uncommitted working-tree code (52 dirty files; P1 had `/api/health`, QCore-API paper library, CSRF guard and other newer features; fixed SHA lacks them and its `paper_library.py` requires `QCORE_DATABASE_URL`).
2. Whether `psycopg2-binary` and core runtime restorations should be considered part of the fixed-SHA build definition (they are deployment-asset fixes, not code SHA changes).
3. Whether a future authorized task should commit accepted DeepTutor workspace changes as a new DeepTutor SHA and rebuild.
4. Whether the image-format preprocessing path needs a dedicated acceptance run.
5. P3 promotion decision; no production switch is authorized by this package.

## 9. Reviewer output requested

Provide a read-only verification verdict with separate findings for:
- Provenance/labels/digests
- Backups/migration compatibility
- Functional acceptance and isolation
- Data reconciliation
- Rollback compatibility
- Baseline discrepancy (fixed SHA vs P1 working tree)
- Any blocking defect or required follow-up

Do not treat this package or the Executor report as evidence by itself; verify the referenced artifacts/state directly.
