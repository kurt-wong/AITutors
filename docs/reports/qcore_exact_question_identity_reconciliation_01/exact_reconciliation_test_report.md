# Exact Identity Reconciliation — Test Report

## Command

```powershell
cd D:\Project\AITutors
D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe -m pytest -q `
  docs\reports\qcore_exact_question_identity_reconciliation_01\tests\test_exact_reconciliation.py
```

## Result

```text
5 passed
```

## Assertions

- exact group members: 21,462 unique Questions;
- exact groups: 10,128;
- exact-stem candidates: 3,554;
- no-exact-match rows: 203,432;
- conflict rows: 58;
- partition: 21,462 + 3,554 + 203,432 + 58 = 228,506;
- group member counts match group rows;
- no-exact-match rows are not labeled DISTINCT;
- source-evidence-pending rows: 175;
- five MiMo conflict components are recorded as `LLM_ADJUDICATED`;
- 0 production writes and 0 Git operations.

## MiMo conflict results

```text
components       5
SIMILAR_VARIANT  3
IDENTITY_UNRESOLVED 2
```

Raw responses are under `mimo_raw/`.
