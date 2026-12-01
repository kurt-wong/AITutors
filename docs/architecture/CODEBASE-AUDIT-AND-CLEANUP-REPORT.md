# AITUTORS-PRE-REAL-USAGE-CODEBASE-AUDIT-AND-CLEANUP-01 — Audit Report

- Date: 2026-12-01
- Executor: DSH
- Scope: AITutors Root, DeepTutor, Preprocessing
- Nature: runtime-path audit and engineering baseline; not a business redesign and not a cleanup-rate exercise
- No C: drive deletion; no formal DB mutation; no reset of Preprocessing worktree

## 1. Starting baseline

| Repository | Branch | HEAD | Remote | Worktree |
|---|---|---|---|---|
| AITutors | `main` | `d6b6c4285` | `kurt-wong/AITutors` | dirty: `AGENTS.md`, submodule dirt, untracked test/recovery data |
| DeepTutor | `aitutor/deeptutor-integration` | `333dc859d` | `kurt-wong/DeepTutor` (fork) | only `web/next-env.d.ts` tracked diff + untracked caches |
| Preprocessing | `main` | `3a5e822` | `kurt-wong/Aitutors-preprocessing` | pre-existing OCR modifications (8 tracked files) + untracked outputs |

Submodule pointers:

```text
DeepTutor      333dc859d
Preprocessing  3a5e822
```

Preprocessing pre-existing changes were recorded but never reset, overwritten, or committed.

## 2. Findings by repository

### 2.1 AITutors / QCore

Confirmed:

- Formal student entry is `Question Core/strict_adapter/student_api_server.py`; formal routes are `/student/questions`, `/student/questions/{id}`, `/internal/published/{id}`.
- QCore remains the sole official question/revision/answer fact source.
- Published detail returns content + answers + explanations + knowledge mappings; `X-QCore-Teaching-Content` is compatibility only.
- Student identity fields are `question_id` and `revision_id`; DeepTutor consumes those IDs rather than local question rows.
- Knowledge map consumption is artifact-backed: 169 published, 162 mapped, 7 `no_match`, 439 rows; mapping is explicitly provisional.
- V3 references in QCore are in documentation/tests/verification scripts, not in the formal Student API path.
- Historical migration/test dirs (`g3b2_mig_*`, `pytest-of-*`, `.pytest_cache`, `pytest_tmp`) are not imported by the API service.

Risks / retained:

- `qcore_six_subject_accept_01` is the verified dataset, not `qcore_g4_final_01`; this is a deployment/promotion boundary, not a code bug.
- `Question Core/acceptance_candidate_server.py` is an acceptance tool; its answer visibility was aligned with Student API but it is not the student runtime.
- Old QCore verification scripts (`run_phase_c.py`, `run_c_closure.py`) remain as historical test/closure tools; no formal service imports them.

### 2.2 DeepTutor

Confirmed:

- Formal practice page: `/learning/practice/qcore`.
- Formal question read path: QCore Student API through DeepTutor proxy; no direct PostgreSQL read from the practice path.
- `qid-map-current.json` / `asset-map-current.json` are display/index snapshots, not question facts.
- Old `qid-map-g4.json` is not imported by the current qcore client; `qid-map-current.json` is the active import.
- Paper/photo flow writes only question identity and learning records; Unknown Session does not create attempts/errors.
- Subjective/composite/conflict/insufficient evidence goes to `needs_review`; not auto-graded.
- `DEEPTUTOR_HOME` is the runtime root; unset falls back to cwd, set writes under `<home>/data`.
- `DeepTutor/data` historical artifacts remain; current audit E2E uses `DeepTutor/data_e2e`.
- No competing official question table was found in the practice path.

Risks / retained:

- Stale comments referring to `qid-map-g4` / `qcore_g4_final_01` were corrected in the active client/provider comments.
- `DeepTutor/data/photo_unknown`, `data/worksheets`, `data/paper_sheets` historical artifacts are retained and not tracked.
- `web/next-env.d.ts` has a local tracked diff; it is generated and was not committed.
- `runs/`, `data-gym-cache`, lock files and E2E scratch are excluded from business commits.

### 2.3 Preprocessing

Confirmed:

- Producer code lives in `Preprocessing/ocr_service` and `Preprocessing/scripts`; Manifest/Adapter work feeds QCore candidate construction.
- Active OCR entry: `ocr_service/batch_convert_pdf.py` / OCR watchdog, plus `scripts/pac_ocr_runner.py` for direct PaddleOCR-VL batch and `scripts/reslice_pipeline.py` for reslice/Manifest.
- `scripts/ocr_layout.py` supplies layout evidence; `reslice_pipeline.py` consumes OCR Markdown/JSON evidence.
- No active production import of a V3 consumer (`preprocessing_consumer`, V3 backend app) was found in `scripts/` or `ocr_service/`.
- V3 references are in docs/contracts, tests, `attacks`, and `.pytest_work`; they are not producer runtime imports.
- README still describes an old absolute path `D:\Project\Papers`; recorded as a documentation discrepancy and left unchanged to avoid mixing the dirty Preprocessing worktree.
- Pre-existing OCR modifications in 8 tracked files were preserved untouched.

## 3. Cross-repository runtime audit

Formal services verified:

| Service | Port | Verified |
|---|---|---|
| QCore Student API | 8811 | yes |
| TSC API | 8820 | yes |
| DeepTutor backend | 18010 | yes |
| DeepTutor web | 3782 | yes |
| Asset server | 8812 | optional; not required by this smoke |
| Interactive Lesson | 8821 | optional; not required by paper loop |

Smoke used isolated `DEEPTUTOR_HOME=D:\Project\AITutors\DeepTutor\data_e2e`:

- QCore list/detail 200; same `question_id/revision_id`.
- DeepTutor proxy detail 200; same IDs; answers present.
- Worksheet 200; PDF 200 with `%PDF-`.
- TSC catalog 200 with 169 questions; teaching bundle 200 for the sampled question.
- Browser route returned 200; prior full browser E2E recorded 169 questions, answer reveal, PDF popup, question-photo Unknown Session, sheet upload, mastery/recommendation.

No service was left running after the audit; 8811/8820/18010/3782 are not listening.

## 4. Fixes made

1. Added a stable TSC launch entry: `Teaching Script Compiler/run_tsc_server.py`.
   - Replaces the temporary `C:\Windows\Temp\run_tsc_8820.py` used in earlier verification.
   - Uses `create_app(load_settings())`.
2. Corrected stale QCore adapter comments that referred to `qid-map-g4` / `qcore_g4_final_01`; active source is `qid-map-current.json` and the verified acceptance snapshot.
3. Fixed printable worksheet rendering in `deeptutor/services/worksheet/pdf.py`:
   - LaTeX/Markdown is converted to printable Unicode/ReportLab sub/superscript text;
   - duplicate option labels (`A. A.`) are stripped from display;
   - QCore table blocks render as real tables;
   - image blocks are constrained to 85mm × 80mm with aspect ratio preserved;
   - separator-only `---` lines are omitted.
4. Added architecture/runtime/audit documents (this report set).
5. No business logic changes, no schema changes, no data migration, no V0.1-usable changes, no security re-opening.

## 5. Cleanup decisions

No destructive cleanup was performed. This is deliberate: the evidence did not justify deleting historical assets, and the task prohibits deleting unique source evidence/history.

| Item | Decision | Reason |
|---|---|---|
| Root `_recovery/`, `_acl_reports/`, `_dsh*`, `data-gym-cache`, `console.log('ERR'` | RETAIN_UNCERTAIN / excluded | recovery/test/review artifacts; not formal runtime; no safe deletion proof |
| `Question Core/g3b2_mig_*`, `pytest-of-*`, `.pytest_cache`, `pytest_tmp` | RETAIN_UNCERTAIN | test/migration scratch; not imported; preserve for traceability |
| DeepTutor `data/photo_unknown`, `data/worksheets`, `data/paper_sheets` | RETAIN_HISTORICAL | prior E2E artifacts; excluded from Git; new writes go to configured home |
| DeepTutor `qid-map-g4.json` | RETAIN_LEGACY | inactive; no current import; delete only after explicit owner decision |
| Preprocessing `.pytest_work`, `attacks`, docs/coordination | RETAIN_HISTORICAL | test/contract/history; not producer runtime |
| Preprocessing pre-existing OCR modifications | RETAIN_UNCOMMITTED | owner work; must not be mixed or overwritten |
| TSC `data/qcore/bundles` | RETAIN_INPUT | input question bundles, not stale generated output |
| TSC `data/scripts/**/script.json` | ACTIVE_CACHE | regenerated 169/169; can be rebuilt |

A-class cleanup candidates exist but were not deleted because “no current caller” was not sufficient proof for each artifact. The active runtime no longer depends on them.

## 6. Tests and results

- QCore strict_adapter: 469 passed, 1 pre-existing q14 failure.
- QCore Student API/mapping: independent 18 passed (DSH subset 16).
- DeepTutor practice/worksheet/paper/qc-learning: independent 36 passed (DSH subset 30).
- TSC unit tests: 66 passed.
- TSC bundles: 169/169 after forced rebuild with current compiler.
- Next/TypeScript: `tsc --noEmit` exit 0.
- Runtime smoke: QCore/DT identity, PDF, TSC bundle verified.

System Python is partially repaired and is not the test runtime. Tests use `DeepTutor/.venv`.

## 7. Data integrity

- No QCore production rows were modified by this audit.
- Smoke worksheet/PDF writes went to `data_e2e/data/worksheets` (home set).
- No test data written to formal learning DB.
- Acceptance dataset remains `qcore_six_subject_accept_01`; formal `qcore_g4_final_01` was not promoted or modified.
- Preprocessing source PDFs/OCR evidence were not deleted or rewritten.

## 8. Git result

See final report for hashes after this audit commit. The audit commit contains only this documentation, the TSC launch entry and comment corrections.

Known excluded worktree items:

- Root `AGENTS.md`, Preprocessing existing diff, root `data/`, `_recovery/`, `_acl_reports/`, caches.
- DeepTutor `web/next-env.d.ts`, caches/locks.
- Preprocessing all pre-existing modifications.

## 9. Remaining limitations

- Knowledge mapping is provisional and 7 questions have no match.
- Physical print/scan was not independently re-verified in this audit.
- Book/curriculum, cross-page automatic merge and complex handwritten process grading remain out of scope.
- Acceptance DB and formal DB remain distinct; promotion is a deployment decision.
- Preprocessing README still points to an old absolute path; left unchanged because of the dirty worktree.

## 10. Conclusion

The formal runtime path is identifiable and repeatable:

```text
QCore 8811 → DeepTutor 18010/3782, TSC 8820, optional asset 8812
```

QCore remains the single question fact source; DeepTutor practice consumes it through the Student API proxy; TSC is a service, not a second question store; Preprocessing is a producer; V3 is not in the producer runtime. The audit found no confirmed blocker requiring destructive cleanup, and no formal data mutation was performed.

Status: **READY FOR MIMO INDEPENDENT REVIEW** (not self-certified).
