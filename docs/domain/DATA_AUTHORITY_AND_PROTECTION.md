# Data Authority and Protection Rules

- Status: **ACTIVE — OWNER-APPROVED**
- Date: 2026-12-23
- Owner confirmation: 2026-12-23 — AITUTORS-P1-FINAL-AUTHORITY-CONFIRMATION-AND-CLOSEOUT-01 (OD-24)
- Authority class: AUTHORITATIVE
- Revision: 2026-12-23 — P1 final authority confirmation (v3); see `P1_FINAL_CLOSEOUT_REPORT.md` and `P1_FINAL_DIFF.patch`
- Revision history: v1 initial draft (2026-12-23) → v2 Owner P1 review revision (2026-12-23) → v3 final Owner confirmation (2026-12-23)
- Code/data baseline: NOT FINAL — P0 snapshot only; P2 six-dimensional baseline NOT AUTHORIZED/pending
- Basis: `AGENTS.md`; Owner decisions OD-01…OD-24; the 2026-12-23 project instruction; Owner P1 review and final confirmation 2026-12-23; P0 freeze evidence (`.workspaces/project-authoritative-baseline-unification/P0-FREEZE-REPORT.md`); MIMO historical review.
- Scope: data ownership and authority, environment/data separation, protection/prohibitions, backup/restore, 498 protection, MinIO object baselines and evidence hygiene.
- This document is a rule and boundary statement. It does not authorize any cleanup, migration, deletion, backup rotation, rebuild or production switch.

## 1. Data authority map

| Data set | Current authority / location | Boundary rule |
|---|---|---|
| Formal question content, Revision/Instance, identity, state history, Admission, Answer/Evidence | QCore PostgreSQL. Windows formal DB `qcore_six_subject_accept_01` (current production authority); NAS Candidate DB same name, independent data. | QCore is the sole question-content authority. DeepTutor uses QCore API, never a direct QCore DB connection. No parallel question bank. |
| DeepTutor user/auth/session/chat/practice/notebook and current learning data | Formal Windows `DeepTutor/data` (SQLite files, workspaces, user data); protected. | Current implementation authority for DeepTutor data; protected. Future QCore unified learning-data authority is a `TARGET` direction, not an implemented rule; do not migrate/delete now. |
| Teaching materials | MinIO buckets (`aitutors-learning-materials`, `aitutors-papers`) + isolated LML schema `learning_materials` in `qcore_dev_test`. | LML is separate from QCore question data. Original teaching-material files stay in MinIO; LML DB is not merged into formal QCore. |
| Paper Library metadata | QCore-owned API (`/internal/paper-library` in working tree) + MinIO `aitutors-papers`. | DeepTutor must not connect to QCore DB for paper metadata. Fixed-SHA psycopg2 implementation is not acceptable as the formal design (OD-19). |
| Original source material | `Preprocessing/original` and other original source files (PDF/DOC/DOCX/JPG/TIFF/BMP). | Sole content fact source; protected; never overwritten by derived OCR/Markdown/Manifest/Admission output. |
| OCR/Manifest/Admission evidence, run artifacts, backups | Project runs/workspaces/ARCHIVE, DB backups, images. | Historical/evidence assets; preserve until Owner disposition; do not treat as disposable because they are old/large. |
| 498 T8-frozen candidate questions | NAS unpublished minus Windows 14 unpublished IDs (subset of NAS QCore DB). | Protected until Owner signs exported list; no deletion/merge/migration/publication-state change. |
| DB6, DB9, DB29, DB31 acceptance DBs | Protected historical baselines. Current P0 identifiers: Windows `qcore_closeout_06` / `qcore_closeout_09` (6,258 Q / 6,273 R / 6,274 I each); NAS `qcore_docx_entry_acceptance_29` (6,255 Q / 6,276 R / 6,318 I) and `_31` (23 Q / 26 R / 23 I). | Historical evidence; do not modify or drop. Treat as read-only. |
| MinIO `.minio.sys` | MinIO internal metadata (system housekeeping). | Never manually delete or edit; exclude from business object counts; keep with the MinIO data. |

## 2. Environment and data separation

- **Windows** is the current only authoritative production environment; `8668` is the sole authoritative entry. Windows formal data is not a test fixture.
- **NAS** is an independent candidate environment under `/volume1/AITutor/` only. P3 remains BLOCKED. It must keep its own databases, configuration, object storage, user/test data, and rollback assets.
- **Unify code and contracts, not data/config.** Do not copy formal Windows QCore data into NAS as production data; do not force-merge Windows/NAS databases or MinIO object stores. Cross-environment copy/overwrite/merge of formal business data requires explicit Owner authorization with direction, scope and validation.
- **Test isolation (OD-22):** test accounts, test questions, test materials and test data must be isolated from formal user data and formal QCore. Candidate/test results must not automatically write to formal QCore; test Admission is not formal production Admission; NAS Candidate acceptance is not a production switch. Do not run destructive tests against formal user data. Rollback must be actually executed and verified, not merely documented.

## 3. Protection rules and explicit prohibitions

The following are protected (RETAIN / PROTECTED) by default:

- Windows formal QCore DB, LML data/files, DeepTutor formal user/learning data, MinIO formal objects, formal configuration/credentials, valid backups and recoverable assets.
- `Preprocessing/original` (~140.45 GiB at P0) and all unique raw source files (PDF/DOC/DOCX/JPG/TIFF/BMP).
- DB6/DB9/DB29/DB31 and other named historical acceptance DBs and their evidence.
- 498 T8-frozen questions and their source material.
- `.acceptance`, `.backups`, P1/P2/P3 rollback images, deployment configs, build contexts and acceptance evidence.
- Historical conversations, reports, task instructions, code evidence and memory that may contain decisions not yet absorbed into authority docs.

Prohibited without explicit Owner authorization:

- Deleting, moving, overwriting or renaming protected data/assets, or bulk cleanup based on “unused/large/old”.
- `docker compose down -v`, deleting volumes, reinitializing/recreating PostgreSQL/MinIO/Redis formal volumes, or deleting MinIO objects/`.minio.sys`.
- Direct DB edits/DDL/migrations, publishing/unpublishing, identity merges or data migration on formal data.
- Accessing NAS paths outside `/volume1/AITutor/`; privileged containers; host network; Docker-socket boundary bypass; mounting host root/other shares.
- Changing Windows production entry/ports/Compose/image/config or system security policy; switching NAS to production.
- Paid LLM/OCR calls without approved scope/budget.

## 4. Backup, restore and change discipline

- Before a risky change, create and verify a backup of the affected data; record path, size, hash/checksum and restore validation (not just existence).
- Preserve old versions and rollback assets until replacement rollback evidence exists and Owner approves retirement.
- Do not assume Git history is a data backup or that rebuildable source code is a backup of dirty production data. Current Windows working tree was built outside Git.
- Formal schema changes require an explicit task; resolve migration four-state analysis, compatibility and rollback before production. This project does not authorize schema migration by implication.
- Reports must distinguish before/after baselines and source environment. Do not compare Windows/NAS counts without naming the environment and data set.
- Rollback acceptance requires actually executing the restoration/recovery path and verifying the old version can read/use the restored data; a backup or rollback script existing is not sufficient evidence.

## 5. 498 T8-frozen candidate protection (current operational definition)

As of 2026-12-23 (P0/MIMO verification):

- Windows QCore: 228,506 questions = 228,492 published + 14 unpublished.
- NAS QCore: 229,004 questions = 228,492 published + 512 unpublished.
- All 14 Windows-unpublished IDs are also unpublished on NAS.
- The remaining **498** = NAS unpublished IDs beyond the Windows 14 (512 − 14); equals the 229,004 − 228,506 difference. Their review-state composition is recorded as 499 pending_review + 13 not_ready in the 512 set (to be confirmed on the exported list).
- This set is consistent with the protected T8 frozen candidates but **final provenance/ID-list sign-off remains with Owner**.

**Protection is effective immediately and does not wait for sign-off.** Required until Owner sign-off: no delete, merge, migration, publication-state change, or cleanup of these questions or their source material. “498 operationally located” is not formal data sign-off. The full 498 Question ID list must be exported, each ID's current state recorded, reconciled with the original T8 task/source batch, and signed by Owner as a separate work item.

## 6. MinIO object baseline and open reconciliation

- At P0 (2026-12-23), S3 listing (not filesystem count) gave:
  - Windows: **162 objects** = 160 `aitutors-learning-materials` + 2 `aitutors-papers`; total 8,715,080,830 bytes.
  - NAS: **196 objects** = 194 `aitutors-learning-materials` + 2 `aitutors-papers`; total 8,729,418,218 bytes.
- Both environments contain an object not represented in LML `learning_materials`: bucket `aitutors-learning-materials`, key `materials/lm-e3c9542eceee3768/original.pdf`, 436,842 bytes, ETag `e0d8ccc06106c103967fe5fff7e3200b`. Do not delete it; record and reconcile.
- `.minio.sys` metadata is separate and must not be used as a business object count. NAS `.minio.sys` changed from 31 to 47 files across the Phase-1/P0 observations; this is consistent with system metadata churn but must be evaluated separately from object data.
- The historical claim of a 621→661 file count lacks a full historical object-level baseline; current counts and file/ETag lists are new P0 baselines, not retroactive proof.
- Independent verification must compare object key, size, ETag, version/versioning status and time; do not infer safety from file count alone.
- **Canonical object-inventory TSV for reuse:** tab-separated with a header row and exactly these columns in order: `bucket`, `key`, `size`, `etag`, `last_modified`; ETag values are not quoted. The P0 raw Windows/NAS TSV files are retained unchanged. Normalized additive copies were generated on 2026-12-23 under `.workspaces/project-authoritative-baseline-unification/audit/minio-objects-normalized/` (Windows 162 rows, NAS 196 rows; raw evidence preserved). They must not replace the raw P0 files.

## 7. Root, memory and evidence hygiene

- Root cleanliness per AGENTS.md §6 and docs/engineering/ENGINEERING_WORKFLOW.md §11; no temp/log/test outputs or one-off reports at root. Working artifacts belong in approved workspaces or `ARCHIVE/root-cleanup-YYYY-MM-DD/<category>/`.
- Historical evidence is not garbage because it is old/untracked. Preserve it until it is absorbed, indexed, its dependencies checked, and Owner approves an explicit disposition.
- No secret values in files/reports/chat. Use the documented environment-variable route for OCR tokens; never copy tokens into evidence snapshots.

## 8. Current technical OPEN items (do not treat as resolved)

- Formal Git baseline of Windows production data/code (OD-O-01/02).
- MinIO historical object-level proof, versioning evidence and orphan object disposition (OD-O-06).
- 498 ID export/provenance Owner sign-off (OD-O-05).
- Windows 8668 direct port bindings and firewall verification against the sole-entry rule (OD-O-07).
- P3 candidate data independence and rollback validation are established in part; final acceptance remains BLOCKED pending P4/P6/P7.
