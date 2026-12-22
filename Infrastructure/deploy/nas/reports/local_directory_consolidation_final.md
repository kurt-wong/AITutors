# Local Directory Consolidation — Final Status

Date: 2026-12-20
Status: **COMPLETED WITH DOCUMENTED EXCEPTIONS**

## A. Consolidation result
- Acceptance data copied to `D:\Project\AITutors\.acceptance`; stack runs from the new root.
- Old source `Infrastructure\deploy\nas\.acceptance` removed after copy/static/DB verification.
- External project directories removed after copy verification:
  - `D:\AITutors-P1-Acceptance-Work`
  - `D:\AITutors-backups`
  - `D:\AITutors-runtime`
  - `D:\AITutorsWork`
- Remaining D:\ root scan: no AITutors/Acceptance-named project directories.
- Assets preserved under `.acceptance`, `.workspaces\p1-acceptance`, `.build\nas`, `.backups\p1-acceptance`.

## B. Original repository protection baseline
Baseline file: `D:\Project\AITutors\.workspaces\p1-acceptance\protection_baseline.txt`.
- Root AITutors HEAD `abe9fbc2fe852f8297da693511ee8bff938a9989`; main; pre-existing dirty files preserved.
- DeepTutor HEAD `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654`; aitutor/deeptutor-integration; pre-existing dirty files preserved.
- Preprocessing baseline captured in baseline file.
- Baseline includes HEAD, branch, tracked status and SHA256 of tracked modified files.
- No commit/push/reset/clean/stash was performed.

## C. Acceptance preservation and verification
- Copy-point source baseline: 2218 files / 5,835,814,303 bytes.
- Static SHA256 verification: retrieval-index 2/2 no differences; qcore-assets 279/279 no differences; tsc 0/0.
- New isolated DB counts: Questions 228,506; Revisions 246,164; Instances 228,506.
- New stack mounts confirmed at `D:/Project/AITutors/.acceptance/data/...`.
- 8 isolated containers healthy after cleanup.

## D. Docker / Compose path references
- New env: `D:\Project\AITutors\.workspaces\p1-acceptance\aitutor.env`.
- Gateway/Postgres-init still use in-project `Infrastructure/deploy/nas` files (compliant).
- No remaining references to the removed external directories in verified runtime mounts.

## E. Production protection
Windows production containers were not stopped/restarted; no production DB/MinIO/QCore writes; no original PDFs modified; P2 not started.

## F. Documented exception
MIMO independent read-only review has not been performed by DSH (separate reviewer role). All DSH-side consolidation, verification, cleanup and baseline work is complete; final independent review remains for MIMO/Owner.

## G. Verdict
`COMPLETED WITH DOCUMENTED EXCEPTIONS` — directory ownership, data preservation, cleanup, runtime path switch and protection baseline completed; only external MIMO review remains.

## H. Additional stray external artifacts (preserved)
- D:\\Project\\aitutor_env_ok.env{, .host, .same, .short} moved to .backups\\p1-acceptance\\env-test-files; SHA256 verified; contains secrets, not printed.
- D:\\Project\\pytest-of-SYSTEM (137 files/7,356,206 bytes, DeepTutor pytest artifacts) moved to .backups\\p1-acceptance\\unclassified-external\\pytest-of-SYSTEM.
- D:\\Project\\tmptmpv58a6 (bak.db 54,902,784 bytes, DeepTutor SQLite schema, 4 sessions/20 messages/11 turns) moved to .backups\\p1-acceptance\\unclassified-external\\tmptmpv58a6; preserved, not deleted.
- No AITutors project files remain at D:\\Project root after these moves.
