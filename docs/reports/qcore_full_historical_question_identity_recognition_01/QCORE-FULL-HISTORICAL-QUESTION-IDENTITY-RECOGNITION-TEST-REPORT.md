# Full Historical Question Identity Recognition — Test Report

## Command

```powershell
cd D:\Project\AITutors
D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe -m pytest -q `
  docs\reports\qcore_full_historical_question_identity_recognition_01\tests\test_full_identity_recognition.py
```

## Result

```text
5 passed
```

## Assertions

- inventory contains exactly 220,331 unique target Questions;
- every target has one processing status;
- status arithmetic closes to 220,331;
- SAME / SIMILAR / DISTINCT / NO_MATCH / EVIDENCE / MODEL counts match the report;
- processing summary matches inventory and records 0 multimodal calls, 0 production writes;
- candidate relations are unique undirected pairs and all are `AUDIT_ONLY`.

## Processing evidence

```text
Target baseline        220,331
Inventory rows         220,331
Unique inventory IDs   220,331
Production writes            0
Multimodal model calls       0
```

## Verification scope

This is artifact verification over the full recognition results. It is not an independent visual ground-truth test. No independent human labels were available for precision/recall claims; no such metric is fabricated.
