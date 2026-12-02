# AITUTORS-QCORE-CHAT-TRUSTED-CONTEXT-P0-C1-CLOSURE-REPORT

- Task: `AITUTORS-QCORE-CHAT-TRUSTED-CONTEXT-P0-C1-CLOSURE-01`
- Executor: DSH
- Scope: C1 router index fingerprint only
- MIMO independent review: pending

## A. Actual Git baseline

At C1 start:

```text
Root           74ee6406e (main)
DeepTutor      d911db6a3 (aitutor/deeptutor-integration)
Preprocessing  3a5e822 (main; pre-existing dirty worktree)
Root gitlink   d911db6a3
```

Notes:

- DeepTutor's only tracked dirty file was `web/next-env.d.ts` (pre-existing generated diff), plus untracked caches/locks.
- Preprocessing's 8 dirty files and untracked OCR/reslice outputs were left untouched.
- Root had pre-existing `AGENTS.md`/submodule/data/recovery dirt unrelated to C1.

## B. C1 fix evidence

Command:

```text
python scripts/build_router_index.py
```

Result:

```text
Indexed 55 routers; 751 routes
```

Fingerprint:

```text
before: 2b1a84fb91a771ba19969adc19f483e831504997b50bb277628d682fe5cd7c5f
after:  0ff4489ed0cb161a9618beaa1f61c9bf697083b65d716ad4c2e61ee2eb3f6d28
```

Changed file:

```text
deeptutor/api/router_index.json
1 file changed, 97 insertions(+), 1 deletion(-)
```

Diff review:

- only the fingerprint line changed plus added route entries;
- added entries are expected current routes:
  - `/qcore/worksheets`
  - `/qcore/worksheets/{worksheet_id}.pdf`
  - `/qcore/paper/submit`
  - `/qcore/paper/ocr-submit`
  - `/qcore/paper/ocr-sheet`
  - `/qcore/paper/sheets/{sheet_id}`
  - `/qcore/photo/regions`
  - `/qcore/photo/question`
  - `/qcore/photo/unknown/{session_id}`
  - `/qcore/photo/unknown/{session_id}/rematch`
  - `/qcore/mastery/summary`
  - `/qcore/recommendations`
- no route deletions or unrelated route changes were observed;
- no generator/router loader source was modified;
- no fingerprint or test assertion was hand-edited.

## C. Test results

### C1 targeted

Command:

```text
pytest -q tests/api/test_router_loader.py
```

Result:

```text
5 passed
```

`test_repository_index_matches_router_sources` passed.

### Related API set

Command:

```text
pytest -q tests/api/test_router_loader.py tests/api/test_practice.py \
  tests/api/test_practice_qc.py tests/api/test_qc_learning.py \
  tests/api/test_unified_ws_turn_runtime.py tests/api/test_unified_ws_protocol.py
```

Result:

```text
86 passed, 5 warnings
```

### Full `tests/api` (broader check)

Command:

```text
pytest -q tests/api
```

Result:

```text
1230 passed, 8 failed, 23 skipped, 6 warnings
```

The 8 failures are unrelated environment/platform failures:

- Windows symlink privilege (`WinError 1314`) in `test_output_files.py` /
  `test_render_storage.py`;
- Windows path separator normalization (`\\tmp` vs `/tmp`) in
  `test_subagents_router.py`.

They are not caused by the router index change; the C1 file itself passes and
the related practice/WS suite passes. They are recorded here rather than hidden.

MIMO's prior `672 passed / 1 failed / 4 skipped` exact command was not present
in the repository, so this report does not claim an exact reproduction of that
range. It records the exact commands actually run above.

### Frontend

```text
node ./scripts/typecheck.mjs   exit 0
```

No P0 frontend/backend code changed in this C1 task; only the generated router
index changed.

## D. P0 behavior preservation

The C1 diff contains only:

```text
deeptutor/api/router_index.json
```

No changes to:

- `_region_match_decision`;
- QCore Student API calls;
- `qcore_context.py`;
- Chat/WebSocket/session/message code;
- region reference propagation;
- Unknown Session logic;
- learning-record paths;
- QCore formal data.

Therefore the existing P0 behavior is unchanged by construction.

## E. Final status

```text
C1 = CLOSED
P0_IMPLEMENTATION = PRESERVED
ARCHITECTURE = KEEP_DT
RAG_AUDIT = ADAPT_DT_RAG (READ_ONLY, ACCEPTED)
SCOPE_EXPANSION = NONE
MIMO_REVIEW = PENDING
```

C1 is closed pending MIMO independent review. No Learning Material Library,
RAG implementation, embedding, reranker, or other deferred work was started.
