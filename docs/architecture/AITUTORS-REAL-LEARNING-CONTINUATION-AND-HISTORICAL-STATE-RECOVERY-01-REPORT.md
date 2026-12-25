# AITUTORS — REAL-LEARNING CONTINUATION AND HISTORICAL STATE RECOVERY-01

- Date: 2026-12-25
- Executor: DSH
- Independent reviewer: MIMO (read-only; final verdict **PASS WITH DOCUMENTED LIMITATIONS**; see `AITUTORS-REAL-LEARNING-CONTINUATION-AND-HISTORICAL-STATE-RECOVERY-01-MIMO-REVIEW.md`)
- Code/data baseline: C-08 candidate, Root `ee1c2cc3c135882e117c5d5e6ad37fa2247bb93b`, DeepTutor `0f40be3973025603a9b199a1c363cbafea75cdf9`, Preprocessing `dca741f83e960a5c23fa30948f134a4e5f219a13`, branch `candidate/deployment-readiness-2026-12`; C-02 candidate image `c02-ee1c2cc3`.
- Phase-1 changes: inventory fix committed to Preprocessing `fd26663f...`; this docs/memory commit is being finalized in the C-09 worktree; no production/C-02/Windows update. OI-029/OI-030 remain separate.
- Production Cutover: **NOT AUTHORIZED.**

## 1. Execution summary

This task recovered existing business history and current state rather than rebuilding capabilities. It found:

- LML native teaching-material integration is **implemented and live** in 3 Mastery topic paths (26 sources; 21/36/39 knowledge points), but those topics have no learning evidence/attempts yet.
- Existing DeepTutor learning records, grading, self-evaluation, AI analysis, SRS and image-paper import data are present (834 notebook entries, 86 review states, 1,870 evidence rows, 1,821 attempts).
- Historical image import is a **student-paper JPG import pipeline**; it is not the same as an interactive “upload a question photo → add to practice/wrong-question bank” flow. The latter is not implemented.
- Standard A/B and the C-03 target fix are implemented; LLM understanding receives the full line plane. The deterministic admin-prefix heuristic still has a documented residual (OI-030).
- QCore has a file-derived question→knowledge mapping artifact, but it covers only **169 historical questions (162 mapped / 7 no_match)**; DeepTutor QCore practice consumes it, while Mastery Path topic knowledge points use separate mastery-local IDs. The full LML/Mastery Knowledge Point → current QCore question → student evidence chain is **not implemented** (OI-029).
- One small, evidence-backed current-scope gap was fixed in an isolated worktree and committed to Preprocessing (`fd26663f...`): exam inventory now recognizes JPG/JPEG/PNG so the existing `parse-image` phase can see images; inventory→batch listing→synthetic parse/Manifest evidence passed.

No production database, Windows 8668, NAS historical Stack, C-02 Stack, image, volume or service was modified by this task. Only project documentation/memory were updated; code changes are isolated and uncommitted.

## 2. Actual code baseline

C-08 candidate baseline (current):

| Repo | Branch | SHA |
|---|---|---|
| Root | `candidate/deployment-readiness-2026-12` | `ee1c2cc3c135882e117c5d5e6ad37fa2247bb93b` |
| DeepTutor | `candidate/deployment-readiness-2026-12` | `0f40be3973025603a9b199a1c363cbafea75cdf9` |
| Preprocessing | `candidate/deployment-readiness-2026-12` | `dca741f83e960a5c23fa30948f134a4e5f219a13` |

Root Gitlinks match DeepTutor/Preprocessing. Main worktrees remain dirty historical development trees; current clean code was read from the C-08 fresh clone/worktrees. Windows 8668 remains the historical production entry and was not updated.

## 3. Historical recovery scope and method

Reviewed: current candidate code; authority docs; `.agents/memory`; `docs/history`; `docs/architecture`, `docs/reports`, `docs/quality`, `docs/business-flow`; `.workspaces/c02`, `c03-c07-execution`, `c08-remediation`, phase/p1/p2/p3 workspaces and MIMO historical records; read-only Windows DeepTutor SQLite and production PostgreSQL counts; current inventory/source code. Historical conclusions were checked against current code/data where feasible; no historical report was treated as current authority without verification.

## 4. Business-domain historical and current state

| Domain | Historical implementation/evidence | Current code / live data | Current status |
|---|---|---|---|
| LML native Mastery Path integration | `AITUTORS-MASTERY-LML-RETRIEVAL-01` (2026-12-09, implemented); `AITUTORS-MASTERY-LML-NATIVE-INTEGRATION-01` (Owner accepted with limitations; `TopicSourceKind.TEACHING_MATERIAL`, TopicMaterials, read_source, grounding, citation, source APIs, new-topic frontend wizard) | `learning/lml.py`, `learning/models.py`, `learning/topic_materials.py`, `learning/topic_generation.py`, `learning/lesson_evidence.py`, `api/routers/dashboard.py`, `mastery_path.py`; live 3 topic paths with 21/36/39 KPs and 26 topic sources (23 teaching_material + 3 goal) | `VERIFIED` for native LML/source/citation path; existing-topic sources-edit frontend remains `IMPLEMENTED_UNVERIFIED` (backend `PUT /topics/{path_id}/sources`, no web caller) |
| Mastery Path evidence/progress | Mastery Path acceptance and learning-record history; topic paths existed | 3 topic paths have 0 evidence/attempts; separate `student-papers` path has 1,870 evidence/1,821 attempts; all `knowledge_point_id` empty; 0 mastery_levels | `PARTIALLY_VERIFIED` / `OPEN_DEFECT` (OI-029) |
| QCore question→knowledge mapping | `Question Core/strict_adapter/knowledge_map.py`; `question_knowledge_v1.jsonl`; QCore Student API detail `knowledge_mappings`; DeepTutor QCore practice consumes it | 169 historical rows / 162 mapped / 7 no_match; current QCore 228,506 questions; map is file-derived lexical, not a QCore DB table; Mastery topic KPs are `topic_..._kpN`, not QCore/kfch node IDs; no Mastery↔QCore question link | `PARTIALLY_VERIFIED` / `OPEN_DEFECT` (OI-029) |
| Image-paper practice import (student JPG papers) | Jojo student-paper pipeline (2026-12-12→16); real JPG/Manifest→LearningStore; reports `jojo_practice_learning_record_01`, `jojo_learning_evidence...02`, `jojo_answer_evidence...03`, notebook sync/asset repairs | `services/student_paper/*`, `services/preprocessed_papers.py`, `services/practice/*`; live 834 notebook entries, 86 review states, 1,870 evidence, 1,821 attempts | `VERIFIED` (historical + current data); current real-JPG test skipped in fresh clone because sealed run artifacts absent |
| Interactive photo question import → practice/error bank | TSC photo search/targeted QCore/teaching pages existed; O-06 noted the upload/match chain was not fully landed | photo endpoints exist but explicitly return `created_learning_record: false`; practice imports are text files only; no image→practice/wrong-question import path | `NOT_IMPLEMENTED` for that product path; `VERIFIED` only for TSC photo OCR/search |
| Learning records/grading/self-eval/AI/SRS | `AITUTORS-REAL-LEARNING-LOOP-P1-01` (accepted); Jojo learning-record and notebook-sync tasks; MIMO accepted with limitations | `LearningStore`, `LearningEvidence`, `QuizAttempt`, `ErrorRecord`, `RepetitionState`; grading/`paper_grading.py`, `student_paper/*`, `learning/*`; live 1,870 evidence/1,821 attempts/1,170 repetition states/187 errors (101 legacy retained + 86 current: 80 active + 6 review); 834 notebook/86 review | `VERIFIED` for records/grading/SRS; mastery linkage remains partial |
| Composite Standard A/B and LLM context | OD-16; closed 983 (73 A/649 B/259 S/2 U); Phase B real LLM; C-03 target fix committed `dca741f8` | `composite.py` standards; `llm_understanding.build_prompt` passes full line plane; deterministic `segment.py` has admin-prefix heuristic; target 2023 sample 19/19 standalone; MIMO reproduction shows passage containing `准考证` can still lose Standard B | Standard A/B + target `VERIFIED`; heuristic residual `OPEN_DEFECT` (OI-030) |
| Multi-format (current scope DOC/DOCX/PDF/JPG/JPEG/PNG) | Historical DOC→DOCX conversion; PDF/DOCX; Jojo JPG via reslice learning_record; C-08 TSC direct OCR | `extract.py` DOCX/PDF/images; DOC converted-DOCX; TSC HTTP JPG/PNG/PDF; image requires OCR evidence; `inventory.py` excluded images while `batch.py --phase parse-image` queried them | PDF `VERIFIED`; DOCX/JPG/PNG `PARTIALLY_VERIFIED`; DOC conversion only; full same-sample chain `PARTIAL`; inventory gap fixed in Preprocessing commit `fd26663f...` |
| Historical question-bank quality | Identity/occurrence/reconciliation reports; 228,506/246,164 baseline; T8 498 protection; identity fingerprints/revisions/instances; no new full audit | QCore current 228,506 questions/246,164 revisions; LML 159/12,973/19,225; identity/state/revision schemas present; 169-question knowledge map; T8 498 located but Owner sign-off open | Identity/Revision/Instance/Admission/Publication **code/schema VERIFIED; historical production evidence; not re-audited in this task**; knowledge mapping partial; T8 498 protection `OPEN`; no full new audit |

## 5. Mastery Path / LML / QCore / wrong-question actual relationship

Present pieces:

1. **LML → Mastery TopicSource → Knowledge Point → Citation**: live and verified. Three topic paths have LML sources and 21/36/39 KPs; current LML has 159 materials/12,973 units/19,225 chunks.
2. **QCore → QCore-practice knowledge node**: code path exists. QCore Student API detail returns `knowledge_mappings`; `practice.py::_primary_knowledge` uses primary mapping to set `knowledge_point_id` and QCore mastery summary groups evidence by node. The map currently covers only 169 historical questions.
3. **Mastery Path → mastery quiz**: uses mastery-local KPs and LLM-generated quiz cards; no QCore question ID is attached.
4. **Student paper/learning records → error/mastery**: 834 notebook, 86 review states, 1,870 evidence, 1,821 attempts exist; evidence has empty `knowledge_point_id`, and the 3 LML-grounded mastery topics have no attempts/evidence.

Missing end-to-end link:

- No shared identity between Mastery Knowledge Points (`topic_..._kpN`), LML materials (`lm-...`), QCore question knowledge nodes (`kfch...`), and QCore question IDs.
- QCore knowledge map stops at 169 historical questions; current 228,506 questions are not mapped.
- Student-paper attempts/errors are not linked to knowledge nodes; no cross-session Mastery Path evidence progression for the LML-grounded topics.

Classification: **NOT_IMPLEMENTED (OPEN_DEFECT / OI-029)** for the full expected chain. Existing LML/QCore/practice pieces should be reused, not replaced. No new knowledge graph/DB/schema was created.

## 6. Image practice import and wrong-question import: important distinction

- **Verified existing flow:** offline/student-paper JPG import into DeepTutor learning records and error state, with 834 notebook entries / 86 review states / 1,870 evidence and historical real-JPG E2E evidence. This is the Jojo student-paper pipeline; it is not a generic “upload question image into question bank” UI.
- **Existing photo search:** `/api/practice/qcore/photo/regions`, `/qcore/photo/question`, `/qcore/photo/unknown/*` perform TSC OCR/candidate matching and explicitly do not create attempts/error records. Thus photo OCR/search is verified, but image→practice/wrong-question import is not implemented.
- **Text import:** practice question-bank imports accept `.xlsx/.csv/.tsv/.json`, not images (current product boundary).
- No attempt was made to build a new image question-import system; this is an evidence-based gap, not a reason to rebuild historical Jojo capability.

## 7. Learning records, grading and mastery

Verified current code/data:

- Native LearningStore/SQLite: 1,870 learning evidence, 1,821 quiz attempts, 1,170 repetition states, 187 errors (101 retained legacy errors + 86 current errors: 80 active + 6 review) in the current Jojo profile.
- Notebook projection: 834 entries; 86 practice review states; historical notebook sync/asset repairs are preserved.
- Grading: objective deterministic grading; subjective/unsupported answers remain `ungraded`/`needs_review`; no false correctness; self-evaluation maps to declared quality; AI analysis marks `official_answer=false`.
- Live Mastery Paths: 4 paths (3 teaching-material topics + `student-papers`); 3 topics have 26 sources/knowledge points and no activity; `student-papers` has the 1,821 attempts/1,870 evidence but no knowledge_point_id.

Conclusion: **records/grading/self-eval/AI analysis/SRS VERIFIED; Mastery/progress/knowledge linkage PARTIALLY_VERIFIED / OPEN_DEFECT.**

## 8. Composite and Preprocessing current state

- Standard A/B rules are unchanged and present in `composite.py`.
- LLM path (`llm_understanding.build_prompt`) receives the full line-plane context and returns Standard A/B JSON; it does not use the deterministic admin-prefix anchor heuristic.
- Deterministic `segment.py` (used by `batch.py`/`dual_source.py`) contains the C-03 admin-prelude fix. The C-08 target sample is fixed; the heuristic still has a documented residual where a genuine passage containing an anchor term (e.g. `准考证`) can lose material (OI-030).
- C-08 real LLM run on the 2023 English DOCX produced 17 units/5 composites/4 invalid composite refs; invalid units were not admitted. This is real LLM variance and prevents claiming full chain completion.

## 9. Six target formats

| Format | Current support | Status |
|---|---|---|
| PDF | `extract.pdf_lines`; TSC HTTP real PDF OCR; historical native PDF | `VERIFIED` (samples) |
| DOCX | `extract.docx_lines`; real LLM and TSC embedded-image runs | `PARTIALLY_VERIFIED` (same-sample chain partial) |
| DOC | converted DOCX via existing batch `artifacts/doc_converted`; no native DOC parser | `PARTIALLY_VERIFIED` via conversion; native `NOT_IMPLEMENTED` |
| JPG/JPEG | TSC HTTP OCR, Preprocessing image OCR evidence; `.jpeg` suffix supported; JPG real sample verified | `PARTIALLY_VERIFIED` (JPEG suffix not separately sampled) |
| PNG | embedded real PNG TSC HTTP 200; direct converted PNG provider failure; TSC allowlist supports PNG | `PARTIALLY_VERIFIED` |
| TIFF/BMP | outside current delivery target; direct OCR works, TSC HTTP 415 | `DEFERRED` / not targeted |

Current code defect found: `exam_import/inventory.py` only indexed DOC/DOCX/PDF although `batch.py --phase parse-image` expects image rows. The minimal fix adds JPG/JPEG/PNG detection, tests, and synthetic inventory→batch listing→parse/Manifest evidence; committed to Preprocessing `fd26663f...` and included in Phase-1 Root Gitlink. Status: `VERIFIED` for inventory/consumer path; no OCR success fabricated.

## 10. Historical question-bank quality

- Current Windows production counts (read-only, 2026-12-25): QCore `qcore_six_subject_accept_01` 228,506 questions / 246,164 revisions; LML 159/12,973/19,225. NAS historical production: QCore 229,004 / 246,662; LML 193/13,817/20,440 (C-08 production protection record). These are different environments and must not be merged.
- Historical identity/occurrence/reconciliation evidence exists (exact/same-fingerprint/EXACT_STEM_VARIANT rules, Revision/Instance, production activation records). This task did not rerun 228k audits.
- `question_knowledge_v1.jsonl`: 169 rows, 162 mapped, 7 no_match; lexical candidate map from 2026-12-01, not current production-wide. This is OI-029.
- T8 498 protection: 498 = NAS unpublished 512 − Windows unpublished 14; operational protection remains; Owner sign-off/list remains open (OI-007). No state change was made.

## 11. Limited optimization and tests

Only one code change was made, in isolated worktree `D:\Project\AITutors\.workspaces\real-learning-continuity\worktrees\preprocessing` (base `dca741f8...`):

- `exam_import/inventory.py`: add `.jpg/.jpeg/.png` to `EXT_KIND`, JPEG/PNG signature detection and extension-mismatch handling.
- `tests/test_inventory_images.py`: 2 tests for image discovery/format sniff.
- Result: **2 passed** (`inventory-image-pytest.txt`), plus synthetic `inventory→batch._list_images` 3 rows and `parse_one→Manifest` (`inventory-e2e.txt`, `inventory-parse-e2e.txt`).
- Committed to Preprocessing `fd26663f...`; not in C-02 image. This is an evidence-backed limited fix for `batch.py --phase parse-image`, not a new import system.

Targeted current-code checks (not a repeat of full historical audits):

- DeepTutor targeted LML/teaching-material/student-paper/qc-learning tests: **36 passed, 2 skipped** (`.workspaces/c08-remediation/evidence/history-current-targeted-tests.txt`).
- QCore knowledge-map + question-identity tests: **9 passed** (`.workspaces/c08-remediation/evidence/history-current-qcore-targeted-tests.txt`).
- Historical C-08/C-03 target sample and C-04 TSC evidence remain valid; no new full production audit.

## 12. Documentation and memory updates

Updated existing authority/history documents (no new parallel authority document):

- `docs/operations/ENVIRONMENT_BASELINE.md` — 2026-12-25 C-08 candidate baseline addendum; Windows production/historical production separated.
- `docs/operations/RUNTIME_AND_DEPLOYMENT_OVERVIEW.md` — candidate C-02 `c02-ee1c2cc3`, production not authorized.
- `docs/history/OPEN_ISSUES_REGISTER.md` — OI-029 (Mastery/QCore/knowledge linkage), OI-030 (C-03 heuristic residual), OI-031 (candidate/production scope visibility); historical rows preserved.
- `docs/history/HISTORICAL_RECORD_INDEX.md` — C-02/C-08 and 2026-12-25 continuity milestones and current baseline.
- `.agents/memory/MEMORY.md` — current 2026-12-25 continuity section and old-state caveat.
- `.agents/memory/checkpoints/2026-12-25-real-learning-continuity.md` — checkpoint.
- This report: `docs/architecture/AITUTORS-REAL-LEARNING-CONTINUATION-AND-HISTORICAL-STATE-RECOVERY-01-REPORT.md`.

Important state caveat: these main-worktree docs/memory updates are **uncommitted**; the C-08 candidate clone still carries the 2026-12-23 document state (it has no OI-029/030/031). Many historical Jojo/qcore identity reports and the 2026-12-25 docs are untracked relative to Git. Do not treat them as committed candidate baseline documents; the candidate baseline remains `ee1c2cc3...`. Local branch refs in the original repository can lag `origin`; pair every branch citation with its SHA. This historical recoverability gap is itself an open consolidation limitation.

## 13. Unresolved items and recommended next steps

1. **OI-029 (Priority P0, not authorized to expand here):** decide shared knowledge-node identity and QCore question mapping extension beyond 169; link Mastery/LML KPs, QCore practice, student-paper errors and Mastery evidence. Do not build a second knowledge graph. Requires Owner scope/contract authorization.
2. **OI-030:** harden or explicitly accept C-03 deterministic heuristic residual; prefer LLM/full-context or leading-block design over keyword exception accumulation.
3. **Image import product gap:** if Owner wants interactive question-photo → practice/wrong-question bank, treat as separate feature; do not confuse with verified Jojo student-paper import.
4. **Inventory image patch:** committed to Preprocessing `fd26663f...` and Phase-1 Root Gitlink; C-02 image sync remains later phase.
5. **C-04 full chain:** continue only within authorized scope; 4 invalid composite refs and TIFF/BMP HTTP limitations remain.
6. **T8 498 sign-off**, C-06 cleanup, R01, RW-15/RW-21/RW-16, unknown dangling images remain separate protected/open items.

## 14. Protection confirmation

- Windows 8668 and formal QCore/LML/DeepTutor data: no writes; read-only counts only; 8668 remained HTTP 200.
- NAS historical `aitutor-production`: no change; NAS C-02: no change this task.
- No production schema change, migration, admission, publication, identity merge, volume delete, image rebuild, C-02 update, cleanup, commit or push.
- No secrets written to reports/logs; knowledge map/DB reads only.

## 15. Overall result

- Existing business capabilities recovered and indexed without rebuilding them.
- Current capability state is explicit: LML Mastery and Jojo learning records are real; interactive image question import and full Mastery↔QCore question↔evidence linkage are not implemented; C-03 heuristic residual remains; multi-format support is partial by evidence.
- One narrow inventory image fix is committed to Preprocessing (`fd26663f...`) and verified through inventory→batch image listing→synthetic parse/Manifest; not yet in C-02 image.
- Documentation and memory updated; MIMO independent review pending final report.

**MIMO final verdict: PASS WITH DOCUMENTED LIMITATIONS.** MIMO independently rechecked the baseline, SQLite counts, knowledge-map artifact, Mastery/QCore missing link, image-import distinction, C-03 residual, isolated inventory patch, and 8668 health; no critical issue changes current-task acceptance. Findings were documentation clarity/BOM/branch/count/path items; the final review record is `docs/architecture/AITUTORS-REAL-LEARNING-CONTINUATION-AND-HISTORICAL-STATE-RECOVERY-01-MIMO-REVIEW.md`.
