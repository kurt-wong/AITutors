# Exact Question Identity Reconciliation Report

- Task: `AITUTORS-QCORE-EXACT-QUESTION-IDENTITY-RECONCILIATION-01`
- Scope: all 228,506 Questions
- Mode: offline only; production writes **0**
- Final basis: canonical fingerprint equality + exact normalized stem + directed conflict adjudication
- Git: no commit / no push
- MIMO independent review: **PENDING**

## 1. Full partition

```text
Exact SAME_QUESTION             21,462
Exact-stem variant candidates    3,554
No exact match                  203,432
Identity conflicts                  58
TOTAL                           228,506
```

The partition is closed and no Question appears in more than one category.

## 2. Exact identity groups

```text
Existing formal Identity Groups     3,956
New exact target groups             6,172
Total exact identity groups        10,128
Exact group members                 21,462
```

`21,462` = existing 8,175 formal members + 13,287 target exact fingerprint matches.

These are offline exact groups. No production Group or member was written.

## 3. Exact-stem variants

```text
3,554 Questions
```

Basis:

```text
normalized stem equal
AND canonical fingerprint differs
```

These are `EXACT_STEM_VARIANT_CANDIDATE`; they are not merged into SAME.

## 4. No exact match

```text
203,432 Questions
```

Basis:

- no exact fingerprint match;
- no exact normalized-stem match;
- not one of the 58 conflicts.

`NO_EXACT_MATCH` is explicitly **not** `DISTINCT_QUESTION`; it does not claim that the Question has no duplicate anywhere.

## 5. Source evidence

Reused prior source recovery:

```text
Source evidence pending    175
SHA MATCH                  245
SHA UNVERIFIED            1,527
SHA MISMATCH                  0
```

UNVERIFIED was not reclassified as MATCH or MISMATCH.

## 6. 58 identity conflicts

The 58 conflicts were grouped into 5 connected components from the existing exact candidate relations.

Directed MiMo-V2.6-FLASH adjudication:

```text
Components adjudicated       5
SIMILAR_VARIANT              3
IDENTITY_UNRESOLVED          2
```

Raw model responses and parsed results:

```text
identity_conflict_resolutions_mimo.csv
mimo_raw/component_*.json
```

The conflicts are not silently merged into a SAME group. Components adjudicated UNRESOLVED remain explicitly unresolved.

## 7. SAME candidates and LLM boundary

MiMo was **not** used to re-decide every exact fingerprint group. Exact fingerprint equality is the primary deterministic identity basis, consistent with the prior 4,019-group method. MiMo was limited to the 58 conflicts.

## 8. Historical intermediate results

The earlier complex outputs are retained only as audit history:

```text
HISTORICAL_INTERMEDIATE_RESULT_NOT_FOR_FORMAL_MERGE
```

They include approximate-text and prior five-state classifications and are **not** this task's formal identity input.

## 9. Production safety

```text
Production writes       0
Identity Group changes  0
Member changes          0
SAME/SIMILAR writes     0
Question/Revision/Instance changes 0
Git commit/push          0
```

Production QCore remains:

```text
Alembic 9f4a1c2d3e5b
Questions 228,506
Instances 228,506
Identity Groups 3,956
Members 8,175
SAME Evidence 4,519
SIMILAR Relations 8
```

## 10. Deliverables

```text
exact_identity_groups.csv
exact_identity_group_members.csv
exact_stem_variant_candidates.csv
no_exact_match_inventory.csv
source_evidence_pending.csv
identity_conflict_resolutions.csv
identity_conflict_resolutions_mimo.csv
identity_reconciliation_summary.json
identity_reconciliation_report.md
```

## 11. Final status

```text
FULL EXACT IDENTITY PARTITION     = COMPLETE
EXACT GROUP COVERAGE              = 21,462
EXACT STEM VARIANTS               = 3,554
NO EXACT MATCH                    = 203,432
CONFLICTS ADJUDICATED             = 5 components / 58 Questions
PRODUCTION DATA CHANGES           = 0
GIT CHANGES                       = 0
MIMO FINAL REVIEW                 = PENDING
```

The result is ready for MIMO independent read-only review; it is not a formal production identity merge.
