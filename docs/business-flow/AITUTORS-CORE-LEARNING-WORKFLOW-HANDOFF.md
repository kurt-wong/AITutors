# AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01 — Handoff

- Date: 2026-12-01
- MIMO verdict: **PASS · WITHIN SCOPE**
- Scope: QCore 正式题目 → DT 教学呈现 → 纸笔 PDF → 作答照片 OCR → 客观题评分 → LearningEvidence/ErrorRecord/SRS/Mastery/Recommendation
- Not in scope: Book/课程层、复杂手写公式/过程自动评分、真正跨页题目自动合并

## 1. MIMO 保留项（必须在后续使用中遵守）

1. **Knowledge mapping is provisional**
   - 169 published questions; 162 mapped; 7 explicit `no_match`; 439 mapping rows.
   - confidence 0.5–0.7, lexical canonical_name/alias candidate mapping.
   - Allowed: knowledge chips, exploratory recommendation, evidence accumulation.
   - Not allowed: strict learning-path gate or sole basis for formal mastery judgement.

2. **`DEEPTUTOR_HOME` must be set in production**
   - With env set, writes go to `<DEEPTUTOR_HOME>/data/{worksheets,paper_sheets,photo_unknown}`.
   - Without env, writes fall back to `./data/` under the current working directory.
   - Verified both paths; historical artifacts remain under `DeepTutor/data/` and are not tracked by Git.

3. **Objective vs subjective grading**
   - Deterministic grading: single/multi choice, fill/grammar with explicit scalar answer.
   - `needs_review`: composite/structured, subjective, source_conflict, low confidence, missing explicit answer.
   - Do not describe PaddleOCR integration as complete handwriting formula/step understanding.

4. **Test runtime**
   - Use `D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe` for tests.
   - System Python remains partial and is not the verification runtime.

5. **Known existing failure**
   - `Question Core/tests/strict_adapter/test_q14_attribution.py::test_ambiguous_evidence_is_explicitly_unattributed` remains the pre-existing failure.
   - Full strict_adapter: 469 passed, 1 failed.

6. **Known non-blocking presentation/engineering boundaries**
   - `short_answer` composite display can repeat values; recorded as a presentation defect.
   - Physical print/scan chain is not independently verified by MIMO; browser software E2E is verified.
   - `web/next-env.d.ts` is a tracked generated file with a local diff; do not mix into business commits.
   - `data/user/settings/auth.json`, `_recovery/`, root `data/`, `AGENTS.md`, Preprocessing existing changes must not be committed.

## 2. Database / dataset boundary

- This round verified: **`qcore_six_subject_accept_01`**
  - 175 questions / 193 revisions / 169 published state / 796 evidence records.
- Formal library (not promoted by this round): **`qcore_g4_final_01`**
  - Different published set; do not infer equivalent deployment from the acceptance run.
- `qid-map-current.json`, `asset-map-current.json`, knowledge map artifact and TSC bundle scripts are snapshots tied to the acceptance DB.
- Before formal deployment:
  - state which QCore DB is authoritative;
  - verify the formal published set and revision IDs;
  - regenerate qid/asset/knowledge maps against that snapshot;
  - regenerate TSC bundle cache if question revisions changed.

## 3. Runtime start (verified pattern)

```powershell
$env:QCORE_STUDENT_API_PORT='8811'
$env:PYTHONPATH='D:\Project\AITutors\Question Core'
Start-Process D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe `
  -ArgumentList '-m','strict_adapter.student_api_server' `
  -WorkingDirectory 'D:\Project\AITutors\Question Core'

$env:TSC_SERVICE_TOKEN='<token>'
$env:PYTHONPATH='D:\Project\AITutors\Teaching Script Compiler'
Start-Process D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe `
  -ArgumentList 'C:\Windows\Temp\run_tsc_8820.py' `
  -WorkingDirectory 'D:\Project\AITutors\Teaching Script Compiler'

$env:DEEPTUTOR_HOME='D:\Project\AITutors\DeepTutor\data_e2e'
$env:AUTH_ENABLED='false'
$env:QCORE_STUDENT_API_BASE='http://127.0.0.1:8811'
$env:TSC_BASE_URL='http://127.0.0.1:8820'
$env:PYTHONPATH='D:\Project\AITutors\DeepTutor'
Start-Process D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe `
  -ArgumentList '-m','uvicorn','deeptutor.api.main:app','--host','127.0.0.1','--port','18010' `
  -WorkingDirectory 'D:\Project\AITutors\DeepTutor'

$env:DEEPTUTOR_API_BASE_URL='http://127.0.0.1:18010'
$env:BACKEND_PORT='18010'
Start-Process 'C:\Program Files\nodejs\node.exe' `
  -ArgumentList 'node_modules/next/dist/bin/next','dev','-p','3782' `
  -WorkingDirectory 'D:\Project\AITutors\DeepTutor\web'
```

Test commands:

```powershell
$py='D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe'
Set-Location 'D:\Project\AITutors\Question Core'
& $py -m pytest -q tests/strict_adapter
Set-Location 'D:\Project\AITutors\DeepTutor'
& $py -m pytest -q tests/test_practice_acceptance_auth.py tests/test_practice_submission_proxy.py tests/test_worksheet_api.py tests/test_paper_grading_api.py tests/api/test_qc_learning.py
Set-Location 'D:\Project\AITutors\Teaching Script Compiler'
& $py -m pytest -q tests
& $py D:\Project\AITutors\DeepTutor\runs\verify_169_bundles.py
```

## 4. Git state at handoff

- Root: `b96e14735`（handoff commit；pushed）, branch `main`, remote `origin/main` same hash.
- DeepTutor: `333dc859d`, branch `aitutor/deeptutor-integration`, remote `fork` **pushed** (same hash).
- Preprocessing: `3a5e822`, remote `origin/main` same hash; working tree has pre-existing modifications, **not pushed**.
- Submodule pointers:
  - DeepTutor `333dc859d`
  - Preprocessing `3a5e822`
- Push evidence:
  - `09a82c572..dc2a8c1ee main -> main`
  - `e7d525a88..333dc859d HEAD -> aitutor/deeptutor-integration`
- This handoff commit is pushed; do not mix untracked test/recovery files.

## 5. Accepted boundaries

- Browser software E2E: verified (169 questions, answer reveal, PDF, question photo/Unknown, whole-sheet upload, mastery/recommendation).
- Physical print/scan: not independently verified.
- Book/curriculum: not started.
- Real cross-page question merge: not implemented; continuation text is preserved for review.
- Complex handwritten formula/step auto-grading: not implemented; goes to `needs_review`.
