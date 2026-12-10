# Test Report

## Implemented and executed

```text
Question Core/tests/strict_adapter/test_identity_route.py   2 passed
Question Core/tests/strict_adapter/test_student_api.py      16 passed
```

`test_identity_route.py` verifies:

- identity route returns group and counts when reader is configured;
- identity route fails closed (503) when no identity reader is configured.

## Isolated relation rehearsal

On `qcore_upgrade_restore_check_20261210`:

- `alembic upgrade 9f4a1c2d3e5b`: exit 0;
- full import: 3,956 groups / 8,175 members / 4,519 SAME evidence / 8 SIMILAR;
- second import: same counts, no duplicates;
- `identity_view` query on a real member returned group, 2 Questions, 2 Instances, 2 papers.

## Validation script

`Infrastructure/scripts/validate_identity_groups.py`:

```text
groups 3,956
members 8,175
fingerprint-conflicting groups 0
SIMILAR-inside-SAME conflicts 0
cross-group overlap Questions 126
instances 8,175
distinct papers 1,547
```

## Baseline failures

No existing test was modified, skipped or weakened. Previously documented D9/invariants baseline failures are not claimed as PASS by this task.

## Limitations

- Year/exam-type statistics depend on parsable source metadata; absent metadata is not guessed.
- The identity route is intentionally minimal; a full occurrence-statistics product API is follow-up.
- Fingerprint group validation is exact canonical fingerprint equality; source visual comparison remains the prior documented audit limitation.
