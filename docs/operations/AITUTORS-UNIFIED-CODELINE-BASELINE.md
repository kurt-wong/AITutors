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
