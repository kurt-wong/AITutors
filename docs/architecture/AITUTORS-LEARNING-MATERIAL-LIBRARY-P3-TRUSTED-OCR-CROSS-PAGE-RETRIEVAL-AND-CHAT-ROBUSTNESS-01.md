# AITUTORS-LEARNING-MATERIAL-LIBRARY-P3-TRUSTED-OCR-CROSS-PAGE-RETRIEVAL-AND-CHAT-ROBUSTNESS-01 — DSH 执行报告

- Task: `AITUTORS-LEARNING-MATERIAL-LIBRARY-P3-TRUSTED-OCR-CROSS-PAGE-RETRIEVAL-AND-CHAT-ROBUSTNESS-01`
- Executor: DSH
- Date: 2026-12-04
- Baseline: P1 ACCEPTED, P2 ACCEPTED, P4.1 ACCEPTED
- MIMO review: PENDING
- Owner acceptance: PENDING
- Overall: **CONDITIONAL_ACCEPT**（closure remediation complete; MIMO confirmation pending）

```text
IMPLEMENTATION             = PASS
OCR_QUALITY_GRADING        = PASS（0 trusted / 64 scanned units; 2 revoked by MIMO）
OCR_HUMAN_SAMPLING         = PASS（MIMO reviewed p30/p33; both REVOKE_TRUST）
CROSS_PAGE_RELATIONS       = PASS（10 relations / 17 tests）
RETRIEVAL_EVALUATION       = PASS（41 cases）
CHAT_ROBUSTNESS            = PASS（13 browser scenarios; explicit slow/timeout notice）
BROWSER_E2E                = PASS（13 scenarios + H strict）
P1_REGRESSION              = PASS
P2_REGRESSION              = PASS
P4.1_REGRESSION            = PASS（42 targeted + 991 broad passed; 4 env-only symlink failures）
DATA_INTEGRITY             = PASS
GIT                        = PARTIAL（local commits only; no push）
DSH_FINAL                  = CONDITIONAL_ACCEPT（pending MIMO confirmation）
MIMO_REVIEW                = PENDING
OWNER_ACCEPTANCE           = PENDING
```

## 1. Executive Summary

P3 adds three things P2 lacked:

1. **Graded OCR admission** — scanned content is judged per unit; only 2 of the
   64 scanned units are trusted, the rest stay `ocr_unverified`/`ocr_rejected`.
2. **Cross-page question/answer relations** — 10 real example→answer links across
   PDF pages; both pages stay separate and keep their own citations.
3. **Larger retrieval evidence** — 41 cases (all 25 P2 cases retained), including
   cross-page, version, OCR-trusted and OCR-untrusted cases.

Chat was tested in a real browser with 13 scenarios. Existing idle recovery
(resubscribe from last sequence, stale-running reconciliation, reload recovery)
works, and the composer now shows an explicit slow/timeout notice ("模型响应较慢…"
then "等待已超过 X 秒…") while it keeps recovering. This is a status notice, not a
forced terminal failure; partial content is never discarded.

P3-00 also produced an isolated FTS vs bge-m3 dense vs hybrid comparison; it is
**not integrated** into production retrieval. Details in §7.

## 2. Stage 0 — Actual Code/Data Audit

- Material library: `material`, `material_unit`, `material_chunk`,
  `material_relation`, `material_kfc_link`.
- `material_unit` gained `quality_evidence`, `verification_method`,
  `verification_scope`, `verified_at` in P3; P2 rows keep their status.
- OCR artifacts for 知识清单 exist as a page-level Windows OCR JSON plus rendered
  page images; no confidence score is exposed, so none is fabricated.
- **Root cause of the P2 flat OCR status**: all OCR units were hard-coded
  `needs_review`; there was no per-unit quality assessment or finer splitting.
- Cross-page: no persistent question/answer relation existed; units were one page.
- Retrieval: FTS + 2-gram coverage gate + title/example boost; no relation-aware
  expansion.
- Chat: client idle watchdog (`chat-idle-recovery.ts`) resubscribes from the last
  sequence; stale `running` statuses are reconciled to `idle`; no terminal timeout
  message exists. Chat timeout is configurable (30–1800s).

## 3. Stage 1 — Graded OCR Quality Admission

New module: `Knowledge Intelligence/Retrieval/ocr_quality.py`.

Statuses used:

| Status | Meaning | Trusted |
|---|---|---|
| `accepted` | P1/P2 text units | yes |
| `ocr_auto_accepted` | deterministic prose checks passed | yes |
| `ocr_human_verified` | DSH compared the unit against the rendered page | yes |
| `ocr_unverified` | ambiguous / not checked | no |
| `ocr_rejected` | garbled/formula-corrupted | no |

Checks include: PUA/supplementary-private-use glyphs, CJK ratio, fragment ratio,
formula-symbol density, digit density, known formula misreads (`C02`, `H20`,
`Fe(0H)3`, `Na*`, `CI-`, …), and broken-radical glyphs (`钅`, `艹`, `卩`, `刂`, …).
OCR confidence is not fabricated because Windows OCR does not provide it.

Additional improvements for scanned pages:

- OCR lines are ordered **column-by-column** when both halves carry enough lines,
  instead of globally by y-coordinate (fixes two-column interleaving).
- Scanned units are split at numbered sub-headings, so a clean prose section can
  be graded independently from a formula/table section on the same page.

Result for 知识清单 (pages 18–40):

```text
64 units total
ocr_auto_accepted    1  (p33 method-list prose)
ocr_human_verified   1  (p30 section 1 prose)
ocr_unverified      27
ocr_rejected        35
```

Sampling record (`Retrieval/p3_ocr_verification.json`):

| Page | Finding | Action |
|---|---|---|
| 21 | PM2.5 text numerically corrupted | auto admission revoked |
| 24 | two-column OCR interleaves text | not trusted |
| 26 | typographic risk (`J.`, `熔液`) | auto admission revoked |
| 30 | section 1 prose faithful | unit human-verified |
| 33 | method-list prose clean; formula parts rejected | kept auto-accepted |
| 35 | formula/diagram page interleaves labels | not promoted |

**Caveat (disclosed):** this is a DSH visual spot-check against rendered pages,
not an independent human reviewer. The scope is unit-level only; no other page
was promoted because of it.

Trusted scanned content is therefore **2 units**, not 27. The other 62 remain
available for diagnostics but are never eligible for student evidence.

## 4. Stage 2 — Cross-Page Question/Answer Relations

New module: `Knowledge Intelligence/Retrieval/material_relations.py`.
New table: `learning_materials.material_unit_relation` (unit-level; pages stay
separate).

Rules:

- same material + same chapter;
- example number from `例N`;
- answer marker (`答案`) must appear **after** that example within the candidate
  unit, or on a following unit within 3 pages;
- a marker before the next `例N` is not used for the newer example;
- a question with no number is not force-linked;
- answer/explanation markers on the same unit are not cross-page links.

Persisted: **10 accepted** relations (physics 5·3A new + 课标版), 0 needs_review.

Examples:

```text
new 版 例3  p7  → answer p8
new 版 例4  p8  → answer p9
new 版 例1 p10  → answer p11
new 版 例2 p11  → answer p13
课标版 例1 p3   → answer p4
课标版 例3 p5   → answer p6
课标版 例4 p6   → answer p7
课标版 例6 p8   → answer p9
课标版 例7 p9   → answer p10
课标版 例1 p11  → answer p12
```

Negative rules tested: same-page answer not linked; missing-number P1 example not
linked; repeated `例1` (p5 vs p10) only links the open one; versions never mix;
OCR units have no relations.

Relation-aware retrieval: index metadata carries accepted relations; the service
appends the answer unit to its question hit with `related_via` (question page,
answer page, relation type). Pages remain independent in the citation.

Tests: `test_material_relations_p3.py` — **17 passed** (10 positive pairs + 7
negative/integrity cases), including joint retrieval of p10 + p11.

## 5. Stage 3 — Retrieval Evaluation (41 cases)

All 25 P2 cases were retained unchanged; 16 new cases were added:
cross-page, OCR trusted/untrusted, explicit/unspecified version, extra subjects.

```text
positive cases            35
negative cases             6
total                      41
Recall@5                   1.0000
Precision@5                0.7290
MRR                       0.8643
Hit@1                     0.7714
Source Accuracy           0.9143
Page Accuracy             0.8000
Evidence Coverage         1.0000
Negative Pass             1.0000
needs_review leakage      0
cross-page joint recall   1.0000
```

Interpretation:

- Cross-page joint recall is 1.0 on the 4 cross-page cases.
- Explicit-version queries return the named edition first; unspecified-version
  queries legitimately show both editions.
- Precision/Page Accuracy drop versus P2 because the new cases include
  multi-version and cross-page questions where several pages are valid; failures
  and lower ranks are retained in `p3_retrieval_eval.json`.
- No `needs_review`/`ocr_unverified`/`ocr_rejected` unit was returned as
  eligible (leakage 0).
- Page Accuracy 0.8000 is not an improvement over P2's 0.8182; it is disclosed
  as an open ranking/unitization issue, not claimed as a win.

## 6. Stage 4 — Chat Reliability

Audit found an existing client watchdog: when a streaming session is idle, it
re-subscribes from the last sequence; a stale server `running` status is resolved
to `idle`; a browser reload replays the durable turn. P3 adds a composer status
line: after 15 s it shows "模型响应较慢，已等待 N 秒…"; once the configured
`chat_response_timeout` is exceeded it shows "等待已超过 X 秒，仍在尝试恢复；可停止
后重试。" This is visible, non-destructive, and does not mark the turn complete.

Browser tests (Microsoft Edge, Playwright, `:3000` → `:8001` → `:8810`):

| # | Scenario | Result |
|---|---|---|
| A | OCR auto-accepted trusted hit (知识清单 p33) | PASS |
| B | OCR human-verified trusted hit (p30) | PASS |
| C | untrusted OCR not cited (no 知识清单 / no p24) | PASS |
| D | cross-page example p10 + answer p11 | PASS |
| E | explicit 课标版 preference | PASS |
| F | unspecified version shows both editions | PASS |
| G | two-turn follow-up retains material context | PASS |
| H | negative question abstains | PASS |
| I | slow response shows visible progress | PASS |
| J | reload mid-turn recovers, one answer only | PASS |
| K | completed answer survives reload | PASS |
| L | slow-wait notice visible | PASS |
| M | configured 30s timeout shows timeout notice | PASS |

13/13 passed; console errors 0; screenshots in `DeepTutor/runs/p3_chat_e2e/A..M.png`.

CR assessment:

- CR-01 normal ✅, CR-02 slow progress ✅ (I/L), CR-03 timeout notice ✅ (M,
  configured 30 s), CR-04 disconnect/reload ✅ (J), CR-05 no duplicate ✅ (J),
  CR-06 sources ✅, CR-07 follow-up ✅.
- The timeout notice is informational: the client keeps the durable turn and
  tries to recover; it never fabricates a completed answer or deletes partial
  content.

## 7. P3-00 — DeepTutor Native RAG / Embedding Validation (side result)

Real, isolated validation performed with Ollama `bge-m3:567m` (1024 dim):

- DT's `OllamaEmbeddingAdapter` failed with HTTP 502 because `httpx` routed
  loopback through the system proxy; fixed with `trust_env=False` for loopback.
  The adapter now returns embeddings successfully.
- No active DT embedding profile is configured (`active_profile_id = null`), so
  DT KnowledgeBase/`rag` Chat Tool end-to-end was **not** proven.
- 42 trusted units from 4 materials were embedded directly from Library units
  (no PDF re-parse): FTS / Dense / Hybrid comparison.

| Metric | FTS | Dense | Hybrid |
|---|---|---|---|
| Recall@5 | 0.8000 | 0.9500 | 0.9500 |
| MRR | 0.8139 | 0.8833 | 0.8750 |
| Precision@5 | 0.8750 | 0.7100 | 0.7100 |
| Source Accuracy | 0.9500 | 1.0000 | 1.0000 |
| Page Accuracy | 0.8500 | 0.8500 | 0.9000 |
| Negative Pass | 1.0000 | 1.0000 | 1.0000 |

Decision: **do not switch production retrieval**; Dense/Hybrid improves recall
but loses precision, the sample is small, and DT KB/rag-tool E2E is unproven.
Evidence: `Retrieval/p3_rag_validation.json`.

## 8. Data Safety

```text
QCore production: 175 / 193 / 175 / 375 / 424 / 193 / 796 / 133 / 585
published 169 / unpublished 6
DELTA = 0

KFC-0.1 manifest      9cbc31c3d7a8f8ba… unchanged
V0.1-usable manifest  56076aee5556b3dc… unchanged
Learning records      10 / 10 / 0 unchanged
MinIO                 7 / 7 objects hash-consistent
Library               201 units (102 trusted) / 286 chunks / 10 relations
P1 material           27 units (3 accepted) unchanged
```

- No QCore/KFC/V0.1 write; no original PDF change.
- No orphan units/chunks; page bounds valid; OCR untrusted units have
  `eligible=false`.
- Browser Chat only produced ordinary sessions/messages.
- Preprocessing remains `5c3f4d3` + 8 dirty, untouched.

## 9. Regression

```text
P1 + P2 + P3 material/relation tests   28 passed
P4.1 router/orchestrator              42 passed
P4.1 broad (orchestrator + rag)        991 passed / 46 skipped / 4 env-only failures
QCore Student API                     16 passed
Browser Chat E2E                      13/13
```

The 4 broad-suite failures are Windows symlink privilege (`WinError 1314`)
failures in RAG sandbox tests, unrelated to P3 code.

## 10. Git

```text
Root code/evidence commit   b56da122fe7b01b53ba15165fcd44dac202a5674
DeepTutor commit            251d20919aa625948a9c89ee723f65d2590f7f65
Root gitlink                251d20919aa625948a9c89ee723f65d2590f7f65
DeepTutor branch            aitutor/deeptutor-integration
Preprocessing               5c3f4d3 + 8 dirty（未动）
```

- Local only; **no push** was performed (P2/P3 commits remain unpushed too).
- The closure remediation report/evidence commit follows `4cf0934`.
- P1/P2/P4.1 history was not rewritten.
- Report commit follows `b56da12`.

## 11. OPEN

| Item | Status |
|---|---|
| Chat terminal error state | Notice is informational; no forced terminal failure message |
| Independent human OCR sampling | PARTIAL (DSH visual only) |
| OCR trusted coverage | only 2/64 scanned units |
| Page Accuracy 0.80 | not improved vs P2; open ranking/unitization |
| Cross-page relations | 10 accepted; only physics examples found cleanly |
| DT native KnowledgeBase/`rag` tool E2E | NOT DONE |
| Dense/Hybrid integration | NOT DONE (decision: keep FTS) |
| Reranker | NOT STARTED |
| Remote push | blocked; requires Owner authorization |

## 12. P3 Acceptance Checklist

| ID | Criterion | Result |
|---|---|---|
| P3-01 | Baseline audit | PASS |
| P3-02 | OCR quality grading | PASS |
| P3-03 | Reliable OCR enters trusted retrieval | PARTIAL (mechanism verified; 0 surviving trusted units) |
| P3-04 | Untrusted OCR no leakage | PASS (0) |
| P3-05 | Human sampling process | PASS (MIMO reviewed; both revoked) |
| P3-06 | Cross-page relation mechanism | PASS |
| P3-07 | No chapter/version mis-link | PASS |
| P3-08 | Joint question/answer retrieval | PASS (4/4 joint recall) |
| P3-09 | ≥15 relation tests | PASS (17) |
| P3-10 | ≥40 retrieval cases | PASS (41) |
| P3-11 | 25 P2 cases retained | PASS |
| P3-12 | Ranking optimization disclosed | PASS (metrics disclosed; Page not improved) |
| P3-13 | Chat slow/timeout handling | PASS |
| P3-14 | ≥6 Chat scenarios | PASS (13 + H strict) |
| P3-15 | Browser E2E | PASS |
| P3-16 | P1/P2/P4.1 regression | PASS |
| P3-17 | QCore/KFC/V0.1/Learning protection | PASS |
| P3-18 | MinIO/PG/PDF integrity | PASS |
| P3-19 | Git local + gitlink | PASS (local only) |
| P3-20 | Report/evidence | PASS |

## 13. Recommendation

P3 materially improves the trusted-content boundary and adds real cross-page
question/answer evidence without merging pages. Before another expansion:

1. decide whether the informational timeout notice is enough, or add a terminal
   "timed out, retry" action (keep partial content);
2. have an independent reviewer (MIMO/Owner) confirm the 2 trusted OCR units and
   the sampling record;
3. consider a calibrated FTS-heavy hybrid only after DT native KB/`rag` E2E;
4. keep scanning the OCR rejection reasons — the current 35/64 rejection rate is
   honest, not a failure to hide.


## 14. Closure Remediation (final trust revocation)

### 14.1 Original C/H evidence preserved

The original C/H records timed out and had no real assistant answer, but were
initially recorded PASS. They are preserved, not deleted:

```text
C_original_timedout.json  timedOut=true  183s  273 chars
H_original_timedout.json  timedOut=true  183s  3650 chars (no assistant answer)
SHA256 C 8898046B0E9B16F028A27EE0863871D581E7B0E4BF109738B81E39BA92159C35
SHA256 H 388B78552650ABC609E7C66536A60B128CBAC63BB44B86A9E56FD0CA0042BE64
```

### 14.2 C recheck — real answer, no untrusted citation

- query: colloidal stability; deepseek-flash completed in 21 s.
- answer 1,223 chars; source footer present.
- retrieval only eligible KFC nodes, 0 teaching-material units; no 知识清单,
  no PDF page 24.
- classification PASS; evidence C_recheck.json / C_recheck.png.

### 14.3 H recheck — real refusal answer

- query: quantum entanglement in high-school chemistry; completed in 108 s.
- answer 2,017 chars; no source footer; 0 eligible sources; explicit statement
  that it is outside the high-school chemistry syllabus.
- classification PASS; evidence H_recheck.json / H_recheck.png.

### 14.4 H strict abstention v2

After adding a no-evidence instruction to the P4.1 chat path and routing
"如何应用" to knowledge retrieval, the original H query was re-run:

- completed in 68 s; 0 retrieval hits; no footer; no [S#]; no PDF page.
- explicitly says no reliable material evidence and labels the general
  background as AI-generated, not textbook content.
- 1,946 chars: still longer than ideal, but no faux-textbook claim or citation.
- classification PASS with the length caveat; evidence H_strict_recheck.json.

### 14.5 OCR trust revocation (MIMO verdicts)

MIMO reviewed p30/p33 and returned REVOKE_TRUST for both:

| Unit | Previous | Now | Reason |
|---|---|---|---|
| tmu-2d693273-p030-u01 | ocr_human_verified | ocr_unverified / eligible=false | cross-column heading insertion corrupts semantics |
| tmu-2d693273-p033-u01 | ocr_auto_accepted | ocr_unverified / eligible=false | ozone formula/digits seriously misread |

Audit evidence is in `Retrieval/p3_ocr_revocation.json`; OCR text, OCR JSON,
rendered page images and hashes are preserved. No re-OCR, no PDF change.

After revocation (measured):

```text
扫描资料 64 units: trusted 0 / unverified 29 / rejected 35
全库 units 201; eligible 100
p30/p33 eligible=false in DB and excluded from the rebuilt FTS index
```

The original 41-case evaluation is kept unchanged; a post-revocation run keeps
all 41 cases and adds NC30/NC33 negatives. X06/X07 now fail by construction
(the revoked pages are gone); 43 cases total, revoked leakage 0, negative pass
1.0. Evidence: `Retrieval/p3_retrieval_eval_after_revocation.json`.

### 14.6 OCR package mapping correction

The package image paths were not actually swapped; the unit `printed_page`
metadata was wrong (p30 stored 4, p33 stored 203), which made the mapping look
inconsistent. Corrected to printed pages 13/16, with image SHA-256, OCR JSON page,
PDF page, unit text and text SHA-256 all recorded.

- corrected package: `Retrieval/p3_ocr_independent_review_package.json`
- previous package preserved: `Retrieval/p3_ocr_independent_review_package_v1.json`
- revocation still stands regardless of the mapping correction.

### 14.7 P3-20 layer diagnosis (important correction)

P3's scanned OCR artifacts were produced by **Windows.Media.Ocr**, not
PaddleOCR-VL-1.6. No PaddleOCR-VL artifacts exist for these pages in this
checkout, so a PaddleOCR-VL root-cause verdict is **NOT_REPRODUCIBLE**.

Line-by-line rerun of the same 300-DPI images with the same Windows OCR engine:

```text
p30: 96 lines, 96/96 exact match on rerun
p33: 86 lines, 86/86 exact match on rerun
```

Layer findings:

- L0 input: correct pages (SHA recorded); no crop.
- L1/L2: Windows OCR has no separate layout/crop stage.
- L3 p33: Windows OCR reads the ozone equation `3O2 -> 2O3` as `30`/`203`
  (OCR_MODEL_RECOGNITION_ERROR for that engine).
- L4 p30: column reordering heuristic plus heading placement produced
  cross-column insertion (READING_ORDER_ERROR / RESULT_MERGE_ERROR downstream,
  not a PaddleOCR-VL model failure).
- L5: unit segmentation then inherited the cross-column text (DOWNSTREAM effect).
- L6: image paths correct; printed page metadata was wrong
  (AUDIT_PACKAGE_MAPPING_ERROR).

Conclusion: do not blame PaddleOCR-VL-1.6 for these two pages. PaddleOCR-VL was
not run on them. If PaddleOCR-VL is to be evaluated, it needs a separate run with
its own layout/VLM artifacts; that is OPEN and not part of this closure.

Evidence: `Retrieval/p3_p20_diagnosis.json` (rerun is line-identical: p30 96/96,
p33 86/86), `Retrieval/p3_ocr_revocation.json`, corrected package and v1 package.
