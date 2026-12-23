# NAS P3 Candidate Deployment Plan

Date: 2026-12-22
Target: NAS P3 Candidate = historical Compose project `aitutor-production` on port 18687 (Owner-confirmed identity).
Authorization: Candidate validation only; no production switch; Windows 8668 remains authoritative; NAS P2 untouched.

## Fixed code inputs
- AITutors/QCore implementation commit: `b744c6ba011ed1c82dd0f43cb546fb976450f2a2`
- Preprocessing implementation commit: `8c77e6ca10f1ef04df3433662d049f8c4ac3aa75`
- DeepTutor commit (no change): `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654`
- Unified baseline commit (root): `91b3c750cc2a4478194fb96e4600bcbac0796abb`
- Build source must be the fixed Git commits, not an uncommitted workspace or `:latest`.

## Existing target (pre-deployment evidence)
- Compose project `aitutor-production`; 8 running containers; config `/volume1/AITutor/production/deploy/compose/docker-compose.yml`.
- Current images: `aitutor-core:p1`, `aitutor-deeptutor:p1`, `aitutor-runner:p1`; image IDs recorded in NAS-P3-IDENTITY-VERIFICATION.md.
- Mounts are under `/volume1/AITutor/production/`; P2 project `aitutor-p2-staging` is separate and exited.
- Existing data/config/volumes must be preserved; no `docker compose down -v`, no reset/reinit.

## Build and deployment
1. Build `aitutor-core` from `Infrastructure/deploy/nas/core/Dockerfile` and `aitutor-deeptutor` from `Infrastructure/deploy/nas/deeptutor/Dockerfile` using fixed commits; record tags and image digests.
2. Preserve/repoint runner image only after fixed-code build; record digest.
3. Back up compose file, env/config references, current image IDs, and data-volume evidence before changing containers.
4. Candidate config differences inherited separately from code (no secrets in Git):
   - `private_login_hosts`
   - Asset allowlist root path
   - `TSC_OCR_PROXY` empty
5. Update Candidate compose to new image tags/digests; restart only Candidate services; do not touch P2/Windows.
6. Verify health, logs, DB/Redis/MinIO connectivity, Student API boundary, and code/image SHA correspondence.
7. Validate Preprocessing/Manifest/Adapter/QCore/Composite/Standard A/B/dedup/idempotency using isolated test data; do not import all production questions or write Windows production DB.
8. Rollback: restore previous compose/env and p1 image tags/IDs; retain data volumes; verify health; never delete P2 data or volumes.

## Status
- Identity authorization: complete by Owner/MIMO.
- Fixed baseline: pushed and recorded.
- Candidate image build, deployment, functional validation, version consistency and P1 rollback drill: EXECUTED 2026-12-23; Candidate now runs `baseline-e502` images; details in `NAS-P3-CANDIDATE-DEPLOYMENT-AND-ACCEPTANCE-REPORT.md`.
- MIMO final independent review: PENDING; P3 remains BLOCKED; no production switch.

## Mandatory engineering controls before deployment (Owner/MIMO 2026-12-22)
1. Git SHA -> clean build worktree -> image metadata/build tags -> image digest -> running container/digest: build from clean fixed-commit worktrees only (no `.workspaces`/dirty working tree in build context). Record each of the three Git SHAs, clean status, Dockerfile path/context/build args and lock versions; write Git SHA metadata into OCI labels; verify labels/digests from the running containers. Root baseline SHA 91b3c75 is a version record, not a substitute for the three code SHAs. DeepTutor must have its own fixed-SHA build/provenance, not an arbitrary existing image.
2. Real data protection: before any Candidate deployment take a verifiable consistent PostgreSQL backup (timestamp/database/checksum), record MinIO/Redis state (and a recovery method if writes are possible), back up compose and env/config with checksums, and keep old P1 image IDs/digests available. Confirm whether new containers run automatic migrations and whether schema changes are backward-compatible; no irreversible migration without verified restore.
3. Isolated Admission tests: no Windows formal DB writes, no bulk modification of existing Question/Revision/Instance, no full production question re-import. Use a separate test database/schema or clearly identified isolated namespace; document how test records are identified and prove existing data unchanged; test cleanup follows isolation identifiers/authorization, never merely delete to restore counts.
4. Rollback validation: restoring compose/config/P1 images must be checked for actual compatibility with original persisted data (Gateway, DeepTutor, QCore Student API, PostgreSQL/Redis/MinIO connections). No destructive full rollback drill required if no schema mutation; database backup integrity and schema-compatibility conclusions must be explicit.
5. Infrastructure stays stable: no rebuilding PostgreSQL/MinIO/Redis, no reinitializing QCore, no production question import, no P2 changes, no `docker compose down -v`, no volume deletion, no Windows 8668 changes.

## Current execution status
- Fixed implementation SHAs / baseline and Candidate identity check are complete.
- Image build from clean fixed-commit worktrees, pre-deployment backups, migration compatibility review, Candidate deployment, isolated functional validation, digest/baseline verification, data reconciliation and P1 rollback validation are complete (2026-12-23). See `NAS-P3-CANDIDATE-DEPLOYMENT-AND-ACCEPTANCE-REPORT.md`.
- Deployment-asset fixes pushed as AITutors `main` `16a683a7` and `17521765c`; three implementation code SHAs unchanged.
- MIMO final independent review is pending. No production switch; P3 remains BLOCKED.
