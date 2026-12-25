# Final Identity Recognition — Test Report

## Command

```powershell
cd D:\Project\AITutors
D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe -m pytest -q `
  docs\reports\qcore_full_historical_identity_recognition_completion_01\tests\test_final_identity_completion.py
```

## Result

```text
5 passed
```

## Assertions

- final inventory has 228,506 rows and 228,506 unique Question IDs;
- each Question has exactly one final identity status;
- only the five allowed terminal states are present;
- state counts close to 228,506;
- 8,175 existing formal members are `SAME_QUESTION` with a group ID;
- search coverage has 228,506 unique Questions;
- evidence index has 228,506 unique Questions;
- no intermediate `SAME_CANDIDATE`, `NO_MATCH_FOUND`, `EVIDENCE_INSUFFICIENT` appears in the final inventory;
- processing summary records 0 production writes and 0 visual model calls.

## Important limitation

The tests verify artifact closure and terminal-state exclusivity. They do not convert the missing approximate/semantic/visual searching into completed work. No precision/recall claim is made without independent labels.


