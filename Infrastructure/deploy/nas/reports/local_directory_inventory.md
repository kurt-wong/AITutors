# Local Directory Inventory — AITutors P1 Acceptance

Date: 2026-12-20

## In-project assets
- `D:\Project\AITutors\.acceptance\` — new canonical acceptance data root. Copied from `Infrastructure\deploy\nas\.acceptance`; copy-point baseline 2218 files / 5,835,814,303 bytes.
- `D:\Project\AITutors\.workspaces\p1-acceptance\aitutor.env` — isolated compose env; DATA_ROOT and LESSON_DIST_HOST point to `.acceptance`.
- `D:\Project\AITutors\.build\nas\{core-assets,deeptutor-assets,ctx-fix2}` — independent build assets.
- `D:\Project\AITutors\.backups\p1-acceptance\` — QCore/LML dumps and DeepTutor backup.
- `D:\Project\AITutors\.workspaces\p1-acceptance\{runtime,AITutorsWork}` — consolidated external runtime/work assets.

## External project assets (copied, still present)
- `D:\AITutors-P1-Acceptance-Work\` — 3073 files / 618,111,717 bytes. Its `backup` (3 files/577,008,400 bytes), `core-assets` (93/1,446,683), `deeptutor-assets` (2977/39,656,634), `ctx-fix2` (0 bytes) were copied into `.backups`/`.build`. Retained pending final cleanup authorization/check.
- `D:\AITutors-backups\` — 171 files / 1,358,041,836 bytes; `deeptutor` copied to `.backups\p1-acceptance\deeptutor-backup`.
- `D:\AITutors-runtime\` — empty sqlite-temp; copied to `.workspaces\p1-acceptance\runtime`.
- `D:\AITutorsWork\` — 2 files / 7,282 bytes; copied to `.workspaces\p1-acceptance\AITutorsWork`.

## Non-project assets
Not inventoried in depth; outside scope. No blind cleanup performed.

## Path dependencies still using deploy/nas (in-project, compliant)
- Gateway nginx config: `Infrastructure\deploy\nas\gateway\nginx.conf`
- Postgres init: `Infrastructure\deploy\nas\postgres-init\01-init-aitutor.sh`
- Compose file: `Infrastructure\deploy\nas\docker-compose.acceptance.yml`
- The old `Infrastructure\deploy\nas\.acceptance` remains as preserved source; new stack mounts `.acceptance` at project root.

## Verification performed
- Static acceptance dirs: `retrieval-index` old=2 new=2, missing=0 changed=0; `qcore-assets` old=279 new=279, missing=0 changed=0; `tsc` 0/0.
- New stack mounts confirmed by `docker inspect`: postgres/minio/deeptutor point to `D:/Project/AITutors/.acceptance/data/...`.
- QCore counts in new isolated DB: Questions 228,506; Revisions 246,164; Instances 228,506.
- External asset copies: core-assets, deeptutor-assets, backup counts/sizes verified; ctx-fix2 empty.

## Final cleanup (2026-12-20)
Old source and external directories removed after verification; remaining D:\ root scan found no AITutors/Acceptance project directories. Baseline: .workspaces\p1-acceptance\protection_baseline.txt.
