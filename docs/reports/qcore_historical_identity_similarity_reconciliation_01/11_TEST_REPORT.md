# Test Report

## 1. Environment

- Audit output: local files under `docs/reports/qcore_historical_identity_similarity_reconciliation_01/`.
- Production QCore: read-only (`SELECT` only); no DDL/DML.
- The current shell's external `QCORE_TEST_DATABASE_URL=qcore_dev_test` was not used by this audit; the production connection was an explicit read-only connection.
- No production service restart or test write.
- No test DB write was required for the audit artifact tests; the 6 safety tests validate allowlist rejection without connecting.

## 2. Test command

```powershell
cd D:\Project\AITutors\Question Core
D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe -m pytest -q tests\test_historical_reconciliation.py
```

Result:

```text
10 passed
```

Additional fail-closed allowlist test (no DB connection; target URL validation only):

```text
tests/persistence/integration/test_safety.py
6 passed
```

Coverage:

- all 4,019 candidate groups covered by group audit;
- pairwise rows are undirected and unique after cross-group deduplication;
- every SAME pair has canonical fingerprint and source-package evidence markers;
- unresolved pairs remain UNRESOLVED and are never exported as UNRELATED;
- SIMILAR relations are unique, owner-review-only and multi-dimensional;
- KnowledgeNode-only relations are not present;
- symmetric pair normalization is tested;
- no transitive relation is emitted.

## 3. Data integrity checks

Read-only production query:

```text
Questions          228,506
Revisions          246,164
Instances          228,506
orphan Instances   0
orphan Revisions   0
Questions without Instance 0
```

## 4. Existing baseline tests

This audit did not modify production code. Prior baseline failures remain documented:

```text
D9 reimport: 4 passed / 5 failed
Invariants: 2 failed
```

No assertion, golden digest or existing test was changed.

## 5. Limitations

- Artifact tests validate the generated audit outputs, not an independent re-OCR of 4,019 groups.
- 1,746 evidence rows lack a reachable PDF; 1,522 lack a reachable manifest. Those pairs are not promoted to SAME.
- No near-duplicate vector search across all 228,506 Questions was performed; similarity was audited within candidate members by exact normalized stem, yielding 8 OPTION_VARIANT pairs.
