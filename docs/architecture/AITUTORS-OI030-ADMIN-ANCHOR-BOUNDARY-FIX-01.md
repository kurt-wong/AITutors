# OI-030 — Deterministic Admin-Prefix Boundary Fix (C-09)

- Task: `AITUTORS-LEARNING-CONTINUITY-OI029-OI030-AND-BASELINE-SYNCHRONIZATION-01`
- Date: 2026-12-25
- Preprocessing Commits: `b443efc` → `f86edaf` → `a87f38e57199334ea9b6b9141f1c26d7126e76a5`
- Status: **IMPLEMENTED AND VERIFIED locally; MIMO re-review PASS WITH DOCUMENTED LIMITATIONS; OI-030 remains OPEN pending final sync review/Owner closure** (not closed by DSH).

## 1. Problem

C-08/`dca741f8` fixed the 2023 Beijing target (19 questions / 19 standalone / 0 composites), but the deterministic `segment.py` admin-prelude heuristic could still strip a legitimate passage when it contained an anchor word (`准考证`, `注意事项`, etc.). The LLM path already passes the full line-plane context; this fix only hardens the deterministic batch/dual-source fallback and keeps an explicit boundary against the LLM path.

## 2. Change

File: `Preprocessing/exam_import/segment.py`

- Admin prelude is recognized only in the leading short prelude block before any passage-like line. It may start with a strong anchor, a weak admin term, a short generic instruction, or a full-sentence admin preamble (`本试卷...`/`考生须...`); a later anchor after substantial prose cannot start a global cut.
- Strong anchors (`注意事项|本试卷|准考证|2B铅笔|黑色签字笔`) and weak admin terms (`答题卡|考试时间`) are separated. Weak terms require an explicit admin shape (e.g. `考试时间` with a minute count, or an instruction-form `答题卡` line).
- Existing prefix consumption still stops at the first genuine material line; real admin preamble followed by a passage remains supported.
- No LLM output, line-plane context, schema, options, answer evidence, or Standard A/B rule was changed.

## 3. Tests and evidence

- New `tests/test_oi030_admin_anchor_boundaries.py`:
  1. passage with `考试时间` / `准考证` / `注意事项` in prose is not stripped, retains a Composite unit;
  2. admin preamble followed by a passage beginning `考试时间安排表...` is treated as material, not admin;
  3. LLM prompt contains all line IDs and both Standard A/B labels.
  4. first passage line containing `准考证` is not stripped as admin;
  5. weak-term-only admin prelude (`考试时间90分钟。` / `请将答案...答题卡`) is stripped, so it does not become a false Composite.
- Regression run:
  - OI-030 + C-03 + Composite + LLM tests: **27 passed, 1 skipped** (`evidence/oi030-final-pytest.txt`);
  - 2023 Beijing target: **19 questions / 19 units / 19 standalone / 0 composites** (`evidence/oi030-final-real-sample.txt`).
- The skipped test is a pre-existing environmental skip (real LLM/TSC env absent), not a new OI-030 failure.
- No new OCR, QCore data, schema, Production, or C-02 state changes were made by the code change.

## 4. Boundary and remaining acceptance

- LLM responsibilities remain semantic (shared material, explicit binding instruction, sub-question dependency, Standard A/B); deterministic code performs structural checks.
- The deterministic fallback is still heuristic, not a proof for arbitrary unseen anchor usage; broader corpus regression is an acceptance follow-up, not a reason to reopen C-03.
- MIMO independent review and Owner acceptance are required before OI-030 is closed. If MIMO finds no Critical/High issue and accepts the boundary tests, DSH will close OI-030 in the final governance update; otherwise it remains OPEN.
- First MIMO review found and reproduced two boundary misses; both are fixed in `f86edaf` and covered by tests. The MIMO re-review passed with documented limitations and noted a full-sentence admin prelude residual; that case is now covered and fixed in `a87f38e` with a regression test. The deterministic heuristic is still bounded, so closure remains subject to final MIMO/Owner acceptance, not DSH self-declaration.
