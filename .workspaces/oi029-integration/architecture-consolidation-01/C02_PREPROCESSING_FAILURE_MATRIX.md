# C-02 Preprocessing Failure / Recovery Matrix — DSH Evidence

- Date: 2026-12-27
- Scope: C-02 only; no historical production changes.
- Overall: most cases PASS; **2 cells OPEN** (admission failure + transaction rollback isolation; true worker timeout boundary) — accepted with documented limitations. Some negative-path cases remain not fully exercised.

| Case | Status | Evidence |
|---|---|---|
| Unsupported upload suffix | PASS | `bad.exe` POST returned HTTP 422 `unsupported file suffix`; captured 2026-12-27T04:54:51Z (C-02 clock) |
| OCR failure | PASS (observed) | pre-fix image task `961705ef...` failed with TSC OCR HTTP 503 / proxy refused; recorded `failed`, not success; direct-mode fix later made OCR work |
| LLM failure | PASS (observed) | large DOCX `be39587f...` failed due `max_tokens=16000` truncation; 75KB DOCX `8c8f7601...` terminal `failed` |
| Mapping failure | PASS (observed) | old figure-image task `ca85ef5e...` had 3 map_failed due missing image_assets; M1 fix; retest `572ce25a...` 3/3 admitted |
| Admission failure + transaction rollback | NOT FULLY EXERCISED | no isolated rejected-admission/rollback test; completed runs show rolled_back=0 |
| Worker timeout | NOT FULLY EXERCISED | long DOCX/Llm failures observed; no clean subprocess timeout boundary test |
| Worker exit/restart recovery | PASS | service restart requeued task `8c8f7601...`; attempts incremented (2), persisted task reclaimed |
| Limited retry + final failure | PASS | large DOCX failed; 75KB DOCX terminal `failed`; retry status persisted |
| Duplicate task idempotency | PASS | duplicate PDF returned existing task `3f96aff6...` with `idempotent_reuse=true` |
| Completed task repeat | PASS | same request returns existing completed task, no new task |
| Task state vs persisted result | PASS | D7 runs show succeeded + manifest + admission summaries; failed tasks remain failed; publication state history dump |
| Publication/Student API/DT consumption | PASS | formal approve/publish; Student API HTTP 200; Practice submit HTTP 200; Learning record `c02-acceptance-image-1` saved |

Artifacts added under C-02 `oi029-final-completion/evidence/preprocessing/`:
- `state_publication_dump.json`
- `student_api_publication.json`
- `practice_submit_response.json`
- `learning_record_acceptance_image.json`

Open items for MIMO: admission rollback and true worker-timeout boundary; these are not presented as passed.

> Governance baseline document — solidified in task `AITUTORS-UNIFIED-ARCHITECTURE-GOVERNANCE-DOCUMENTS-SOLIDIFICATION-01` (2026-12-27). The 2 OPEN cells remain OPEN; C-02 Runtime is `ACCEPTED WITH DOCUMENTED LIMITATIONS`.
