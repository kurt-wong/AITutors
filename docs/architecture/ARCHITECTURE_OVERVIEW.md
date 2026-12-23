# Architecture Overview

- Status: **ACTIVE — OWNER-APPROVED**
- Date: 2026-12-23
- Owner confirmation: 2026-12-23 — AITUTORS-P1-FINAL-AUTHORITY-CONFIRMATION-AND-CLOSEOUT-01 (OD-24)
- Authority class: AUTHORITATIVE
- Revision: 2026-12-23 — P1 final authority confirmation (v3); see `P1_FINAL_CLOSEOUT_REPORT.md` and `P1_FINAL_DIFF.patch`
- Revision history: v1 initial draft (2026-12-23) → v2 Owner P1 review revision (2026-12-23) → v3 final Owner confirmation (2026-12-23)
- Code/data baseline: NOT FINAL — P0 snapshot only; P2 six-dimensional baseline NOT AUTHORIZED/pending
- Document nature: includes verified current-implementation observations; not the formal code/runtime baseline
- Scope: system modules, responsibilities, call direction and data boundaries.
- Source basis: Owner decisions OD-01…OD-24; Owner final confirmation 2026-12-23; P0 snapshot; MIMO historical architecture review; existing accepted reports.
- This overview describes the current implementation and direction; it does not mark the formal code baseline or resolve open decisions. `IMPLEMENTED`/`TARGET`/`OPEN` markers are used explicitly.

## 1. System roles

| Module / environment | Responsibility | Not responsible for |
|---|---|---|
| **Question Core (QCore)** | Authoritative question domain: Question / Revision / Instance, identity/occurrence, Admission/review/publication state, answers/explanations, evidence, Student API and QCore-owned internal APIs; QCore PostgreSQL. | Student UI/chat; owning external source files; replacing DeepTutor user/learning data. |
| **Preprocessing** | Preserve original source files; OCR; semantic structure/questions/Composite; Manifest generation with source evidence; deterministic schema validation; preparation for Admission. | Being a second question bank; directly replacing QCore publication rules; correcting the original source. |
| **DeepTutor (DT)** | Student auth, chat, teaching/learning interaction, practice/notebook, sessions and current user/learning data (SQLite). Consumes QCore via API. | Holding authoritative question content; directly connecting to QCore database; silently becoming the final learning-data authority. |
| **LML (Learning Material Library)** | Teaching-material originals in MinIO and material/unit/chunk/OCR data in isolated `learning_materials` schema. | Being formal QCore question data; merging with QCore database. |
| **Knowledge Intelligence / Retrieval** | Knowledge foundation, canonical/relations/mapping artifacts, retrieval service for QCore/LML/knowledge content. | Writing formal QCore question facts; replacing QCore. |
| **Teaching Script Compiler (TSC)** | Photo-to-question/lesson matching and related compiler service. | Authoritative question storage. |
| **Assets** | Allowlisted serving of published QCore image/asset files. | Serving arbitrary filesystem paths or unpublished objects. |
| **Runner** | Isolated code/sandbox execution used by DeepTutor (NAS candidate services). | Production question data authority. |
| **Gateway (nginx)** | LAN access entry, routing, readiness and boundary to internal services. | Exposing `/internal` APIs or alternative authoritative production entry points. |
| **Windows environment** | Only authoritative production at `8668`; formal business data; current host stack. | Becoming a test bed that overwrites formal data. |
| **NAS environment** | Independent candidate (`aitutor-production`, 18687), own DB/config/object storage/user test data; currently BLOCKED. | Production switch without separate Owner approval. |

## 2. Logical flow (direction)

```
Original source material (PDF / DOC / DOCX / JPG / TIFF / BMP)
        │  read-only source of truth
        ▼
Preprocessing (OCR + semantic structure + Manifest + deterministic validation)
        │  accepted Candidate packages / Manifest / provenance
        ▼
QCore Admission → Revision/Question/Instance/State/Answer/Evidence → QCore PostgreSQL
        ▲                                                   │
        │ QCore Student API (read-only) / QCore-owned API  │
        │                                                   ▼
    DeepTutor student interaction (chat, practice, notebook, learning records)
        │
        ├── Retrieval / LML / TSC / Assets (internal services)
        └── DeepTutor-owned SQLite user/learning data

Browser → Gateway (Windows 8668; NAS candidate 18687) → DeepTutor frontend → backend and internal services
```

- DeepTutor calls **QCore through API** (Student API / QCore-owned internal API). Direct QCore DB connections are forbidden by OD-19.
- Preprocessing → QCore uses the existing candidate/Manifest/Adapter/Admission chain; no parallel ingestion path (OD-15/OD-17).
- LML retrieval is separate from QCore question facts; `LEARNING_MATERIAL_DB_URL` is distinct from `QCORE_DATABASE_URL` (OD-09).
- **Current data authority:** QCore holds formal question content/identity/state; DeepTutor still holds its own SQLite user/session/chat/practice/notebook/learning data, which is protected. The target unified QCore learning-data authority is a direction only, not implemented and not authorized for migration (OD-05).

## 3. Current runtime topology (P0 snapshot)

### Windows (only authoritative production)

- Docker `aitutor-infra`: nginx (publishes `0.0.0.0:8668`), PostgreSQL (loopback `127.0.0.1:55432`), MinIO (loopback `127.0.0.1:59000/59001`), Redis (internal).
- Host processes: QCore Student API 8811, Retrieval 8810, TSC 8820, Assets 8812, DeepTutor backend 18010, frontend 3782. P0 observed QCore/Retrieval/TSC/Assets on loopback; frontend/backend currently bind `0.0.0.0` (discrepancy to verify; `OI-004`).
- Current startup item: `%APPDATA%...\Startup\AITutors-LAN.cmd` → `Infrastructure\scripts\start-aitutors-lan.ps1`; no scheduled task at P0. Lifecycle/Job ownership and DSH-session independence remain OPEN (`OI-003`).
- Production QCore DB `qcore_six_subject_accept_01`: 228,506 questions at P0; LML `qcore_dev_test` separate.

### NAS (candidate; BLOCKED)

- `aitutor-production` on 18687: gateway, core, DeepTutor, two runners, PostgreSQL, MinIO, Redis (8 healthy); P2 containers exited and preserved.
- Images `baseline-e502` with OCI revisions/deploy-assets recorded in P0. Independent databases and object storage; candidate DB `qcore_six_subject_accept_01` at 229,004 questions (includes protected 498 T8-frozen set vs Windows).
- **P3 defects established at P0:** DeepTutor→`core:8810` fails (committed Retrieval server binds `127.0.0.1`; env override only in Windows worktree); Paper Library fixed-SHA boundary uses psycopg2 while working-tree uses QCore internal API; fixed core lacks the internal API. P3 is not ready for promotion.

## 4. Data boundaries

| Data | Authority / owner | Key rule |
|---|---|---|
| Question content, Revision/Instance, identity, state, Answer/Evidence | QCore PostgreSQL | Single authority; DeepTutor via API only; state authority = latest `qcore_state_history` snapshot (not creation-time revision columns). |
| Student/learning/chat/practice/notebook data | DeepTutor user data (SQLite; formal Windows `DeepTutor/data`) | Protected; current implementation authority; final unified learning-data architecture is a target, not yet implemented. |
| Teaching materials | MinIO originals + isolated LML database/schema | Separate from QCore question data. |
| Paper PDFs and metadata | MinIO `aitutors-papers` + Paper Library metadata via QCore-owned API | No direct DeepTutor QCore DB access. |
| Run/manifest/evidence/backups | Filesystem under project/workspace, DB backup files, images | Protected evidence; never silent cleanup. |
| Source originals | `Preprocessing/original` and other original files | Protected, sole content fact source; never overwritten by derived output. |
| 498 T8-frozen candidates | Windows/NAS QCore difference set | Protected until Owner signs list; no state change/migration/delete. |

## 5. Architecture gaps / violations observed (P0; OPEN)

1. **NAS Retrieval cross-container access fails** (`OI-001`): fixed image lacks env host/port support.
2. **Paper Library QCore DB boundary conflict** (`OI-002`): working-tree API vs fixed SHA direct psycopg2; fixed core lacks internal API.
3. **Windows lifecycle** (`OI-003`): services depend on a logon/session mechanism; process-to-Job relationship not established; startup scripts uncommitted; `-Stop` omits 8810.
4. **Windows direct bindings** (`OI-004`): 3782/18010 bind all interfaces; firewall/LAN reachability not established. “8668 is the sole authorized production entry” (OD-11) is an Owner rule and does not by itself prove other listeners are unreachable from non-local paths.
5. **Formal baseline is not Git-reproducible** (`OI-008`..`OI-011`): Windows runs dirty root/DeepTutor/Preprocessing worktrees; P1 image came from dirty snapshot; fixed SHA is not the full implementation.
6. **Multi-format support is incomplete** (`OI-005`): format rule includes JPG/TIFF/BMP, but current `exam_import/inventory.py` accepts only `.doc/.docx/.pdf`.
7. **MinIO object-level history and orphan object** (`OI-006`/`OI-013`): current S3 objects 162 (Windows) / 196 (NAS); both contain `lm-e3c9542eceee3768` without LML DB row; historical 621→661 object-level proof missing; `.minio.sys` metadata churns.
8. **Historical documentation cleanup remains open** (`OI-018`): old reports/untracked docs remain for later cleanup; the P1 authority baseline is Owner-approved (OD-24), not draft.

These gaps are not architecture decisions. They require P2–P4 implementation/decision, and P3 remains BLOCKED.

## 6. Supported source-format scope

PDF, DOC, DOCX, JPG, TIFF and BMP are source formats (OD-13). JPG must be directly usable as a source page. A conversion pipeline that turns DOCX into PDF and then processes PDF is not sufficient evidence of native multi-format support. Current implementation does not yet meet this rule.

## 7. Known target directions (not implemented facts)

- **Current implementation fact:** QCore currently owns formal question content/state; DeepTutor still owns its SQLite learning/session/practice data and that data is protected. The following are target directions, not implemented facts:
- QCore as the eventual unified learning-data authority, with DeepTutor migration only through a future Owner-authorized task (OD-05). Do not treat current DT LearningStore as final authority or as disposable.
- Student-upload second entry with QCore Candidate Contract and no second question bank.
- Full knowledge organization / semantic knowledge mapping; current lexical rules and `V0.1-usable` are partial evidence.

## 8. Related documents

- `docs/domain/QUESTION_DOMAIN_RULES.md`
- `docs/domain/DATA_AUTHORITY_AND_PROTECTION.md`
- `docs/preprocessing/PREPROCESSING_AND_ADMISSION_RULES.md`
- `docs/operations/RUNTIME_AND_DEPLOYMENT_OVERVIEW.md`
- `docs/history/OPEN_ISSUES_REGISTER.md`
- `docs/authority/OWNER_DECISION_REGISTER.md`
