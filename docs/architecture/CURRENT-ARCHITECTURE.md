# AITutors Current Architecture

- Audit: `AITUTORS-PRE-REAL-USAGE-CODEBASE-AUDIT-AND-CLEANUP-01`
- Date: 2026-12-01
- Basis: actual code, actual service startup, actual data paths; not an idealized diagram.
- Verified QCore dataset: `qcore_six_subject_accept_01`
- Formal dataset (not promoted by this audit): `qcore_g4_final_01`

## 1. Repository responsibilities

| Repository | Role | Current formal code |
|---|---|---|
| `D:\Project\AITutors` | QCore facts/Student API; TSC and integration docs live here | `Question Core/`, `Teaching Script Compiler/` |
| `D:\Project\AITutors\DeepTutor` | Student teaching, practice, paper workflow, learning evidence | `deeptutor/`, `web/` |
| `D:\Project\AITutors\Preprocessing` | PDF → OCR Markdown/JSON → Manifest → Strict Adapter/Candidate | `ocr_service/`, `scripts/`, Manifest/Adapter code |

TSC is not a separate Git repository in this deployment. It is part of the Root checkout under `Teaching Script Compiler/`.

## 2. Formal runtime chain

```text
PDF
 → Preprocessing (OCR Markdown + layout JSON + Manifest + Strict Adapter)
 → QCore PostgreSQL (Question / Instance / Revision / Publication)
 → QCore Student API :8811
 → DeepTutor backend :18010 (QCore proxy + practice/paper/OCR/evidence)
 → DeepTutor Web :3782
 → TSC :8820 (text/photo match + teaching bundle/script)
 → optional asset server :8812 (QCore image allowlist)
 → optional Interactive Lesson :8821
```

### Actual boundaries

- **QCore is the only official question/revision/answer/explanation fact source.**
- DeepTutor reads QCore through `GET /api/question-notebook/practice/qcore/proxy/student/questions...`; it does not read QCore PostgreSQL directly for practice.
- DeepTutor stores question identity only as `question_id + revision_id`, plus attempts/evidence/errors/SRS/mastery.
- Preprocessing is a producer. It does not serve student questions and does not publish directly.
- TSC consumes QCore catalog/content for matching and teaching scripts; it does not become a second question fact source.
- `Knowledge Foundation v0.1-usable` is an external accepted asset consumed by the mapping artifact; it is not rebuilt here.

## 3. QCore

Formal entry:

```text
Question Core/strict_adapter/student_api_server.py
```

Formal routes:

- `GET /student/questions`
- `GET /student/questions/{question_id}`
- `GET /internal/published/{question_id}` (server-to-server, token protected)

Published revisions return teaching content (answers/explanations/knowledge mappings) by default. The older `X-QCore-Teaching-Content` header is compatibility only.

Knowledge mapping:

- artifact: `Question Core/data/knowledge_map/question_knowledge_v1.jsonl`
- current verified stats: 169 published questions, 162 mapped, 7 `no_match`, 439 rows
- lexical candidate mapping, confidence 0.5–0.7; **provisional**, not an expert semantic certification and not a strict learning-path gate.

## 4. DeepTutor

Formal backend entry:

```text
D:\Project\AITutors\DeepTutor
D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe -m uvicorn deeptutor.api.main:app --host 127.0.0.1 --port 18010
```

Formal web entry:

```text
D:\Project\AITutors\DeepTutor\web
node node_modules/next/dist/bin/next dev -p 3782
```

Formal page:

```text
/learning/practice/qcore
```

Data root:

- `DEEPTUTOR_HOME` if set → `<home>/data`
- unset → `<cwd>/data`
- Production/verification **must set** `DEEPTUTOR_HOME` to a dedicated directory.

Current E2E/audit home: `D:\Project\AITutors\DeepTutor\data_e2e`.

DeepTutor must not create a second official question store. `qid-map-current.json` and `asset-map-current.json` are display/index snapshots, not question facts.

## 5. TSC

Formal entry added by this audit:

```text
D:\Project\AITutors\Teaching Script Compiler
..\.venv\Scripts\python.exe run_tsc_server.py --host 127.0.0.1 --port 8820
```

Endpoints used by DeepTutor:

- `POST /api/search/text`
- `POST /api/search/photo`
- `GET /api/teaching-bundles/{question_id}`
- `GET /api/scripts/{question_id}`

Generated script cache:

```text
Teaching Script Compiler/data/scripts/**/script.json
```

`data/qcore/bundles/*.json` is input question bundle data, not the generated script output.

## 6. Preprocessing

Producer paths observed:

- OCR service: `Preprocessing/ocr_service/`
- batch/API OCR: `scripts/pac_ocr_runner.py`
- reslice/Manifest generation: `scripts/reslice_pipeline.py`
- layout evidence: `scripts/ocr_layout.py`
- Manifest/Adapter code lives under the Preprocessing tree and Root `Question Core/strict_adapter`.

V3 references found in Preprocessing are in docs, contract/history, tests and `.pytest_work`; **no active production import of a V3 consumer** was found in `scripts/` or `ocr_service/`. V3 is not part of this formal runtime.

The Preprocessing worktree has pre-existing OCR-related modifications. This audit did not overwrite, reset, or commit them.

## 7. Explicitly not supported / not in this baseline

- Book/curriculum layer.
- Automatic merge of a question that truly spans pages.
- Full handwritten formula/process semantic grading; such cases go to `needs_review`.
- Complex ReportLab formula fidelity.
- Formal promotion of acceptance data `qcore_six_subject_accept_01` into `qcore_g4_final_01`.
- Multi-tenant/SaaS authentication redesign.

## 8. Historical / inactive assets

- `DeepTutor/data/photo_unknown`, `data/worksheets`, `data/paper_sheets`: historical E2E artifacts; not automatically active when `DEEPTUTOR_HOME` is set.
- `DeepTutor/web/lib/qcore-adapter/qid-map-g4.json` (if present): legacy display map; current client imports `qid-map-current.json`.
- Root `Question Core/g3b2_mig_*`, `pytest-of-*`, `.pytest_cache`, `pytest_tmp`: test/migration scratch; not imported by formal services.
- Preprocessing `.pytest_work`, `attacks`, `Docs/COORDINATION`: historical/test/coordination material; not producer runtime entrypoints.
- `_recovery/`, `_acl_reports/`, `data-gym-cache/`, `_dsh*`: audit/test/recovery side assets; not part of formal runtime.

These are recorded as inactive/historical; absence from the active path is the important property.
