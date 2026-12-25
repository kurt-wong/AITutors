# Test Report

## Environment

- Task output: `docs/reports/qcore_historical_unresolved_evidence_recovery_01/`
- Production QCore: read-only SELECT only.
- The external shell variable `QCORE_TEST_DATABASE_URL=qcore_dev_test` was not used; the artifact tests connect to no database.
- No production service restart.
- No production or test DB write was needed.
- The task tests read generated CSV/Markdown artifacts only.

## Command

```powershell
cd D:\Project\AITutors
D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe -m pytest -q `
  docs\reports\qcore_historical_unresolved_evidence_recovery_01\tests\test_evidence_recovery_audit.py
```

Result:

```text
6 passed
```

## Assertions

- 1,772 missing evidence records recovered;
- 385 unique source documents;
- all 1,772 manifests found and valid;
- all 1,772 records have `AUDIT_INDEX_ERROR` evidence with first-round vs actual reference;
- 245 DOCX/DOC hash matches; 0 hash mismatches;
- all 933 pairs explicitly upgraded from UNRESOLVED to SAME_QUESTION;
- all 983 revised groups are SAME_QUESTION;
- no UNRESOLVED rows remain;
- fingerprint sample has 778 Questions and 0 mismatches.

## Related first-round tests

The first-round audit tests remain valid:

```text
Question Core/tests/test_historical_reconciliation.py
8 passed
```

Test safety allowlist remains valid:

```text
Question Core/tests/persistence/integration/test_safety.py
6 passed
```

## No regression fabrication

No existing assertion, golden digest or baseline data was changed to force PASS.

## Limitations

- Source hash for 1,527 PDFs is UNVERIFIED because the manifest has no expected PDF SHA.
- Fingerprint rule validation is a 372-group sample, not a full visual check of all 4,019 groups.
- No full similarity-vector scan across 228,506 Questions was performed.
