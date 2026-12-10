# QCore Question Relation Model and Historical Identity Integration

## Final state

```text
Candidate groups                 4,019
Unique candidate Questions       8,175
Cross-group overlap Questions      126
Final identity groups            3,956
Final group members              8,175
SAME evidence pairs              4,519
SIMILAR relations                    8
Remaining unresolved groups           0
```

## Production

```text
Alembic                      9f4a1c2d3e5b
Questions                    228,506 (unchanged)
Revisions                    246,164 (unchanged)
Instances                    228,506 (unchanged)
Identity groups                3,956
Group members                  8,175
SAME evidence                  4,519
SIMILAR relations                  8
```

No physical Question merge, deletion or reassignment.

## Capability

- Formal identity-group and member tables.
- Same-pair evidence table.
- SIMILAR relation table with dimensions.
- Read-only `GET /student/questions/{question_id}/identity`.
- Distinct paper count versus Instance occurrence count.
- Cross-group overlap resolved by SAME components, with 126 per-Question records.

## Status

```text
RELATION MODEL       ACTIVE
HISTORICAL IMPORT    COMPLETE
IDENTITY QUERY       ACTIVE
OCCURRENCE STATS     ACTIVE (year/exam only when source metadata present)
GIT PUSH             NOT PERFORMED
MIMO FINAL REVIEW    PENDING
```

Owner-review-only status remains for relation approval; no historical merge was applied.
