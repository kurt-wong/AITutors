# QCore Full Historical Question Identity Recognition Report

- Task: `QCORE-FULL-HISTORICAL-QUESTION-IDENTITY-RECOGNITION-01`
- Target: 220,331 Questions outside the existing formal Identity Groups
- Reference: 8,175 Questions in 3,956 existing Identity Groups
- Production writes: **0**
- Git commit/push: **none**
- Result scope: recognition only; no formal relation writes, merges or Admission changes

## 1. Input baseline

```text
Total Questions                  228,506
Existing identity members          8,175
Target Questions                 220,331
Existing Identity Groups           3,956
Existing SAME Evidence             4,519
Existing SIMILAR Relations             8
```

All 220,331 target Questions have one inventory row. Arithmetic:

```text
8,175 + 220,331 = 228,506
```

## 2. Processing pipeline

1. Read every target Question's latest Revision.
2. Compute production `canonical_question_fingerprint`.
3. Exact-fingerprint blocking against targets and existing members.
4. Exact normalized-stem blocking for SIMILAR candidates.
5. Structural flags: image, multi-image, table, chemical, assets, option-image, composite.
6. Source package presence by `source_document_id`.
7. Build exact target components and existing-group matches.
8. Build offline candidate groups; no writes.
9. Classify every target once.

No full pairwise 220k × 220k comparison was performed.

## 3. Final status

```text
SAME_CANDIDATE           13,287
SIMILAR_VARIANT           3,554
DISTINCT_QUESTION             0
NO_MATCH_FOUND          181,489
EVIDENCE_INSUFFICIENT    21,943
MODEL_DISAGREEMENT           58
TOTAL                   220,331
```

### SAME_CANDIDATE

```text
Targets matching an existing Identity Group       317
Targets matching a new target-only SAME group  12,970
```

These are exact canonical fingerprint candidates. They are not formal group members and were not written to QCore.

### Existing group extension

```text
Existing Identity Groups with target extension   177
```

### New offline SAME groups

```text
New target-only identity groups                 6,172
```

These are offline proposals only. They do not exist in production.

### SIMILAR_VARIANT

```text
3,554 targets
```

Exact normalized stem, different canonical fingerprint. They remain independent Questions.

### EVIDENCE_INSUFFICIENT

```text
21,943 targets
```

Includes structure-review and source-package-pending targets. No structured image/formula/table was visually certified in this pass.

### MODEL_DISAGREEMENT

```text
58 targets / 12 conflicting exact components
```

These are exact-fingerprint components that reach more than one existing Identity Group. They are not assigned to a proposed group.

## 4. Offline logical identity view

```text
Existing formal Identity Groups             3,956
New target-only SAME candidate groups       6,172
Estimated logical identities               10,128
```

This is an offline recognition estimate; no formal group was created or changed.

The 177 existing groups with target extension remain the same identity groups in production. New candidate groups are proposals only.

## 5. Coverage and traceability

- Every target has one inventory row.
- Every exact candidate pair has a record in `QUESTION-IDENTITY-CANDIDATE-RELATIONS.jsonl`.
- Every candidate record carries Question IDs, sources, evidence, method and review status.
- Source package presence and structural flags are retained.
- No production relation, Group, member, fingerprint, Question, Revision or Instance was modified.

## 6. Multimodal status

```text
Multimodal model calls = 0
```

No visual model was invoked in this round. Exact image asset hashes participate in `canonical_question_fingerprint`; non-exact structured candidates remain `EVIDENCE_INSUFFICIENT` and are not claimed as visually verified.

This is a documented coverage limitation, not a claim that visual recognition was performed.

## 7. Deliverables

```text
QUESTION-IDENTITY-INVENTORY.csv
QUESTION-IDENTITY-CANDIDATE-RELATIONS.jsonl
QUESTION-IDENTITY-PROCESSING-SUMMARY.json
QUESTION-IDENTITY-QUALITY-REPORT.md
QCORE-FULL-HISTORICAL-QUESTION-IDENTITY-RECOGNITION-REPORT.md
QCORE-FULL-HISTORICAL-QUESTION-IDENTITY-RECOGNITION-TEST-REPORT.md
QCORE-FULL-HISTORICAL-QUESTION-IDENTITY-RECOGNITION-GIT-REPORT.md
```

## 8. Limits

1. SAME precision/recall cannot be computed without independent labels; no metric is invented.
2. No visual model comparison was run; structured non-exact targets remain insufficient.
3. Exact fingerprint equality is not a complete semantic equivalence proof.
4. `NO_MATCH_FOUND` is not proof that a duplicate does not exist globally.
5. Existing `ACTIVE_REVIEW` relations were used as reference only, not as approved automatic reuse.
6. No admission, canonical, merge or formal relation changes were made.
7. MIMO independent review is pending.
