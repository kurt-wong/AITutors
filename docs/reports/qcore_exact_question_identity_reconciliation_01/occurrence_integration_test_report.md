# Occurrence and Identity Integration — Test Report

## Automated tests

```text
Question Core/tests/strict_adapter/test_student_api.py      16 passed
Question Core/tests/strict_adapter/test_identity_route.py    2 passed
exact_reconciliation tests                                    5 passed
```

## Production read-only smoke

```text
GET /student/questions                         200
GET new exact group identity                   200
GET independent identity                       200
GET /student/identity/high-frequency           200
```

## Verified data

```text
Identity groups       10,128
Group members         21,462
Independent Questions 207,044
Questions             228,506
Instances             228,506
Revisions             246,164
```

Group consistency:

```text
Questions in multiple groups   0
Orphan group members           0
Empty groups                   0
```

Occurrence:

```text
Grouped instances           21,462
Independent instances      207,044
Total occurrence count     228,506
Max group occurrence            28
```

## Backup/restore

```text
Backup: qcore_before_exact_identity_integration.dump
Restore: qcore_exact_restore_check_20261211
Restore exit: 0
Restored groups 3,956 / members 8,175
Restored Questions 228,506 / Instances 228,506
```

## Production safety

```text
Question/Revision/Instance changes   0
Answer/Explanation/Publication changes 0
Git commit/push                        0
```

## Not claimed

- No admin frontend was built; API only.
- No separate scheduled daemon was deployed.
- MIMO independent review is pending.
