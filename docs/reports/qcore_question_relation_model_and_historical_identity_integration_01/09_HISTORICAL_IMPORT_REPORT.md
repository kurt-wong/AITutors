# Historical Import Report

## Preview before migration

```text
Final identity groups       3,956
Final group members         8,175
SAME evidence pairs         4,519
SIMILAR relations               8
Original candidate groups   4,019
Cross-group overlap Q         126
```

The drop from 4,019 candidate groups to 3,956 identity groups is the result of resolving the 126 cross-group Question overlaps through SAME connected components. It is not a count of merged Questions; all 8,175 Questions remain.

## Input files and SHA256

```text
04_FINAL_IDENTITY_GROUPS.csv       7aba03f7edec5397f2911f235f0d88fe4caa2359e94a29e061d082fda3f8515c
05_IDENTITY_GROUP_MEMBERS.csv      c2da02ad8d0e3c42fe67d44af6ed63fbac473dce339af14c6f6464c9b51d8a24
06_SAME_RELATION_EVIDENCE.csv      b75b21494b5e344a86c77026f4afdeb039a563ba2822b7df8353211495114ea2
07_SIMILAR_RELATIONS.csv           aab1a73fe0b77384e813f82b23f817422b6fb36b54a295ed2502604cbe412444
```

## Isolated rehearsal

On `qcore_upgrade_restore_check_20261210`:

1. upgraded to `9f4a1c2d3e5b`;
2. imported the complete relation set;
3. repeated import produced no duplicate rows.

## Production import

```text
alembic_version            9f4a1c2d3e5b
identity groups            3,956
group members              8,175
SAME evidence rows         4,519
SIMILAR relation rows          8
```

The importer uses `ON CONFLICT DO NOTHING` on group keys, `(normalization_version, question_id)`, SAME pair keys and relation pair keys.

No Question, Revision or Instance row was merged, deleted or reassigned.

## Idempotency

Repeated import is safe and does not overwrite existing rows. Batch input SHA256 values are emitted by the importer for audit traceability.
