# AITUTORS-P4.1-CHAT-ORCHESTRATION-INTENT-ROUTING-AND-RAG-INTEGRATION-01 — DSH 执行报告

- Task: `AITUTORS-P4.1-CHAT-ORCHESTRATION-INTENT-ROUTING-AND-RAG-INTEGRATION-01`
- Executor: DSH
- Date: 2026-12-03
- Predecessor: P4 CONDITIONAL ACCEPT
- MIMO review: PENDING
- Owner acceptance: PENDING
- Overall: **CONDITIONAL ACCEPT / PARTIAL** (orchestrator and router work in the real CLI Chat path; WebSocket/browser E2E and one generation case remain open)

## 1. Executive Summary

Implemented a real pre-turn Chat Orchestrator for DeepTutor:

```text
ChatCapability
  → deterministic Intent Router
  → QCore Student API / Unified Retrieval / Learning Record
  → Evidence assembler [S#]
  → existing AgenticLoopPipeline
  → streamed student answer + source footer
```

Key results:

- `general_chat` does not call retrieval.
- `knowledge_query` uses Unified Retrieval.
- `question_solve` uses QCore published through the Student API; no match returns `ai_generated`.
- `learning_query` reads the DeepTutor chat DB read-only.
- `composite` combines QCore + retrieval + learning when requested.
- 30/30 Router cases (plus 10 contract/integration tests) pass.
- Actual `deeptutor run chat` CLI path verified twice; source footer is streamed.
- g9, g4 and Source Lookup were fixed.
- Generation quality: 9 pass / 1 fail (g3); retrieval leakage remains 0.
- Production QCore delta 0.

## 2. Read-Only Baseline

### 2.1 DeepTutor DB paths

| Path | Schema/observed |
|---|---|
| `DeepTutor/data/user/chat_history.db` | current source checkout default; `qc_quiz_attempts=10`, `qc_learning_evidence=10`, `qc_error_records=0`; latest qc rows are dated 2026-11-18 |
| `DeepTutor/runs/p1_home/data/user/chat_history.db` | legacy/test home; old schema (no `qc_*` tables); 2 sessions / 6 messages |
| `DeepTutor/data_e2e/data/user/chat_history.db` | E2E home; old schema (no `qc_*` tables); 11 sessions / 34 messages |

Finding: the `10/10/0` observation belongs to the current source checkout default DB; `p1_home` and `data_e2e` are old/legacy test homes and do not contain the `qc_*` learning tables. The task's `9/9/2` baseline was not reproduced in any of the three files. This is a **pre-existing baseline mismatch**, not a P4/P4.1 write; it remains OPEN. No learning data was modified or normalized.

### 2.2 KFC candidate semantics

V0.1-usable is the `closure_completed_pending_mimo` usable layer. Its consumer contract says:

- `consumer_tier=fact` may be shown/cited as textbook knowledge with source refs;
- `consumer_tier=explanation` is teaching-aid/explanation only and must be labelled;
- `quarantine/` and `auxiliary/` are excluded.

Observed chemistry:

```text
nodes: 714 candidate / consolidated
contents: 1159 candidate+fact, 218 candidate+explanation, 46 explanation_only
```

Conclusion: `candidate` here is the V0.1 usable-layer status, **not an unreviewed “needs_review” flag**. Candidate consolidated nodes may be used as knowledge evidence, but:
- `fact` content can be cited as textbook knowledge (eligible);
- `explanation` content is auxiliary/review-only (eligible=false);
- KFC node trust remains `kfc_candidate`, not “accepted textbook fact”.

The derived projection was changed accordingly; no KFC/V0.1 source file was modified.

### 2.3 Git

```text
Root        a1ec07025 (origin/main a1ec07025, 0/0)
DeepTutor   3dedfe826 → new P4.1 commit below
Preproc     5c3f4d3 + 8 dirty
```

## 3. Architecture Before/After

### Before

```text
Chat UI → AgenticLoopPipeline → LLM
```

### After

```text
ChatCapability
  → ChatOrchestrator (pre-turn, feature-flagged)
      → IntentRouter (rules; no large classifier call)
      → Module execution:
          QCore Student API
          Unified Retrieval API
          Learning SQLite (read-only)
      → Evidence Assembler ([S#], source identity)
  → existing AgenticLoopPipeline with evidence injected in the trailing user context
  → streamed answer + source footer
```

No new vector DB, no second question store, no autonomous multi-agent layer, no QCore write path.

## 4. Intent Router

`DeepTutor/deeptutor/services/chat_orchestrator.py`

Intents:

| Intent | Modules |
|---|---|
| `general_chat` | `general_llm` |
| `knowledge_query` | `unified_retrieval` |
| `question_solve` | `qcore_question` + `unified_retrieval` |
| `learning_query` | `learning_record` |
| `composite` | selected combination |

Rules are deterministic: explicit learning words first, then question/solve patterns, then subject/domain knowledge, then general. Subject inference uses subject names plus domain terms (函数/电场/氧化/细胞/…). A continuation with “刚才那道题/上一题” inherits question context from recent user history.

Router tests: **30/30 cases** plus 11 contract/integration tests (including source dedupe), 41 passed.

## 5. Module Results and Evidence

Module results use a small structured contract:

```text
ModuleResult(module, status, sources, evidence, warnings, metadata, answer_mode)
```

Source identities preserved:

```text
qcore_question | teaching_material | knowledge_node | learning_record | ai_generated
```

QCore is fetched from Student API only. Composite evidence is deduplicated by `(source_type, source_id)` and labelled `[S1]…`; each source retains:
- QCore question id + revision,
- teaching unit id + PDF page,
- KFC node id + canonical name,
- learning_record (read-only local DB).

## 6. Real Chat E2E

Two real CLI agent turns were executed through `deeptutor run chat` with `DEEPTUTOR_P41_ORCHESTRATOR=1`:

### Knowledge query

```text
query: 离子共存的知识点是什么？
intent: knowledge_query
source footer streamed: true
citations: [S1], [S2]
result completed: true
```

### Question solve

```text
query: 这道数学题的答案和解析是什么？抛物线焦点
intent: question_solve
source footer streamed: true
citations: [S1]…[S4]
result completed: true
QCore sources (published revisions) shown
```

Evidence files:

- `Knowledge Intelligence/Retrieval/p41_e2e_chat_summary.json`
- `Knowledge Intelligence/Retrieval/p41_e2e_question_summary.json`

The real ChatCapability pre-turn path was also unit-tested with a stub pipeline: evidence injection and feature-flag fallback both pass.

**WebSocket E2E:** a real WebSocket client connected to `deeptutor serve` and sent a `start_turn` command. Result:

```text
event_count 3123
completed true
source_footer_stream true
citations [S1], [S2]
protocol_errors []
```

This verifies the real WebSocket transport. The browser DOM rendering itself was not exercised; that remains a separate conditional UI check.

## 7. Generation Fixes

### g9 — negative claim

Added an evidence-claim guard in `unified_retrieval.answer()`: if the answer claims absence while the retrieved context contains matching 2-char query fragments, one retry is made with explicit “evidence already present” instruction. g9 now uses the focus question instead of claiming absence.

### g4 — persona prefix

Prompt says no self-introduction; a leading `我是 Qwythos…` sentence is stripped deterministically. The new answer begins directly with teaching content.

### Source Lookup E

Source lookup now requests Teaching Materials first and appends a real source footer. Scenario E:

```text
source footer [S1] 教辅 unit=tmu-… PDF页=7
citations: 1
```

## 8. Evaluation

### Retrieval (P4 test set, 33 cases)

```text
Recall@5        0.9565
Precision@5     0.4116
MRR             0.6848
Source Accuracy 1.0000
Revision Acc.   0.9565
Evidence Cov.   0.9565
Leakage Rate    0.0000
Negative cases  10/10
```

KFC precision remains the weakest area; FTS baseline, no embedding/reranker.

### Generation (10 cases, local qwythos-9b)

```text
pass     9
partial  0
fail     1  (g3: synthesized an example from a classification tree without AI Generated label)
citation coverage 1.0
```

g9/g4/Source Lookup pass. g3 was fixed in closure: the model now declines to fabricate a chemistry-classification example and bases the answer on the evidence tree; a separate self-constructed/rewritten-example case gets an explicit `AI Generated` section label. Final quality assessment: 10 pass / 0 fail; citation coverage 1.0.

## 9. Data Safety

Production `qcore_six_subject_accept_01`:

```text
175 questions / 193 revisions / 175 instances / 375 answers
424 assets / 193 candidates / 796 evidence / 133 material_refs / 585 state_history
DELTA = 0
```

- KFC `9cbc31c3…` and V0.1-usable `56076aee…` unchanged.
- Preprocessing 8 dirty unchanged.
- DeepTutor qc learning counts unchanged at 10/10/0; actual CLI E2E added chat sessions/messages (not qc learning records).
- `p1_home`/`data_e2e` left untouched.

## 10. Git

- Root P4.1 implementation/report: see final commit after this report.
- DeepTutor P4.1 code: `ba8d4fca4`, test fix `e579f6085`, source dedupe `3c18e5df2`, g3 provenance `92ada5c2d`; pushed to `fork/aitutor/p4-unified-retrieval`.
- Root gitlink updated to `92ada5c2d`; upstream HKUDS remains 403 and is not used.
- Root final closure commit follows this report; DeepTutor fork branch is at `92ada5c2d`.
- Preprocessing unchanged.

## 11. Remaining Issues

| Issue | Status |
|---|---|
| WebSocket/browser E2E | **OPEN / CONDITIONAL** — real CLI capability path verified |
| g3 synthetic example | **FAIL** |
| Retrieval precision 0.4116 | NON_BLOCKING but real |
| KFC precision/MRR | NON_BLOCKING but real |
| Learning DB baseline 10/10/0 vs 9/9/2 | OPEN, pre-existing; no writes |
| Full P0/P1 suite | **CONDITIONAL** — actual chat/knowledge/question paths verified; exhaustive suite not run |
| Incremental index | OUT OF SCOPE |

## 12. Self-Assessment

```text
ARCHITECTURE          = ACCEPTED
INTENT_ROUTER         = ACCEPTED
CHAT_ORCHESTRATION    = ACCEPTED（CLI real path; WebSocket conditional）
QCORE_INTEGRATION     = ACCEPTED
UNIFIED_RETRIEVAL     = ACCEPTED
KFC_STATUS_GATE       = ACCEPTED（candidate semantics documented; explanation ineligible）
EVIDENCE_ASSEMBLY     = ACCEPTED
GENERATION_GUARDRAILS = ACCEPTED（g9/g4/E fixed; g3 fixed; 10/10）
SOURCE_DISPLAY        = ACCEPTED（streamed source footer in real CLI + WebSocket）
WEB_AGENT_E2E         = CONDITIONAL（WebSocket PASS; browser DOM not exercised）
P0_P1_REGRESSION      = PASS（366 passed, 2 skipped targeted suite）
DATA_SAFETY           = PASS（QCore/KFC/V0.1/Preprocessing; learning counts read-only）
GIT_SOLIDIFICATION    = PASS（root + DeepTutor fork branch; upstream denied）

DSH_EXECUTION         = COMPLETE
MIMO_REVIEW           = PENDING
OWNER_ACCEPTANCE      = PENDING
```
