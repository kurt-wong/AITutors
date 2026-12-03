# AITUTORS-P4-UNIFIED-RAG-RETRIEVAL-AND-TEACHING-INTEGRATION-01 — DSH 执行报告

- Task: `AITUTORS-P4-UNIFIED-RAG-RETRIEVAL-AND-TEACHING-INTEGRATION-01`
- Executor: DSH
- Date: 2026-12-03
- MIMO review: PENDING
- Owner acceptance: PENDING
- Overall status: **CONDITIONAL ACCEPT / PARTIAL** (implementation runs; DeepTutor is CLI bridge, not UI/agent wiring; generation quality has 1 fail)

## 1. Executive Summary

A real, read-only unified retrieval chain is implemented under
`Knowledge Intelligence/Retrieval` and a DeepTutor bridge under
`deeptutor/services/unified_retrieval.py`.

```text
QCore Student API (169 published) ─┐
Teaching Materials TM-0.1 (27)    ├─→ SQLite FTS5 derived index (314 docs)
KFC/V0.1 chemistry (118)          ┘
        ↓
Unified Retrieval API :8810 (intent, status gate, source identity, evidence)
        ↓
DeepTutor bridge + local Ollama qwythos-9b
        ↓
10 real teaching answers with source labels
```

Measured:

```text
Retrieval: 33 cases (23 positive, 10 negative)
Recall@5        0.9565
Precision@5     0.4043
MRR             0.6558
Source Accuracy 1.0000
Revision Acc.   0.9565
Evidence Cov.   0.9565
Leakage Rate    0.0000
Negative cases  10/10
Generation: 10 cases: 8 pass, 1 partial, 1 fail
```

The result is usable as an **evidence-grounded retrieval foundation**. It is
not yet a complete DeepTutor UI integration, and its retrieval precision and
one generation case are not at a final-production level. The task is therefore
not reported as a clean `ACCEPTED`.

## 2. Architecture Audit

### Existing capabilities found

- QCore has an official Student API (`/student/questions`,
  `/student/questions/{id}`); the detail channel supports
  `X-QCore-Teaching-Content: true` for server-side teaching content.
- Teaching Materials TM-0.1 is file-based: `units.jsonl`, `bindings.jsonl`,
  `pages.jsonl`, source PDF hash; 27 units.
- KFC/V0.1-usable has canonical nodes/contents; read-only, 7230 nodes and
  12744 contents overall; the P4 sample uses the 118 chemistry
  `第一章 物质及其变化` records referenced by the teaching sample.
- DeepTutor already has generic RAG/KB infrastructure and local Ollama models
  (`qwythos-9b`, `qwen3.5:0.8b`), but no QCore/Teaching/KFC unified source
  contract.
- No existing pgvector index for these three sources was reused. This is a
  deliberate measured baseline: FTS5 trigram + metadata, no embedding.

### Deployment location

- Derived index/API: `Knowledge Intelligence/Retrieval/` (not inside QCore).
- DeepTutor bridge: `DeepTutor/deeptutor/services/unified_retrieval.py`.
- QCore change: additive `subject`/`source_document_id` fields in Student API
  responses, needed for subject routing; no schema/storage change.

### Boundaries

- QCore: read only through Student API; no direct QCore SQL from the retrieval
  service or DeepTutor bridge.
- Teaching Materials and KFC: read-only files; no writes.
- DeepTutor: bridge calls retrieval API; no QCore facts copied into DeepTutor
  SQLite; no learning data used as retrieval corpus.
- `not_ready`/unpublished/needs_review is excluded from formal generation
  unless explicitly requested as auxiliary; auxiliary remains ineligible.

## 3. Retrieval Contract

`contracts.py`:

```text
RetrievalRequest(query, subject, intent, source_types, top_k, allow_auxiliary)
RetrievalHit(
  content, source_type, source_id, source_revision, content_type, subject,
  chapter, evidence_refs, relevance_score, trust_level,
  eligible_for_generation, exclusion_reason, metadata
)
RetrievalResponse(query, intent, hits, diagnostics)
```

Source types are distinct: `qcore_question`, `teaching_material`,
`knowledge_node`. API errors are explicit (empty query / index missing);
the service never silently falls back to another source when a source fails.

Status gate:

| Source | Indexed | Eligible |
|---|---|---|
| QCore published | yes | yes |
| QCore unpublished | no | no |
| Teaching accepted | yes | yes |
| Teaching needs_review | yes, auxiliary only | **no** |
| KFC candidate | yes | yes |
| KFC uncertain/unresolved | no | no |

## 4. Retrieval Implementation

- Index: SQLite FTS5 `trigram`, 5.28 MB, 314 documents:
  `qcore_question=169`, `teaching_material=27`, `knowledge_node=118`.
- Query normalization: Chinese 2-char fallback plus trigram FTS, then LIKE
  fallback only when FTS returns no rows.
- Ranking: BM25 + exact title/name boost; route preference is only a small
  boost and never bypasses status filters.
- Index lifecycle: `build_index(force=True)` full rebuild, `verify_index()`
  status check, `invalidate_index()`; full rebuild was used for this limited
  corpus. Incremental update is not claimed as implemented.
- No embedding/pgvector/reranker in this baseline; that is an explicit
  measured choice, not a claim that vectors are unnecessary.

## 5. Real Corpus

| Source | Count | Statuses |
|---|---:|---|
| QCore | 169 published | production read-only |
| Teaching Materials | 27 units | 3 accepted, 7 needs_review, 17 unbound/missing binding |
| KFC/V0.1 chemistry chapter | 118 docs | candidate |
| **Total indexed documents** | **314** | |

QCore index includes full question content, answers, explanations and
parent/child body metadata; composite parent/child structure is preserved in
the document metadata rather than flattened. Teaching documents keep unit ID,
PDF pages, printed pages, line refs and source document. KFC documents keep
node/content IDs, chapter and evidence refs.

## 6. Retrieval Evaluation

File: `Knowledge Intelligence/Retrieval/eval_report.json`

33 real cases: 23 positive and 10 negative; all cases use real sources.

| Metric | Overall | QCore | Teaching | KFC |
|---|---:|---:|---:|---:|
| Recall@5 | 0.9565 | 1.0000 | 1.0000 | 0.9000 |
| Precision@5 | 0.4043 | 0.4817 | 0.8333 | 0.1983 |
| MRR | 0.6558 | 0.7583 | 0.8333 | 0.5000 |
| Source Accuracy | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| Revision Accuracy | 0.9565 | 1.0000 | 1.0000 | 0.9000 |
| Evidence Coverage | 0.9565 | 1.0000 | 1.0000 | 0.9000 |
| Leakage Rate | **0.0000** | 0 | 0 | 0 |
| Negative cases | 10/10 | 2/2 | 7/7 | 1/1 |

The low precision is a real limitation: the top-5 often contains the target
plus 3–4 broader, still in-source documents. This is not hidden by changing
the test set. KFC precision/MRR is the weakest area because many concept nodes
share generic Chinese vocabulary.

## 7. DeepTutor Integration

Module: `DeepTutor/deeptutor/services/unified_retrieval.py`

Actual path:

```text
DeepTutor bridge
  → POST http://127.0.0.1:8810/retrieve
  → QCore Student API (internal source)
  → Teaching Materials / KFC read-only
  → evidence context with [S#]
  → Ollama qwythos-9b:latest
  → answer + source labels
```

Five real scenarios are recorded in
`Knowledge Intelligence/Retrieval/integration_scenarios.json`:

| Scenario | Query | Intent | Sources | Citations |
|---|---|---|---:|---:|
| A knowledge | 什么是氧化还原反应 | knowledge_explanation | 6 | 5 |
| B example | 同素异形体的教辅内容 | example_learning | 1 | 1 |
| C question | 抛物线焦点数学题 | question_search | 3 | 3 |
| D comprehensive | 氧化还原在高考题中的应用 | comprehensive | 6 | 4 |
| E source lookup | 氧化物树状图出自哪一页 | source_lookup | 6 | 0 |

Status: **CONDITIONAL** — the CLI/module path is real and runs end to end, but
it is not mounted into the DeepTutor Web/Agent turn pipeline. Existing
DeepTutor UI/agent behavior is untouched; no second question store was made.

## 8. RAG Generation Quality

File: `Knowledge Intelligence/Retrieval/generation_report.json`

10 real questions, local `qwythos-9b:latest`; citation-label accuracy 1.0
(all emitted labels map to a returned source), citation coverage 1.0.

Manual assessment:

```text
pass    8
partial 1  (g4: correct question, but starts with an assistant persona)
fail    1  (g9: claims no focus definition although recalled question has it)
```

Examples:

- g1 oxidation-reduction: correct definition, citations S2/S3/S4.
- g2 colloid coagulation: fixed direction, cites the stability/coagulation
  evidence.
- g3 example request: explicitly states no chemistry-classification example
  is present; no fabrication.
- g5/circuit: refuses “find several” when only one is present.
- g8 allotrope: gives definition and PDF page/unit source.
- g10 nonexistent topic: refuses, no fabricated answer.

The generation layer is therefore **PARTIAL**, not “RAG solved”: g9 is a real
failure and g4 needs prompt cleanup. No answer was written back to QCore.

## 9. Performance

| Metric | Measured |
|---|---:|
| Retrieval p50 | 1.05 ms |
| Retrieval p95 | 9.00 ms |
| Retrieval max | 11.17 ms |
| Index size | 5,275,648 bytes |
| Generation p50 (local Ollama) | 8.16 s |
| Generation max | 43.80 s |

No GPU memory measurement was captured; no embedding/reranker cost exists in
this baseline. The retrieval API has no QCore write path.

## 10. Regression and Data Safety

### Production QCore `qcore_six_subject_accept_01`

```text
questions 175 / revisions 193 / instances 175 / answers 375
assets 424 / candidates 193 / evidence 796 / material_refs 133
state_history 585 / published 169 / unpublished 6
```

Delta = **0**; only SELECT/HTTP reads were used.

### Baselines

- KFC `9cbc31c3…` unchanged.
- V0.1-usable `56076aee…` unchanged.
- Preprocessing `5c3f4d3` + 8 dirty unchanged.
- DeepTutor observed `qc_quiz_attempts=10`, `qc_learning_evidence=10`,
  `qc_error_records=0`; task baseline said 9/9/2. The latest rows are dated
  2026-11-18, before P4; the bridge does not touch this DB. This is a
  pre-existing baseline mismatch, not a P4 write, and must be resolved by
  Owner/MIMO rather than silently normalized.

### Tests

```text
Knowledge Intelligence P4 retrieval tests       6 passed
Question Core Student API tests                16 passed
RAG retrieval evaluation                        33 cases
Generation evaluation                           10 cases
```

No production write, no KFC/V0.1 write, no DeepTutor learning-data write by
P4 code.

## 11. Git

- Root: `696687917` (`feat(p4): add unified retrieval...`) pushed to
  `origin/main`; 0/0 at the time of commit.
- DeepTutor: `3dedfe826` (`feat(retrieval): add DeepTutor unified retrieval
  teaching bridge`); pushed to `fork` branch
  `aitutor/p4-unified-retrieval`; `origin` is upstream HKUDS and denied push
  (403, expected). Root `.gitmodules` points to the fork URL.
- Preprocessing: not modified; 8 dirty untouched.
- Derived `.index/` and `eval_run.log` are gitignored; evaluation JSON evidence
  is committed.

## 12. Remaining Issues

| Issue | Status | Detail |
|---|---|---|
| DeepTutor UI/Agent wiring | **OPEN / CONDITIONAL** | CLI bridge only; not mounted in Web/Agent turn pipeline |
| Retrieval precision | **NON_BLOCKING but real** | 0.4043 top-5 precision; broad sibling matches |
| KFC precision/MRR | **NON_BLOCKING but real** | generic vocabulary collisions |
| g9 generation | **FAIL** | claims no focus definition despite recalled question |
| g4 generation style | **PARTIAL** | assistant persona prefix |
| Teaching OCR quality | **KNOWN LIMITATION** | needs_review units contain OCR noise; not corrected |
| Incremental index | **DEFERRED** | full rebuild/verify/invalidate only |
| DeepTutor data baseline | **OPEN** | observed 10/10/0 vs task 9/9/2; predates P4 |
| RAG all corpus | **OUT OF SCOPE** | no 70k bulk indexing; limited real sample |

## 13. Final Self-Assessment

```text
P4 ARCHITECTURE       = ACCEPTED（分层/边界成立）
RETRIEVAL CONTRACT    = ACCEPTED
RETRIEVAL ENGINE      = ACCEPTED（FTS baseline; precision noted）
REAL CORPUS           = ACCEPTED（169/27/118）
DEEPTUTOR INTEGRATION = CONDITIONAL（CLI chain real; no UI/agent mount）
RAG QUALITY           = PARTIAL（8 pass / 1 partial / 1 fail）
DATA SAFETY           = PASS for production/QCore; DeepTutor baseline mismatch OPEN
GIT SOLIDIFICATION    = PARTIAL（root pushed; DeepTutor fork branch pushed, upstream denied）

DSH_EXECUTION         = COMPLETE
MIMO REVIEW           = PENDING
OWNER ACCEPTANCE      = PENDING
```

P4 is a real, measurable retrieval foundation with **Leakage Rate 0** and
traceable source identities, but it is not yet a full DeepTutor product
integration and not a quality-complete RAG. No RAG was started before this
task; no bulk corpus work was performed.
