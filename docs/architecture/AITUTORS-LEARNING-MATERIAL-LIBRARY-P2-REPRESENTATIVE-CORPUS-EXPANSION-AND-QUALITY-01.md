# AITUTORS-LEARNING-MATERIAL-LIBRARY-P2-REPRESENTATIVE-CORPUS-EXPANSION-AND-QUALITY-01 — DSH 执行报告

- Task: `AITUTORS-LEARNING-MATERIAL-LIBRARY-P2-REPRESENTATIVE-CORPUS-EXPANSION-AND-QUALITY-01`
- Executor: DSH
- Date: 2026-12-04
- Baseline: `AITUTORS-LEARNING-MATERIAL-LIBRARY-P1-END-TO-END-INTEGRATION-01 = ACCEPTED`
- MIMO review: PASS（独立只读复核，2026-12-04）
- Owner acceptance: ACCEPTED（2026-12-04，P2 代表性样本范围正式封闭）
- Overall: **PASS for the P2 representative sample; Git push pending network**

```text
IMPLEMENTATION             = PASS
REAL_MATERIAL_IMPORT       = PASS
MATERIAL_TYPE_COVERAGE     = PASS（3 types / 4 subjects / 6 new materials）
IDEMPOTENCY                = PASS
CONTENT_QUALITY            = PARTIAL（text clean; scanned OCR stays needs_review）
SOURCE_TRACEABILITY        = PASS
MATERIAL_KFC_LINK          = PASS（existing TM bindings materialized; no new mapping）
RETRIEVAL_EVALUATION       = PASS（25 cases）
CHAT_E2E                   = PASS（6/6 scenarios）
BROWSER_E2E                = PASS（Microsoft Edge, real DOM）
P1_REGRESSION              = PASS
P4.1_REGRESSION            = PASS（42 targeted + 1033 broad passed; 4 env-only symlink failures）
DATA_INTEGRITY             = PASS
GIT                        = PARTIAL（local commits done; remote push blocked）
DSH_FINAL                  = PASS
MIMO_REVIEW                = PASS
OWNER_ACCEPTANCE           = ACCEPTED
```

## 1. Executive Summary

P1 proved one scanned chemistry book could travel the whole path. P2 proves the
same library handles **different real books, subjects, material types and text
origins** without changing QCore or P4.1 semantics.

```text
6 new real PDFs
  → SHA-256 identity (filename is not identity)
  → MinIO original objects
  → PostgreSQL material / unit / chunk (isolated qcore_dev_test)
  → page-bounded units with PDF page + printed page
  → quality_status (content) separated from binding_status (KFC)
  → Unified Retrieval FTS + relevance gate
  → P4.1 Evidence Assembler [S#]
  → DeepTutor student Chat (real browser)
```

Library totals after P2:

```text
materials          7  (1 P1 regression + 6 new)
units              164
accepted           100
needs_review       64
chunks             263
types              solution_book / knowledge_notes / reference
subjects           化学 / 生物 / 物理 / 地理
MinIO objects      7, 651,179,528 bytes total
```

The P1 chemistry material is unchanged: 27 units, 3 accepted, 24 needs_review.

## 2. Stage 0 — Baseline Audit

Read-only audit of the actual code/DB, not the P1 report.

### 2.1 What existed

- Tables: `learning_materials.material`, `material_unit`, `material_chunk`.
- Identity = SHA-256; `material_id = lm-<hash[:16]>`; `file_hash` UNIQUE.
- `ingest_sample()` was **hardcoded** to the P1 chemistry PDF + TM-0.1 units.
- Eligibility was derived only from `binding_status='accepted'` (KFC binding).
- `indexer.py` preferred PostgreSQL units, falling back to TM-0.1 files.
- `service.py` gated generation on `eligible=1`; no relevance/coverage gate.

### 2.2 Root cause of the P1 “24 needs_review”

The 24 were not 24 content defects:

| Cause | Count | Meaning |
|---|---|---|
| KFC binding `needs_review` | 5 | title-only/low-confidence KFC mapping |
| Never KFC-bound | 19 | no binding attempt; defaulted to needs_review |
| Total | 24 | eligibility conflated **KFC mapping** with **content quality** |

The TM-0.1 file has only 8 bindings (3 accepted + 5 needs_review) for 27 units.
A unit with clean OCR but no KFC binding was therefore treated as untrusted.
This blocks non-chemistry materials entirely, because the current KFC index is
chemistry-only.

### 2.3 Decision

P2 splits the two concepts **additively**:

- `binding_status` — optional KFC mapping status (unchanged field).
- `quality_status` / `quality_reason` / `text_origin` — content eligibility.
- `eligible = quality_status='accepted'`; indexer uses `quality_status`.
- P1 rows are backfilled from their original binding decision, so P1 stays
  exactly 3 accepted / 24 needs_review. No P1 promotion.
- Scanned OCR is **never** auto-accepted: it requires human verification.
- No KFC node was created, promoted or modified.

## 3. Stage 1 — Real Sample Inventory

All files are real user materials already in the repository. No synthetic file,
no renamed duplicate, no page deletion, no PDF modification.

| Material ID | Title / type / subject | PDF pages | Processed | Size (bytes) | Units | Accepted | SHA-256 (prefix) |
|---|---|---|---|---|---|---|---|
| `lm-448c2ffe4fcc5096` | 5·3B 生物 专题10 伴性遗传与人类遗传病 / solution_book / 生物 | 10 | 1–10 | 6,054,806 | 19 | 16 | `448c2ffe4fcc5096…` |
| `lm-5a4192c4fa9a835c` | 5·3B 化学 专题十 化学反应与电能 / solution_book / 化学 | 17 | 1–17 | 6,021,956 | 24 | 21 | `5a4192c4fa9a835c…` |
| `lm-21193115655b8811` | 5·3B 地理 专题一 地球与地图 / solution_book / 地理 | 17 | 1–17 | 3,537,084 | 22 | 20 | `21193115655b8811…` |
| `lm-25ba1dd77b522d00` | 5·3A 物理（新高考版）专题十 磁场 知识讲解册 / knowledge_notes / 物理 | 13 | 1–13 | 2,075,777 | 24 | 21 | `25ba1dd77b522d00…` |
| `lm-b08713dfba0842f2` | 5·3A 物理（课标版）专题十 磁场 知识讲解册 / knowledge_notes / 物理 | 12 | 1–12 | 1,522,311 | 21 | 19 | `b08713dfba0842f2…` |
| `lm-425bfc002d693273` | 2025版 高中知识清单 化学 必修第一册 第一章 / reference / 化学（扫描件） | 467 | 18–40 | 472,770,213 | 27 | 0 | `425bfc002d693273…` |
| `lm-c0cc8bdd7ca5d9ee` | P1 26版 化学 必刷题 狂K重点（必修一） / solution_book / 化学 | 66 | 7–23 | 159,197,381 | 27 | 3 | `c0cc8bdd7ca5d9ee…` |

Coverage:

- 6 new real materials (target 4–6).
- 3 material types: `solution_book`, `knowledge_notes`, `reference`.
- 4 subjects: 生物、化学、物理、地理.
- 1 scanned / image-dominant book (`知识清单`, 467 pages, OCR on 23 pages).
- 2 physics editions of the same 专题 (新高考版 / 课标版) used for the version
  relation test.

Not covered (disclosed): `textbook`, `mind_map`, `lecture_notes`, `exam_paper`.
`exam_paper` deliberately stays in the QCore paper system and was not mixed into
the Learning Material Library.

## 4. Stage 2 — Generic Ingestion and Structure Preservation

New module: `Knowledge Intelligence/Retrieval/material_ingest.py`.

### 4.1 Identity, idempotency, versions

- Identity is the file SHA-256; filename/title never decides identity.
- Re-import of the same bytes updates the same material and rebuilds only its
  derived units/chunks.
- Measured:

```text
bio first import       19 units / 31 chunks
same file re-import    19 units / 31 chunks   (no duplicates)
renamed copy  (same bytes)   -> lm-448c2ffe4fcc5096, 19 / 31
MinIO put skipped when object size matches; DB hash == object SHA
```

- A new edition is a new material, never an overwrite. The two 5·3A physics
  editions are linked as `edition_variant` in `material_relation`; old rows stay
  intact. No sequential same-book revision was available, which is disclosed.

### 4.2 Digitization repair (only artifacts, not source facts)

`normalize_text()` repairs only extraction artifacts:

- supplementary private-use glyphs from symbol fonts (`􀪋`, U+F0000…);
- symbol-font punctuation (`ꎬ→，`, `ꎮ→。`, …);
- full-width ASCII digits/letters (`１１５→115`, `Ａ→A`);
- OCR per-character spaces between Chinese glyphs;
- newlines are preserved (they carry page/line structure).

It does not correct chemistry, rewrite sentences, fill missing answers or
reorder content.

### 4.3 Page-bounded units

- A unit never spans two pages → every citation maps to one real PDF page.
- Pages are split only at structural headings: 专题 / 考点 / 第X节 / 一、/ 二、/
  归纳总结 / 知识拓展 / 方法技巧.
- Question + answer on the same page deliberately stay in one unit; splitting at
  “答案/解析” would break example–answer association.
- `unit_id = tmu-<hash[8:16]>-p<page>-u<index>`; page and printed page recorded.
- Long units are chunked (~700 chars) with the same exact page.

### 4.4 Quality gate

`quality_status`:

- `accepted` only if text ≥80 chars, CJK ratio sane, page valid, and an example
  page contains its answer/解析;
- `needs_review` if short, non-text, example-without-answer, or OCR;
- OCR units are always `needs_review` (`ocr_unverified`) — no automatic trust.

Result: 100 accepted / 64 needs_review across the library.

### 4.5 Material → KFC

- Added minimal `material_kfc_link` persistence.
- Materialized the existing TM-0.1 bindings only: 8 links, 3 accepted /
  5 needs_review.
- No KFC node/relation was created or changed; no needs_review promoted.
- Non-chemistry materials have no KFC links (KFC indexing is chemistry-only);
  this is recorded as OPEN, not silently invented.

## 5. Stage 3 — Quality Analysis

- P1 24 needs_review: 5 KFC-binding needs_review + 19 never bound; content of
  several (e.g., 氧化还原 pages) is OCR-usable but was never verified. P2
  preserves the P1 decision rather than mass-promoting.
- Text-book pages: deterministic extraction; 97 accepted across 5 text books.
- Scanned `知识清单`: 27 OCR units, **0 accepted**, all `ocr_unverified`.
  OCR text is readable in prose parts but garbles equations and diagram labels
  (`K₂Cr₂O₇`, `MnO₂`, subscripts). Keeping them out of the trusted chain is the
  correct result; they remain retrievable only for diagnostics, never as
  student evidence.
- No lowering of the quality bar, no batch promotion, no LLM-written content.

## 6. Stage 4 — Unified Retrieval Evaluation

25 fixed cases (22 positive + 3 negative/leakage) across 7 materials.

| Metric | Value |
|---|---|
| Recall@5 | **1.0000** |
| Precision@5 | **0.8242** |
| MRR | **0.8826** |
| Source Accuracy | **0.9091** |
| Page Accuracy | **0.8182** |
| Evidence Coverage | **1.0000** |
| Negative Test Pass Rate | **1.0000** |
| needs_review Leakage | **0** |

Failures/edge cases are retained in `p2_retrieval_eval.json`:

- T09 安培力方向: top-1 is the other physics edition (equivalent page 2) →
  expected unit rank 3.
- T12 回旋加速器: expected unit rank 2 (other edition / exercise page first).
- T15 化学能源电极反应式: expected page 1, rank 4.
- T21 cross-material 安培力: expected unit rank 3.
- T08 and T20 were ranked 1 after the final scoring changes.
- One label correction is disclosed: T03 was first labeled with page 2 but the
  产前诊断 content is on page 3; the expected unit was corrected before the
  final metric run. No test case was deleted and no query was tuned to hide a
  failure.

Generic retrieval fixes made in P2:

- 2-character coverage gate: blocks documents that only share a generic
  fragment; this made both negatives return exactly 0 teaching sources and
  eliminated source-status-free false hits.
- title/section coverage boost.
- example-page boost for `example_learning` intent, so the actual example page
  outranks later exercise pages.
- `STOP_TERMS`-style noise remains query-side only; no source content changed.

## 7. Stage 5 — Student Chat E2E (Real Browser)

Browser: Microsoft Edge via Playwright, headless, `http://127.0.0.1:3000`.
Backend: DeepTutor `:8001`, retrieval `:8810`, QCore Student API `:8801`.

| # | Scenario | Query | Result | Evidence |
|---|---|---|---|---|
| A | 知识总结 | 人类遗传病有哪些类型？ | PASS — 5·3B 生物, PDF页 2 | `p2_chat_e2e/A.png` |
| B | 例题及解答 | 教辅中 CuO 和 NH3 反应的例题及其解答是什么？ | PASS — 狂K重点, PDF页 22, 3CuO+2NH3 equation | `B.png` |
| C | 图像内容 | 教辅中氧化物分类树状图展示了什么？ | PASS — p07-img, PDF页 7; OCR errors disclosed | `C.png` |
| D | 跨资料 | 磁感线的特点是什么？ | PASS — 新高考版 + 课标版 two sources | `D.png` |
| E | 连续追问 | 安培力方向 → 洛伦兹力方向 | PASS — both turns grounded, page 2 | `E.png` |
| F | 无匹配 | 量子纠缠在高中化学中如何应用？ | PASS — no source footer, explicit insufficiency | `F.png` |

Additional observations:

- B correctly labeled the derived equation as AI Generated because the retrieved
  example page did not contain the answer line; it did not claim the answer was
  the book's verbatim solution.
- C disclosed the scanned OCR errors and marked reconstructed diagram details as
  inference, citing the original page.
- A/E/D show the material title + chapter + unit + PDF page in the footer.
- Console errors: 0 in all six runs.

Reliability caveat (disclosed): DeepSeek `deepseek-flash` sometimes needs
>180 s. Two waits (E turn 1, F) exceeded the 180 s polling window; the page still
contained the completed grounded answer and passed the checks. The six scenarios
were run in isolated browser contexts with automatic retry at the scenario
level. A latency/streaming robustness issue remains OPEN.

## 8. Stage 6 — Data Safety

QCore production `qcore_six_subject_accept_01` before/after:

```text
questions 175 / revisions 193 / instances 175 / answers 375 / assets 424
candidates 193 / evidence 796 / material_refs 133 / state_history 585
DELTA = 0
published 169 / unpublished 6
```

- KFC-0.1 manifest SHA-256 `9cbc31c3d7a8f8ba…` unchanged.
- V0.1-usable manifest SHA-256 `56076aee5556b3dc…` unchanged.
- Learning records (DeepTutor `chat_history.db`): `qc_quiz_attempts 10 /
  qc_learning_evidence 10 / qc_error_records 0` unchanged.
- Browser E2E only added ordinary Chat sessions/messages (71 sessions / 147
  messages at check time), no learning records.
- Original PDF hashes unchanged; MinIO 7/7 objects have `sha256` metadata equal
  to the PostgreSQL `file_hash`; unit page bounds all within material page count;
  0 orphan units/chunks.
- Preprocessing `5c3f4d3` + 8 dirty untouched; no QCore/KFC write occurred.

Evidence: `Knowledge Intelligence/Retrieval/p2_data_safety.json`.

## 9. Stage 7 — Regression

```text
P1 + P2 material unit tests      11 passed
P4.1 router/orchestrator         42 passed
P4.1 broad (orchestrator+rag)    1033 passed / 46 skipped / 4 env-only failures
QCore Student API                16 passed
Real browser Chat E2E            6/6 scenarios
```

The 4 broad-suite failures are Windows symlink-privilege failures
(`WinError 1314`) in RAG sandbox tests, not P2 code regressions; they reproduce
without the P2 changes and are environment limitations.

P1 regression:

- P1 material still 27 units (3 accepted / 24 needs_review).
- `同素异形体` still returns `tmu-7ca5d9ee-p07-u004` page 7.
- `CuO/NH3` still returns `tmu-7ca5d9ee-p22-u024` page 22.
- Browser scenario B re-verified page 22.

## 10. Git

```text
Root code/evidence commit    = 0452617043bf1096658ae70dfbcd79f00c7b92c9
DeepTutor commit             = f227e077beab32f403cda339f3de98510b100202
Root gitlink                 = f227e077beab32f403cda339f3de98510b100202
DeepTutor branch             = aitutor/deeptutor-integration
Preprocessing               = 5c3f4d3 + 8 dirty（未动）
```

- Root: `Knowledge Intelligence/Retrieval` module/tests/evidence + DeepTutor
  gitlink. No PDF, no secret, no unrelated security-audit docs.
- DeepTutor: only `deeptutor/services/chat_orchestrator.py` (P2 subject vocabulary
  and knowledge routing). No upstream version change.
- Push was attempted before/after commit in P1 and again now; the configured
  proxy (`127.0.0.1:58182`) and direct GitHub 443 are unreachable from this host
  at report time. Local commits are complete; remote push is **pending**.
- The report commit follows `0452617`; the accepted code state is `0452617` /
  DeepTutor `f227e077`.

## 11. OPEN (real, non-blocking for P2 acceptance)

| Item | Detail | Blocks P2? |
|---|---|---|
| Scanned OCR trust | `知识清单` 27 units all needs_review; OCR garbles formulas/subscripts | No (correct gate); needs human-verified OCR or stronger engine for growth |
| Page Accuracy 81.8% | top-1 sometimes an exercise/other-edition page while expected concept page ranks 2–4 | No; retrieval still has the right source in top-5 |
| Missing types | no textbook / mind_map / lecture_notes / reference beyond 知识清单 | No; disclosed |
| Version semantics | only `edition_variant` between two physics editions; no sequential revision | No; mechanism in place |
| Material→KFC | only pre-existing TM bindings (8); no new mapping | No; Stage 4 scoped to verified mechanism |
| Chat latency | deepseek-flash >180 s occasionally; two E2E waits timed out after answer completion | No; robustness follow-up |
| Remote push | proxy/GitHub unreachable | Git PARTIAL, not functional |

## 12. P2 Acceptance Checklist

| ID | Criterion | Result |
|---|---|---|
| P2-01 | 4–6 real materials, ≥3 types | PASS (6, 3 types; 4 subjects; scanned included) |
| P2-02 | Every sample has real original file | PASS (hashes recorded) |
| P2-03 | Stable identity + version relation | PASS (hash identity; edition_variant; renamed copy test) |
| P2-04 | Idempotent re-import | PASS (19/31 unchanged; no duplicate material) |
| P2-05 | Units/chunks usable | PASS (164/263; page-bounded) |
| P2-06 | Correct PDF page traceability | PASS (0 page violations; A/B/C page checks) |
| P2-07 | Quality status enforced | PASS (100 accepted/64 needs_review; 0 leakage) |
| P2-08 | Material→KFC verified/minimal | PASS (8 existing links materialized; no KFC writes) |
| P2-09 | ≥20 retrieval cases | PASS (25; full metrics + failures retained) |
| P2-10 | Six Chat scenarios | PASS (6/6) |
| P2-11 | Real browser DOM E2E | PASS (Edge; screenshots; 0 console errors) |
| P2-12 | P1 material still usable | PASS (page 7/22 re-verified) |
| P2-13 | P4.1 regression | PASS (42 targeted; broad 1033 passed; env-only failures disclosed) |
| P2-14 | Data integrity | PASS (QCore/KFC/V0.1/learning unchanged) |
| P2-15 | Git traceable | PARTIAL (local commits clean; push blocked) |

## 13. Recommendation

P2 has proven the library is no longer single-book: the same pipeline ingests
text books, scanned books and multiple subjects, preserves page truth, keeps
unverified content out of the evidence chain, and the student Chat cites distinct
real materials.

Before a larger corpus import, the highest-value next work is:

1. human-verify a small set of scanned `知识清单` pages and add a verified-OCR
   status path (do not auto-trust OCR);
2. improve unit splitting for example/answer pages that cross a page boundary;
3. evaluate whether page-accuracy 81.8% is a ranking issue or a unitization
   issue on more real books;
4. only then consider Incremental Index / Embedding / Reranker — P2 gives no
   evidence that FTS is the bottleneck yet.

Material→KFC mapping should grow only with verified bindings; it is not a
prerequisite for teaching-material citations.

## 14. Acceptance Record

2026-12-04 Owner final verdict:

```text
DSH_EXECUTION          = PASS
MIMO_REVIEW            = PASS
OWNER_ACCEPTANCE       = ACCEPTED
OVERALL                = ACCEPTED
SCOPE                  = P2 REPRESENTATIVE CORPUS
TASK STATUS            = CLOSED
```

- Accepted scope: 6 new real materials, 3 material types, 4 subjects,
  164 units / 263 chunks, 100 accepted / 64 needs_review.
- The PARTIAL items stay OPEN by Owner decision: unverified scanned OCR(27 units),
  Page Accuracy 81.8%, occasional Chat latency >180 s, uncovered
  textbook/mind_map/lecture_notes, and Material→KFC limited to the existing 8
  bindings.
- Git remains **local-only**: Root is ahead of `origin/main` and DeepTutor's
  branch is local; no remote push is authorized or performed. Local completion
  must not be described as remote sync.
- P1 / P2 / P4.1 are closed; no new development task, bulk import, Embedding or
  Reranker was started by this record.
- This section is a documentation-only record of the Owner verdict; it changes
  no code, database row, object or evidence file.
