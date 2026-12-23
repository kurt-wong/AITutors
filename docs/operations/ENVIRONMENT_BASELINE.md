# Environment Baseline (P0 Seed — P2 Completion Required)

- Status: **ACTIVE — OWNER-APPROVED**
- Date: 2026-12-23 (snapshot 16:00–16:20 CST)
- Owner confirmation: 2026-12-23 — AITUTORS-P1-FINAL-AUTHORITY-CONFIRMATION-AND-CLOSEOUT-01 (OD-24)
- Authority class: AUTHORITATIVE
- Revision: 2026-12-23 — P1 final authority confirmation (v3); see `P1_FINAL_CLOSEOUT_REPORT.md` and `P1_FINAL_DIFF.patch`
- Revision history: v1 initial draft (2026-12-23) → v2 Owner P1 review revision (2026-12-23) → v3 final Owner confirmation (2026-12-23)
- Code/data baseline: NOT FINAL — P0 snapshot only; P2 six-dimensional baseline NOT AUTHORIZED/pending
- Document role: **P0 snapshot seed for P2; NOT the final six-dimensional baseline.**
- P2 status: **NOT AUTHORIZED** (requires separate Owner authorization after P1 closure).
- Scope: P0 snapshot seed for the six-dimensional baseline (Source/Build/Runtime/Data/Contract/Knowledge); not the final P2 baseline.
- P0 evidence: `.workspaces/project-authoritative-baseline-unification/P0-FREEZE-REPORT.md` and `audit/`.
- P2 will re-read all three ends and convert these seeds into the formal Source / Build / Runtime / Data / Contract / Knowledge baseline. Values below are point-in-time and must not be copied as a final promise.

## 1. Source baseline (Git)

| Repo | Branch | HEAD | Dirty state (P0) |
|---|---|---|---|
| AITutors | `main` | `c50f1a8bbd33e01a2c97c242581ed1a4e503e1cd` | 10 regular tracked files + 2 gitlinks modified; 2,798 source-like untracked files; 299,655 untracked total (artifacts) |
| Preprocessing | `main` | `8c77e6ca10f1ef04df3433662d049f8c4ac3aa75` | 10 modified; 1,013 source-like untracked; 1,767 untracked total |
| DeepTutor | `aitutor/deeptutor-integration` | `7dab9a07ad3b9ccea5ecc39a4c6848944f9d8654` | 52 modified; 47 source-like untracked; 18,171 untracked total |

Windows production currently runs the working tree, not the committed SHAs. Fixed SHAs are historical references, not the confirmed final baseline (OD-20/OD-21). Full patches/status/hashes and a source-like untracked zip are saved in P0 evidence.

## 2. Build baseline (P0)

- Historical P1 image came from dirty snapshot `ctx2` (46 tracked changes + 23 new source modules), not a clean fixed SHA. Three P1-only variants (CSRF guard, relative-path handling, exec workdir) are UNRESOLVED.
- NAS Candidate images at P0: `aitutor-core:baseline-e502` `fdb5ae642449...` (revision `b744c6b...`, deploy-assets `17521765c...`); `aitutor-deeptutor:baseline-e502` `0d084c3d18b2...` (revision `7dab9a07...`, deploy-assets `16a683a7...`); `aitutor-runner:baseline-e502` `c9cd40cf6737...` (revision `7dab9a07...`).
- No clean GitHub-SHA build yet reproduces current Windows production. P3 build baseline remains historical until P3 source integration.

## 3. Runtime baseline

- Windows: 8668 authoritative; Docker infra healthy; host services QCore 8811, Retrieval 8810, TSC 8820, Assets 8812, DeepTutor backend 18010/frontend 3782; Startup item, no scheduled task. Actual 3782/18010 bindings `0.0.0.0` require verification; process-to-Job/session lifecycle proof is OPEN.
- NAS: `aitutor-production` 8 containers healthy on 18687; P2 9 exited; candidate images/labels above; `core:8810` cross-container retrieval fails (P3 BLOCKED).
- Service config hashes: Windows `Infrastructure/docker-compose.yml` `8166A39D...`, `.env` `56964092...`, startup scripts `594A8445...`/`362377E4...`; NAS live compose `0f27dee4...`, env `6c084b03...` (live compose differs from repo copy).

## 4. Data baseline (P0)

| Data | Windows | NAS |
|---|---|---|
| QCore formal questions / revisions / instances / state_history / candidates / asset_refs | 228,506 / 246,164 / 228,506 / 750,831 / 229,706 / 56,276 | 229,004 / 246,662 / 229,004 / 751,329 / 230,204 / 56,276 |
| LML material / unit / chunk / OCR run | 159 / 12,973 / 19,225 / 31 | 193 / 13,817 / 20,440 / 31 |
| MinIO S3 objects (learning + papers) | 162 (160 + 2), 8,715,080,830 bytes | 196 (194 + 2), 8,729,418,218 bytes |
| MinIO filesystem files (.minio.sys separate) | 1,305 bucket files; 23 `.minio.sys` files | 606 bucket files; 47 `.minio.sys` files |
| DeepTutor formal data | `DeepTutor/data`: 26 SQLite files; e.g. user chat messages 30/22, notebook 834, mastery_evidence 1,870, practice_state 86, sessions 4 (see P0 detailed baseline) | independent candidate data |
| P3 acceptance DB | n/a | 6,258 questions / 6,273 revisions / 6,274 instances |
| Protected historical DBs | DB6 `qcore_closeout_06` and DB9 `qcore_closeout_09`: 6,258 Q / 6,273 R / 6,274 I each | DB29 `qcore_docx_entry_acceptance_29`: 6,255 Q / 6,276 R / 6,318 I; DB31 `_31`: 23 Q / 26 R / 23 I |

- 498 T8-frozen: NAS unpublished 512 − Windows unpublished 14 = 498; published 228,492 both; operational definition verified, Owner sign-off on exported ID list pending.
- Orphan object in both MinIO stores: `lm-e3c9542eceee3768` (matching size/ETag, no LML DB row); retained.
- `Preprocessing/original`: 77,463 files, 150,802,571,711 bytes (140.45 GiB); path/size/mtime manifest saved.

## 5. Contract baseline

- QCore Student API: read-only student consumption; source of current question state is latest `qcore_state_history`.
- QCore-owned Paper Library internal API: working-tree path `/internal/paper-library`; fixed DeepTutor SHA uses direct PostgreSQL and fixed core lacks the API — OPEN conflict (OD-19/OI-002).
- Retrieval service: env-configurable host/port exists only in Windows worktree; fixed NAS core binds 127.0.0.1 — OPEN (OI-001).
- Admission/Manifest/QCore contracts: preserved from existing accepted reports; no new schema/contract change made by this P1.

## 6. Knowledge baseline

- Active Agent entry/basic rules: `AGENTS.md`; detailed Owner-approved rules: authority/domain/preprocessing/operations/history docs; engineering execution: `docs/engineering/ENGINEERING_WORKFLOW.md`.
- Owner-approved P1 authority set (OD-24, 2026-12-23): `docs/authority/`, `docs/architecture/ARCHITECTURE_OVERVIEW.md`, `docs/domain/`, `docs/preprocessing/`, `docs/history/` and this operations set.
- History index: `docs/history/HISTORICAL_RECORD_INDEX.md`; open items: `docs/history/OPEN_ISSUES_REGISTER.md`; Owner decision register: `docs/authority/OWNER_DECISION_REGISTER.md`.
- Historical docs/memory manifest: 336 files, 674,497,655 bytes, per-file hash for files ≤20 MiB. MIMO independent phase-1 history remains under `.workspaces/consolidation-phase1/mimo/`.

## 7. P2 actions (not yet performed)

1. Re-read all three ends and verify deltas against P0.
2. Freeze each of the six dimensions with explicit SHA/build-image/runtime/config/data/contract/owner-decision references.
3. Compare Windows/NAS code, compose, and data differences; identify all uncommitted production code required for baseline.
4. Add a mapping table linking old OI / DSH / MIMO identifiers (for example D1–D24, D-01…D-23, O-01…O-12, T-01…T-10) to the new OD/OI identifiers, without deleting history.
5. Export the complete 498 Question ID list, record current state per ID, and submit it for Owner sign-off; protection continues regardless.
6. Reconfirm the canonical MinIO object-inventory TSV format in `DATA_AUTHORITY_AND_PROTECTION.md` §6. Additive normalized P0 copies already exist under `audit/minio-objects-normalized/`; keep raw P0 evidence intact; complete object-level/historical reconciliation.
7. Produce `PROJECT_BASELINE_REPORT.md` and integration/deployment matrices for Owner/MIMO.

This document intentionally remains incomplete until P2 and is not a substitute for the formal baseline report.

Note: P2 is not an absolute prerequisite for low-risk read-only investigation of the Windows production-reliability issue from P0/P1; any implementation still requires separate explicit authorization.
