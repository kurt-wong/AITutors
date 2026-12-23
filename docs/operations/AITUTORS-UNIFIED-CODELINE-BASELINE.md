# AITUTORS Unified Codeline Baseline

Date: 2026-12-22
Task: AITUTORS-ACCEPTED-WORKSPACE-INTEGRATION-WINDOWS-BASELINE-AND-NAS-P3-CANDIDATE-VALIDATION-01

## Implementation commit layer (per repository)
| Project | Repository | Branch | Commit SHA | Status |
|---|---|---|---|---|
| AITutors / QCore | kurt-wong/AITutors | main | b744c6ba011ed1c82dd0f43cb546fb976450f2a2 | pushed; QCore accepted changes |
| Preprocessing | kurt-wong/Aitutors-preprocessing | main | 8c77e6ca10f1ef04df3433662d049f8c4ac3aa75 | pushed; pairing SHA duplicate detection |
| DeepTutor | kurt-wong/DeepTutor | aitutor/deeptutor-integration | 7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654 | NO CODE CHANGE REQUIRED (no changes committed/pushed) |

## Unified baseline commit
- This file is committed in AITutors root in a separate commit after the implementation commits.
- It references the three implementation/current SHAs above; baseline commit SHA is the new root commit produced by this commit.

## Verified runtime versions
- Python (DeepTutor venv): 3.12.9
- PostgreSQL local isolated engine: 16.15
- Redis: 8.10.1
- MinIO: RELEASE.2025-09-07T16-13-09Z (commit 07c3a429bfed433e49018cb0f78a52145d4bedeb)
- Docker: 29.7.2
- DB9 schema: QCore SQLAlchemy metadata bootstrap (14 tables); no Alembic revision chain applied. DB9 is a local isolated baseline; DB29/DB31 historical read-only baselines unchanged.

## Contract / tests
- QCore overlay tests after integration: 62 passed, 11 skipped (composite business model, answer pending, mapper structure, D9 identity).
- Preprocessing pairing.py includes SHA duplicate detection/filter helper; original Pairing.py was untracked before integration and preserved in workspace backup.
- No DeepTutor source changes; QCore Student API boundary retained.

## Limitations
- 16 map_failed, 2 excluded-duplicate audit UNRESOLVED, 008-b002 L1501 unresolved; 8 semantic metrics NOT EXECUTED; historical prompt/monetary cost NOT_MEASURABLE; DB9 idempotency accepted for 189-package set; no production/NAS deployment performed yet.

## Deployment assets versioning (2026-12-22)
- Formal NAS deployment assets commit: `29bdb8cb220847490b1221a0a6fafeff112778a2` (18 files under `Infrastructure/deploy/nas/`; `.build/` excluded).
- Three code SHAs remain:
  - AITutors/QCore `b744c6ba011ed1c82dd0f43cb546fb976450f2a2`
  - Preprocessing `8c77e6ca10f1ef04df3433662d049f8c4ac3aa75`
  - DeepTutor `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654`
- DeepTutor build context is assembled from the fixed `7dab9a07...` clean source worktree by `Infrastructure/deploy/nas/scripts/prepare_build_context.py`; no second DeepTutor source copy is stored in root repo.
- Historical P1 build definition relationship: **HISTORICAL BUILD DEFINITION — PROVENANCE PARTIALLY VERIFIED** (asset files exist and correspond to the NAS compose/Dockerfile layout; no stronger historical build receipt found in the searched evidence).
- New deployment asset commit is separate from the code implementation commits; current root baseline docs commit follows it.

## Deployment asset fixes and NAS P3 Candidate validation (2026-12-23)
- Three implementation code SHAs remain unchanged:
  - AITutors/QCore `b744c6ba011ed1c82dd0f43cb546fb976450f2a2`
  - Preprocessing `8c77e6ca10f1ef04df3433662d049f8c4ac3aa75`
  - DeepTutor `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654`
- Deployment-asset fix commits (AITutors `main`, pushed to `origin/main`):
  - `16a683a7f80e3b6f9923b798e48f5e14ec9524b8` — DeepTutor image build: restore `psycopg2-binary==2.9.12` required by fixed-SHA `paper_library.py`; normalize CRLF on entrypoint/supervisor config at image build; `.gitattributes` for LF-preserving NAS assets.
  - `17521765ce42d5f29da3bf7f1440511bcb8f194f` — Core image build: restore `python-multipart`, `Teaching Script Compiler/schema` copy and Retrieval `.index` symlink; gateway readiness check changed to `/health/ready` (fixed DeepTutor SHA has `/health/ready` and lacks `/api/health`).
- Root cause of the failed `baseline-e502` deployment: fixed SHA `7dab9a07` imports `psycopg2` in `deeptutor/services/paper_library.py`, but the deployment Dockerfile omitted `psycopg2-binary`; backend died at import so port 18010 never listened; frontend reported `ECONNREFUSED 127.0.0.1:18010`. CRLF from `core.autocrlf=true` clean checkouts was also normalized.
- Candidate images (tag `baseline-e502`, all containers healthy):
  - `aitutor-core:baseline-e502` = `sha256:fdb5ae6424495d7e9bcd7195fad11c5d4226fb6c84b31664264a9d5dfe20b54a`
  - `aitutor-deeptutor:baseline-e502` = `sha256:0d084c3d18b217b6b85976f58debb7b459afd9993938f4e70545d2953b0794f9`
  - `aitutor-runner:baseline-e502` = `sha256:c9cd40cf67376de1ee35de882d8c687b906405967b0460bab6e84107bdade96b`
- NAS P3 Candidate deployment, isolated 189-package functional acceptance (run 1 equals DB9 baseline; run 2 idempotent: 0 committed / 0 revision / 6,274 skipped_duplicate), data reconciliation and P1 rollback drill completed on 2026-12-23. Full evidence: `docs/operations/NAS-P3-CANDIDATE-DEPLOYMENT-AND-ACCEPTANCE-REPORT.md`; MIMO review pending.
- Documented baseline limitation: historical `aitutor-deeptutor:p1` contained uncommitted DeepTutor working-tree changes and is not identical to fixed SHA `7dab9a07`; the new Candidate image is built strictly from `7dab9a07` + deployment assets. MIMO/Owner decision pending.
- P3 remains BLOCKED; no production switch; Windows 8668 remains the sole authoritative production entry.
