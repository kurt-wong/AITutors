# C-09 Final Sync Report (post-build evidence)

- Date: 2026-12-25
- Branch: `candidate/deployment-readiness-2026-12`
- Final Root: `d83e98631661c21817bb39fe88f50a32b427bd13`
- DeepTutor: `7b550074ec6d2035588ed222ed0d358a1b058b68`
- Preprocessing: `a87f38e57199334ea9b6b9141f1c26d7126e76a5`
- Root Gitlinks: exact (verified in `git ls-tree d83e986...`).
- OI-029: OPEN / PARTIALLY_VERIFIED; OI-030: OPEN pending final MIMO/Owner; Production Cutover NOT AUTHORIZED.

## C-02 candidate

- Built from Root d83e986 with DeepTutor 7b550074 and Preprocessing a87f38e.
- Image tag: `c02-d83e9863`.
- Core: `aitutor-core:c02-d83e9863` = `sha256:6c2ea3e3b502ff0f23611a63e19888cdea6ff5f67c70b98e064a69aac9aaf6f9` (779 MB).
- DeepTutor: `aitutor-deeptutor:c02-d83e9863` = `sha256:a8d8eeb9c09653c966e35782d6d267b74df606ac1b1127a83edd198aa37ef8e7` (2.92 GB).
- Runner: `aitutor-runner:c02-d83e9863` = `sha256:640993d1b026a81ce9beda272424cfe2c8f24fb09f1b196a47445e8b309ef3c6` (reused digest; new tag).
- Core image contains Preprocessing `segment.py` SHA-256 `f65c31a94a5491f4b3257411634a641fa885179852d5967f43b9d2a74cfa3c3a`; DeepTutor contains `learning/knowledge_bridge.py` and `services/practice/qc_learning.py`.
- QCore new knowledge-node endpoint inside core responds: `{"node_id":"kfch:test:1","count":0,"total":0,"questions":[]}` (200; no matching candidate synthetic question).
- 8/8 C-02 containers healthy after update and after core/deeptutor restart; gateway `/api/auth/status` 200.
- Compose SHA-256: `f9dc2ef40969a4c52b430363e4379678c54b8a90363d63c69ca8b3625647831a` (unchanged).
- Env SHA-256 after tag update: `15c25598d2453da094177726551b75e3b9fedac131649e77a5fb9f02ffe9c674`; `AITUTOR_VERSION=c02-d83e9863`.
- Backups: data `c09-pre-update-data.tar.gz` SHA `cd3cfaed8ba81b3a82f45be327f802c8ec945868d47e1901d489190579a01b62`; env `09b0447e...`; compose `f9dc2ef4...`.
- Old candidate tags `c02-ee1c2cc3`/`c02-eedfcb5a` retained; no volumes deleted; Postgres/Redis/MinIO not recreated.
- Core restart preserved candidate QCore data (question `11111111-1111-4111-8111-111111111111` readable; QCore API count 1 for limit 1).

## Protection

- Windows 8668 `/api/auth/status` = 200; production working tree untouched.
- NAS `aitutor-production` all 8 baseline-e502 containers remain healthy; historical compose/image not changed.
- No production QCore/LML/DeepTutor LearningStore migration, backfill, Admission/Publication, T8 498 change, volume deletion or global prune.

## Remote / local

- Remote candidate refs verified after pushes: Root d83e986, DeepTutor 7b550074e, Preprocessing a87f38e5.
- `.workspaces/c09/worktrees/root`, `preprocessing-oi030`, `deeptutor` are the C-09 candidate worktrees at the final SHAs; C-08 and historical worktrees retained.
- Windows 8668 remains the separate historical production; no cutover.

## MIMO

- First review FAIL (H1/H2) → fixed → re-review PASS WITH DOCUMENTED LIMITATIONS.
- Final sync review requested separately; this file records DSH verified state, not a MIMO verdict.
