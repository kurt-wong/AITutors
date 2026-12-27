# Legacy Aitutor-stack Retirement — Independent Follow-up (Not Authorized)

- Task: `AITUTORS-UNIFIED-DEVELOPMENT-AND-NAS-ARCHITECTURE-CONSOLIDATION-01`
- Date: 2026-12-27
- Status: **`RETIREMENT NOT AUTHORIZED`** — independent follow-up, read-only pre-check only
- Follow-up direction A status: **`NOT STARTED / NOT AUTHORIZED`**

## Current historical stack

- Compose project: `aitutor-production`
- Compose file: `/volume1/AITutor/production/deploy/compose/docker-compose.yml`
- Running containers: 8, all healthy (DSH-reported read-only NAS inspection; not independently verified by MIMO):
  - Aitutor-gateway, Aitutor-core, Aitutor-deeptutor, Aitutor-runner-admin, Aitutor-runner-jojo, Aitutor-postgres, Aitutor-minio, Aitutor-redis
- QCore DB read-only counts from running Aitutor-core:
  - questions: 229,004
  - revisions: 246,662
  - instances: 229,004
- Production data root: `/volume1/AITutor/production/data`
- Production backups directory contains SQL dumps and compose/data archives, including:
  - `qcore_prod.dump` (~539 MB)
  - `qcore_lml.dump` (~12 MB)
  - `qcore_six_subject_accept_01_pre_p3_e502_r1.dump` (~541 MB)
  - C05/C08/C09/reboot compose and data archives
- No production container, volume, backup, or data was stopped, deleted, modified, or re-initialized during this check.

## Retirement gate — not yet met

The task requires all of the following before stopping historical business containers:

1. C-02 must be the consolidated active candidate stack and formally verified.
2. Every still-needed external dependency on `aitutor-production` must be identified.
3. Database/object/backup restore evidence must be complete; merely having dump files is not proof of restorability.
4. No data needed only by the historical stack may be lost.
5. Owner must authorize the stop after those checks.

Current facts (2026-12-27 closeout):
- C-02 Runtime is Owner-accepted with documented limitations (`ACCEPTED WITH DOCUMENTED LIMITATIONS`) and is the sole active candidate stack; it is **not** Production Ready / Production Deployed.
- Historical production remains running: 8/8 containers healthy (**DSH-reported**, read-only check 2026-12-27; live health not independently verified by MIMO); data roots and backups intact.
- External dependency stop-check is not complete.
- Backup restore validation is **not** complete — existing backups are **not** equivalent to a completed restore drill.
- 228k historical question backfill is not executed and remains independent.

Therefore **historical production remains running**, and no stop command was executed.
Retirement is an **independent future work direction** requiring, in order: full backup-restore drill,
external dependency check, data/file integrity verification, C-02 capability-takeover verification,
an independent Go/No-Go report, and Owner authorization. Data volumes must remain intact.
This closeout does not authorize stopping, deleting or migrating the historical stack.

> Governance baseline document — solidified in task `AITUTORS-UNIFIED-ARCHITECTURE-GOVERNANCE-DOCUMENTS-SOLIDIFICATION-01` (2026-12-27). Status remains `RETIREMENT NOT AUTHORIZED`; existing backups are not equivalent to a completed restore drill.
