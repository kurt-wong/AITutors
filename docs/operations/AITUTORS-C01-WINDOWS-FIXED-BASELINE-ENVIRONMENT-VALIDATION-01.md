# C-01 Windows Fixed Baseline Environment Validation — Formal Record

- Task: `AITUTORS-C01-WINDOWS-FIXED-BASELINE-ENVIRONMENT-VALIDATION-01`
- Owner status: **`C01 ACCEPTED WITH DOCUMENTED LIMITATIONS`**
- MIMO status: **`PASS WITH DOCUMENTED LIMITATIONS`**
- Date: 2026-12-24

## Scope

Read-only Windows fixed-baseline validation: Phase A SHA/gitlink verification, Phase B candidate file inventory, Windows Docker/Compose/container/image inventory, source-to-image mapping, isolated B-01/B-02/B-05/B-06 checks, 8668 safe health, and protection before/after comparison.

## Result

- Phase A frozen SHAs and root gitlinks were verified and left unchanged.
- Phase B candidate worktrees were uncommitted candidates; fixed `baseline-e502` images were not running the Phase B application code.
- Windows 8668 was healthy; application services were native processes on the validated host.
- Isolated B-01/B-02/B-05/B-06 evidence and a B-01 request-time DDL reproduction were recorded.
- No production configuration, database, Redis, MinIO, image or container was changed.

## Limitations retained

- Fixed images did not contain all candidate code; candidate source, fixed images and running environment remain distinct.
- C-01 did not establish a production deployment baseline.
- Domain network validation was not completed with a real client.
- Redis host port 56379 was legacy/unused mapping; it is not a requirement to restore it.
- Production database migration and production OCR/LLM full-chain validation were not performed.
- Other limitations in the C-01 final report remain effective.

## Evidence

Workspace evidence: `.workspaces/phase-c/C01/` (uncommitted evidence; not part of the code baseline). DSH final report and MIMO review are indexed there. This formal record preserves the decision, scope and limitations without copying runtime evidence into the repository.
