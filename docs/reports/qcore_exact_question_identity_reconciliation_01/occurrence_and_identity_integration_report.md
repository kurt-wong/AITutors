# QCore Exact Identity and Occurrence Integration Report

- Task: `AITUTORS-QCORE-QUESTION-OCCURRENCE-AND-DYNAMIC-IDENTITY-INTEGRATION-01`
- Production exact identity integration: **completed**
- Occurrence query: **active**
- Production backup: created before integration
- Git commit: **9878c961b**; push: **none**

## 1. Integration result

Before:

```text
Identity Groups      3,956
Group Members        8,175
Questions          228,506
Instances          228,506
```

After exact integration:

```text
Identity Groups     10,128
Group Members       21,462
Independent Questions 207,044
Questions          228,506  (unchanged)
Instances          228,506  (unchanged)
Revisions          246,164  (unchanged)
```

Group membership verification:

```text
Questions in more than one group   0
Orphan members                     0
Empty groups                       0
```

The import is idempotent; a second run produced the same counts.

## 2. Exact identity source

From:

```text
docs/reports/qcore_exact_question_identity_reconciliation_01/
```

Used:

```text
exact_identity_groups.csv
exact_identity_group_members.csv
```

Only exact fingerprint groups were imported.

- 3,956 existing groups preserved.
- 6,172 target-only exact groups added.
- Existing members preserved.
- Target exact members added.
- 3,554 exact-stem variants were not added to SAME groups.
- 203,432 NO_EXACT_MATCH Questions remain independent.
- 58 conflict Questions remain independent and are not merged.

## 3. Occurrence statistics

The formal model now supports:

```text
question_count
occurrence_count
source_document_count
identity_group_id
identity_status
```

Measured production totals:

```text
Identity-group occurrences       21,462
Independent Question occurrences 207,044
Total valid instances            228,506
Maximum group occurrence             28
```

A group count is the number of valid Question Instances across all member Questions. An independent Question uses its own Instance count.

## 4. Query/API

Existing identity endpoint now returns both grouped and independent Questions:

```text
GET /student/questions/{question_id}/identity
```

Examples verified:

- new exact group member → 200, group ID returned;
- independent Question → 200, group ID empty, occurrence_count 1;
- high-frequency endpoint → 200.

New endpoint:

```text
GET /student/identity/high-frequency?limit=20
```

It returns group occurrence counts and distinct source-document counts, ordered by occurrence.

## 5. Dynamic exact matching

Added repository lookup:

```text
find_identity_group_by_fingerprint()
```

and integrated it into `persist_mapping()`:

```text
new Question fingerprint
  -> existing group canonical fingerprint
  -> reuse canonical Question
  -> add new Question Instance
```

The group canonical fingerprints were backfilled for all 10,128 groups.

This is exact-fingerprint reuse only; no LLM is used in the formal ingestion path.

## 6. Backup and safety

Backup before the exact import:

```text
D:\QCoreBackups\2026-12-11\qcore_before_exact_identity_integration.dump
size   563,406,551 bytes
sha256 EB5A32D3719A5250CC5D8D157A39B6852CEE6534E8948672AB9A75A87C7E60DB

Restore drill:

```text
temp database qcore_exact_restore_check_20261211
pg_restore exit 0
Questions 228,506
Instances 228,506
Groups 3,956
Members 8,175
```

The restored snapshot matches the pre-integration baseline.
```

Production changes were limited to:

```text
qcore_question_identity_groups
qcore_question_identity_group_members
qcore_question_identity_groups.canonical_fingerprint
```

No Question, Revision, Instance, answer, explanation or publication state was changed.

## 7. Tests

```text
test_student_api.py          16 passed
test_identity_route.py        2 passed
```

Production API smoke:

```text
GET /student/questions                        200
GET new-group identity                        200
GET independent identity                      200
GET /student/identity/high-frequency          200
```

## 8. Remaining limitations

1. No admin frontend was added; the high-frequency query is available as a read-only API.
2. Periodic scanning is represented by the existing group consistency query and import scripts; no separate scheduler was deployed.
3. The 58 conflicts remain independent; MIMO conflict decisions are retained as audit evidence and were not written as groups.
4. The 3,554 exact-stem variants remain independent and are not counted as SAME occurrences.
5. The 175 source-evidence-pending Questions remain independent and do not block occurrence statistics.
6. Existing formal group rows were not deleted or rewritten; new groups/members were additive.

## 9. Final status

```text
EXACT IDENTITY GROUPS        = 10,128
GROUP MEMBERS                = 21,462
INDEPENDENT QUESTIONS        = 207,044
TOTAL QUESTIONS              = 228,506
TOTAL INSTANCES              = 228,506
OCCURRENCE QUERY             = ACTIVE
DYNAMIC EXACT MATCH          = IMPLEMENTED
PRODUCTION BACKUP            = PRESENT
QUESTION/INSTANCE CHANGES    = 0
GIT COMMIT                   = 9878c961b\nGIT PUSH                     = NONE
MIMO FINAL REVIEW            = PENDING
```


