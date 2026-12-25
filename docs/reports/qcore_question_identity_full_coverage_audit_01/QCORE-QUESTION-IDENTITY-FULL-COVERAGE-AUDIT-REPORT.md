# QCORE Question Identity Full Coverage Audit Report

- Task: `QCORE-QUESTION-IDENTITY-FULL-COVERAGE-AUDIT-01`
- Scope: all 228,506 production Questions
- Mode: read-only (`SELECT` only)
- Production writes: **0**
- Git commit/push: **none**
- All outputs: `AUDIT_ONLY`

## 1. Production baseline

```text
Questions          228,506
Revisions          246,164
Instances          228,506
Published          228,492
Unpublished             14
Alembic            9f4a1c2d3e5b
```

Existing formal relations:

```text
Identity Groups      3,956
Group Members        8,175
SAME Evidence        4,519
SIMILAR Relations        8
```

## 2. Full coverage arithmetic

```text
Total Questions                 228,506
In an Identity Group              8,175
Not in an Identity Group        220,331
Sum                             228,506  (closed)
```

Unique Question coverage:

```text
Identity-grouped Questions        8,175
Ungrouped Questions             220,331
```

The 8,175 grouped Questions include the historical candidate set. The other 220,331 were audited as the full-coverage remainder.

## 3. Existing relation consistency

```text
Group members with duplicate membership      0
Empty identity groups                        0
Orphan group members                         0
SAME endpoint group mismatches               0
SIMILAR endpoints inside one SAME group      0
```

The existing 3,956 groups / 8,175 members / 4,519 SAME evidence / 8 SIMILAR relations were not modified.

## 4. New candidate discovery outside formal groups

Every Question latest Revision was parsed with the production canonical fingerprint logic.

```text
Canonical fingerprints available         228,506
Exact-fingerprint candidate pairs          9,350
Exact-fingerprint candidate groups         6,318
Questions in exact candidates             13,548
Same-stem SIMILAR candidate pairs          4,003
Questions in similar candidates            4,151
```

Candidate counts are pair/group counts, not additive Question counts. A Question may appear in both exact and similar candidate evidence.

No candidate is written to production; all are `AUDIT_ONLY`.

## 5. Ungrouped Question classification

```text
NO_MATCH_FOUND             181,489
POSSIBLE_SAME               13,245
STRUCTURE_REVIEW            21,768
SIMILAR_CANDIDATE            3,654
SOURCE_EVIDENCE_PENDING         175
TOTAL                       220,331
```

`NO_MATCH_FOUND` means no exact fingerprint or exact-stem match in this pass; it does not prove the Question never appeared elsewhere.

`POSSIBLE_SAME` is a candidate only. It is not a formal identity membership and was not written to QCore.

## 6. Structured content coverage

Ungrouped structured signals:

```text
image-bearing                  19,156
multi-image                       831
table                           5,242
asset-bearing                  19,943
option-image                     186
composite                         12
```

These were scanned with QuestionContent block types. Image assets are represented by content hashes where available; missing assets remain evidence-pending, not SAME.

## 7. Evidence status

```text
Source package found for ungrouped Questions   220,156
Source package missing                              175
```

The 175 source-pending Questions are classified `SOURCE_EVIDENCE_PENDING`; they are not promoted to SAME.

## 8. Sampling

A stratified audit sample is in:

```text
QCORE-QUESTION-IDENTITY-SAMPLING.csv
```

It covers existing identity groups, possible SAME candidates, SIMILAR candidates, structure review, and source-pending records. Sampling verifies traceability fields, not a claim of full visual review.

## 9. New-Question ingestion reuse readiness

See:

```text
QCORE-QUESTION-INGESTION-REUSE-READINESS.md
```

Summary:

- Existing Admission still performs fingerprint/source-anchor identity resolution.
- It does not yet query the formal identity group / SAME evidence tables.
- It can still create a new Question and add an Instance through the existing path.
- Formal group reuse and canonical selection are **not** safe to automate yet.
- This task did not modify Admission or implement automatic reuse.

## 10. Deliverables

```text
QCORE-QUESTION-IDENTITY-FULL-COVERAGE-AUDIT-REPORT.md
QCORE-QUESTION-IDENTITY-UNRESOLVED-INVENTORY.csv
QCORE-QUESTION-IDENTITY-CANDIDATE-EVIDENCE.jsonl
QCORE-QUESTION-IDENTITY-SAMPLING.csv
QCORE-QUESTION-INGESTION-REUSE-READINESS.md
QCORE-QUESTION-IDENTITY-FULL-COVERAGE-TEST-REPORT.md
QCORE-QUESTION-IDENTITY-FULL-COVERAGE-GIT-REPORT.md
QCORE-QUESTION-IDENTITY-FULL-COVERAGE-AUDIT.json
```

## 11. Limitations

1. Candidate discovery uses exact canonical fingerprint and exact normalized stem; it is not an exhaustive semantic/visual comparison of 228,506 Questions.
2. 21,768 structured ungrouped Questions remain `STRUCTURE_REVIEW`; they require visual/formula-table verification before SAME decisions.
3. `NO_MATCH_FOUND` is not proof of no relation.
4. 175 Questions have source-package evidence pending.
5. No production write, migration, physical merge, fingerprint backfill or relation update was performed.
6. MIMO independent review is pending.
