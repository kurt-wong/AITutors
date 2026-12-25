# QCORE Question Identity Full Coverage — Test Report

## Environment

- Production QCore: read-only SELECT only.
- No production write, migration, service restart or Git operation.
- Audit outputs: local CSV/JSONL/Markdown.
- Artifact tests do not connect to a database.

## Command

```powershell
cd D:\Project\AITutors
D:\Project\AITutors\DeepTutor\.venv\Scripts\python.exe -m pytest -q `
  docs\reports\qcore_question_identity_full_coverage_audit_01\tests\test_full_coverage_audit.py
```

Result:

```text
6 passed
```

## Assertions

```text
total_questions                       228,506
identity_grouped_questions              8,175
ungrouped_questions                   220,331
grouped + ungrouped                   228,506
classification sum                    220,331
inventory unique Questions            220,331
existing identity groups                3,956
existing group members                  8,175
existing SAME evidence                  4,519
existing SIMILAR relations                  8
duplicate group members                     0
empty groups                                0
orphan members                              0
SIMILAR-inside-SAME                         0
```

Candidate evidence lines:

```text
13,353
```

and all candidate pairs are unique undirected pairs with `review_status = AUDIT_ONLY`.

## Coverage scan

The scan parsed all 228,506 latest Revision payloads with the production `QuestionContent` and `canonical_question_fingerprint` code.

```text
parsed Questions       228,506
parse failures                0
fingerprints available 228,506
```

## Existing tests

The existing Student API test suite remains unchanged; no assertion was modified or skipped.

## Limits

- Candidate discovery is exact canonical fingerprint + exact normalized stem, not an exhaustive semantic/visual comparison.
- Structured content remains in `STRUCTURE_REVIEW` where no exact candidate was found.
- Source packages were checked for presence by `source_document_id`; original-file SHA status was not redefined by this audit.
