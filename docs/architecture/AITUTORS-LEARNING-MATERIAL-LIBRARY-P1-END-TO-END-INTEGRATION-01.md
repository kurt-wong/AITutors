# AITUTORS-LEARNING-MATERIAL-LIBRARY-P1-END-TO-END-INTEGRATION-01 — DSH 执行报告

- Task: `AITUTORS-LEARNING-MATERIAL-LIBRARY-P1-END-TO-END-INTEGRATION-01`
- Executor: DSH
- Date: 2026-12-04
- MIMO review: PASS（独立只读复核，2026-12-04）
- Owner acceptance: ACCEPTED（2026-12-04，P1 样本范围正式封闭）
- Overall: **PASS / COMPLETE for the P1 sample**

```text
IMPLEMENTATION        = PASS
FUNCTIONAL_ACCEPTANCE = PASS
SOURCE_TRACEABILITY   = PASS（page 7 / page 22 verified）
BROWSER_E2E           = PASS
P4.1_REGRESSION       = PASS（367 passed / 2 skipped targeted suite）
DATA_INTEGRITY        = PASS
DSH_FINAL             = PASS
```

## 1. Executive Summary

A real teaching PDF now travels the complete P1 path:

```text
Original PDF
  → MinIO original object
  → PostgreSQL material/unit/chunk metadata
  → TM-0.1 real units
  → Unified Retrieval (FTS + page/chapter/source metadata)
  → P4.1 Evidence Assembler + [S#]
  → DeepTutor browser Chat
  → student-visible material title / chapter / PDF page / unit
```

Real sample:

```text
26版 化学 必刷题 狂K重点（必修一）(1).pdf
PDF SHA-256 c0cc8bdd7ca5d9ee90fafe76d0ee784cedb7d6809f88599f26c9282113b733da
159,197,381 bytes; 66 pages; selected PDF pages 7–23
27 TM-0.1 units; 3 accepted; 24 needs_review
```

The PDF is in MinIO and PostgreSQL metadata is consistent with it. The browser
shows the real book title, chapter, unit and PDF page.

## 2. Baseline Audit

### Found

- No prior MinIO+PostgreSQL **Learning Material Library** for teaching-material
  units/chunks existed.
- Existing teaching materials were file-based TM-0.1 (27 units, 27 line-ref
  records).
- Existing `aitutors_library.paper` is an **exam-paper** library (paper PDFs),
  not teaching-material units; its schema has only `paper` and
  `paper_question_link`.
- P4.1 Unified Retrieval and Chat evidence integration were already available.
- MinIO/PostgreSQL/Redis containers were running and healthy.
- P4.1 evidence assembler already supported `[S#]`, but teaching source labels
  did not yet include material title/chapter.

### Implemented in P1

- `Knowledge Intelligence/Retrieval/material_library.py`
  - original PDF → MinIO bucket `aitutors-learning-materials`;
  - material/unit/chunk schema in **isolated** `qcore_dev_test` database,
    schema `learning_materials`;
  - source hash, page ranges, unit IDs, line refs, binding status.
- `indexer.py`
  - prefers PG library units when configured;
  - falls back to file TM-0.1 if the library is absent;
  - index keeps material title, chapter, page, source hash.
- DeepTutor `unified_retrieval.py` / `chat_orchestrator.py`
  - material source labels include book title, chapter, unit and PDF page;
  - example-learning source routing prefers Teaching Materials;
  - source footer carries the same identity.
- P1 tests and evidence JSON.

### Not done (non-blocking P1)

- No bulk teaching-book import.
- No explicit material→KFC node link table added; existing TM binding statuses
  are preserved, but new KFC link materialization is OPEN.
- No Embedding/Reranker.

## 3. Data Chain

### Material row

```text
material_id   lm-c0cc8bdd7ca5d9ee
title         26版 化学 必刷题 狂K重点（必修一）
subject       化学
material_type solution_book
grade         高一
edition       26版
file_hash     c0cc8bdd7ca5d9ee90fafe76d0ee784cedb7d6809f88599f26c9282113b733da
visibility    private
status        processed
bucket        aitutors-learning-materials
object_key    materials/lm-c0cc8bdd7ca5d9ee/original.pdf
page_count    66
pdf pages     7–23
printed pages 1–17
chapter       第一章 物质及其变化
```

### PostgreSQL / MinIO consistency

```text
material rows      1
material_unit rows 27
material_chunk rows 27
accepted units     3
needs_review units 24
minio bytes        159,197,381
minio sha256       c0cc8bdd7ca5d9ee90fafe76d0ee784cedb7d6809f88599f26c9282113b733da
consistent         true
```

Evidence:
`Knowledge Intelligence/Retrieval/learning_material_storage_checks.json`

### Page evidence

The PDF is scanned image-only; its embedded text layer is empty. Page identity
was verified by TM-0.1 OCR/line_refs and by rendering the original PDF pages:

- page 7: `DeepTutor/runs/learning_material_pdf_page_7.png` — 同素异形体 tree/text
- page 22: `DeepTutor/runs/learning_material_pdf_page_22.png` — CuO/NH3 example + solution

Evidence:
`Knowledge Intelligence/Retrieval/learning_material_page_checks.json`

## 4. Functional Results F1–F12

| ID | Result | Evidence |
|---|---|---|
| F1 original storage | PASS | MinIO 159,197,381 B, SHA matches PDF |
| F2 metadata | PASS | PG material row with title/type/subject/edition/hash |
| F3 content structure | PASS | 27 units, 27 chunks, page/line refs |
| F4 source trace | PASS | page 7/22 rendered; unit/page/chapter preserved |
| F5 retrieval | PASS | query returns unit `tmu-7ca5d9ee-p07-u004` page 7 |
| F6 evidence | PASS | `[S1]` with material title/chapter/page |
| F7 Chat | PASS | browser Chat uses material definition |
| F8 citation display | PASS | browser shows book title, chapter, PDF page |
| F9 follow-up | PASS | browser follow-up retains material context and source |
| F10 no-match | PASS | “量子纠缠…” with Teaching-only source: 0 sources, no footer, explicit insufficient evidence |
| F11 old features | PASS | 367 passed / 2 skipped targeted P4.1 suite |
| F12 data safety | PASS | QCore production delta 0; KFC/V0.1 hashes unchanged |

### Four teaching query classes

**A. Knowledge summary / knowledge explanation**

Browser query:

```text
同素异形体是什么？
```

Result:

```text
source_id: tmu-7ca5d9ee-p07-u004
title: 26版 化学 必刷题 狂K重点（必修一）
chapter: 第一章 物质及其变化
PDF page: 7
footer rendered: true
```

Screenshot: `DeepTutor/runs/p41_learning_material_browser3.png`

**B. Example and solution**

```text
教辅中 CuO 和 NH3 反应的例题及其解答
```

Result:

```text
sources: tmu-7ca5d9ee-p07-img (page 7), tmu-7ca5d9ee-p22-u024 (page 22)
equation: 3CuO + 2NH3 → 3Cu + N2 + 3H2O
citation: [S2]
```

The page 22 source render visibly contains the CuO/NH3 example and solution.

**C. Teaching explanation**

```text
为什么同素异形体的性质差异很大？
```

Result includes teaching unit `tmu-7ca5d9ee-p07-u004` page 7 plus KFC
knowledge nodes; teaching source is identified separately from KFC nodes.

**D. No matching material**

```text
量子纠缠在高中化学中如何应用？
```

Teaching-only retrieval returns 0 sources; answer explicitly says evidence is
insufficient, with no material footer. No fake teaching citation was produced.

## 5. Browser E2E

Frontend: `http://127.0.0.1:3000` (Next.js)
Backend: `http://127.0.0.1:8001`
Browser: Microsoft Edge via Playwright headless

- Knowledge material query PASS; source footer with title/chapter/page.
- Follow-up `同素异形体和同位素怎么区分？` PASS; material context retained.
- Console errors: 0.
- No WebSocket protocol errors observed.

Screenshots:

- `DeepTutor/runs/p41_learning_material_browser3.png`
- `DeepTutor/runs/p41_learning_material_followup_browser.png`

## 6. Regression

```text
P4.1 targeted suite:
367 passed, 2 skipped

P4.1 Router/Orchestrator:
42 passed

P1 material/retrieval:
12 passed（5 material + 7 P4 retrieval）

Question Core Student API:
16 passed
```

No P4.1 accepted module was redesigned. No QCore question/answer/revision was
modified.

## 7. Data Safety

Production QCore `qcore_six_subject_accept_01`:

```text
175 questions / 193 revisions / 175 instances / 375 answers
424 assets / 193 candidates / 796 evidence / 133 material_refs / 585 state_history
DELTA = 0
published 169 / unpublished 6
```

- Learning Material Library records were created only in isolated
  `qcore_dev_test.learning_materials`; no production QCore table was written.
- Original PDF hash unchanged.
- MinIO new object hash matches original PDF.
- KFC-0.1 `9cbc31c3…` unchanged.
- V0.1-usable `56076aee…` unchanged.
- DeepTutor qc learning records: `10 / 10 / 0` unchanged.
- Preprocessing: `5c3f4d3` + 8 dirty unchanged.
- Browser E2E added ordinary Chat sessions/messages only.

## 8. Git

```text
Root HEAD at acceptance   = fbf18c86e
P1 commits                = 9ff57a0d9  material library (MinIO/PG/indexer/tests/evidence)
                            8c6d79545  P1 report
                            fbf18c86e  negative-query stop-term fix
DeepTutor commit          = 68d9c5e74
Root gitlink              = 68d9c5e74
DeepTutor fork branch     = fork/aitutor/p4-unified-retrieval
Preprocessing             = 5c3f4d3 + 8 dirty
Root local vs origin      = 0/0 at acceptance
```

Root/DeepTutor pushes completed during this task. Upstream HKUDS remains
untouched (403 expected).

## 9. OPEN / Non-blocking

| Item | Status |
|---|---|
| Material→KFC link table | OPEN, non-blocking P1 |
| 24 needs_review units | preserved; not promoted |
| Scanned PDF text layer | absent; page identity by OCR/line_refs + render |
| Bulk teaching-book import | NOT STARTED |
| Embedding/Reranker | NOT STARTED |
| Incremental index | NOT STARTED |
| Full P2 corpus | NOT STARTED |

## 10. Final Assessment

```text
IMPLEMENTATION        = PASS
FUNCTIONAL_ACCEPTANCE = PASS
SOURCE_TRACEABILITY   = PASS
BROWSER_E2E           = PASS
P4.1_REGRESSION       = PASS
DATA_INTEGRITY        = PASS
DSH_FINAL             = PASS

MIMO_REVIEW           = PASS
OWNER_ACCEPTANCE      = ACCEPTED
```

P1's core claim is met: a real teaching PDF is stored in MinIO, structured into
PostgreSQL units/chunks with page traceability, retrievable through the existing
Unified Retrieval, and visible with real source identity in the student browser
Chat. No P2 bulk import or P4.2 retrieval upgrade was started.

## 11. Acceptance Record

2026-12-04 Owner final verdict:

```text
DSH_EXECUTION         = PASS
MIMO_REVIEW           = PASS
OWNER_ACCEPTANCE      = ACCEPTED
OVERALL               = ACCEPTED
SCOPE                 = P1 REAL SAMPLE
```

- The task is formally closed; no P1 wrap-up work remains and no already-passed
  page, browser or data-safety verification is to be repeated.
- The 24 `needs_review` units keep their original state; they are not promoted.
- Material→KFC link table remains OPEN and non-blocking.
- P2 bulk import, P4.2 Embedding/Reranker and Incremental Index were not started.
- This section is a documentation-only record of the Owner verdict; it changes
  no code, database row, object or evidence file.
- The record was committed after acceptance. Its push was attempted on
  2026-12-04 but the configured proxy was unreachable; `fbf18c86e` remains the
  last pushed Root commit until the network returns.
