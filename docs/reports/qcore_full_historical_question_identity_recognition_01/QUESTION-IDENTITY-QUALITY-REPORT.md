# Question Identity Quality Report

## 1. Coverage

```text
Target Questions in inventory   220,331
Unique inventory Question IDs   220,331
Duplicate inventory IDs               0
Missing target Questions               0
Each target exactly one status     YES
```

## 2. Status distribution

```text
SAME_CANDIDATE           13,287
SIMILAR_VARIANT           3,554
DISTINCT_QUESTION             0
NO_MATCH_FOUND          181,489
EVIDENCE_INSUFFICIENT    21,943
MODEL_DISAGREEMENT           58
```

Arithmetic:

```text
13,287 + 3,554 + 0 + 181,489 + 21,943 + 58 = 220,331
```

## 3. Deterministic matching

```text
Exact fingerprint → existing group       317 targets
Exact fingerprint → new target group  12,970 targets
Normalized stem → SIMILAR               3,554 targets
Conflict / multiple groups                  58 targets
No candidate                           203,432 targets
```

## 4. Group consistency

```text
New target candidate groups       6,172
Existing groups extended            177
Exact components with conflicts       12
Model disagreement targets             58
```

The 12 conflicting components are not forced into a group.

## 5. Independent validation labels

No independent human-labeled validation set was available for 220,331 targets. Therefore:

```text
SAME precision                 NOT_COMPUTED_NO_INDEPENDENT_LABELS
SAME false-positive rate       NOT_COMPUTED_NO_INDEPENDENT_LABELS
SIMILAR error rate             NOT_COMPUTED_NO_INDEPENDENT_LABELS
Recall                         NOT_COMPUTED_NO_INDEPENDENT_LABELS
```

The prior 4,519 SAME evidence pairs are an existing accepted baseline, not an independent test set. No precision number is fabricated.

## 6. Existing reference consistency

The existing formal relation baseline remains:

```text
3,956 groups / 8,175 members / 4,519 SAME / 8 SIMILAR
```

No formal relation row was modified.

## 7. Structural coverage

The target inventory carries structure flags. Non-exact structured Questions were assigned `EVIDENCE_INSUFFICIENT`, not SAME or DISTINCT.

```text
Multimodal model calls = 0
```

No visual comparison claim is made. Exact image asset content hashes are included in the canonical fingerprint where present; this is not equivalent to visual model review.

## 8. Main risks

1. Exact fingerprint can still miss semantic variants not represented in the serialized structure.
2. No independent labels means precision/recall remain unknown.
3. Visual/formula/table differences outside fingerprint representation are unresolved.
4. New target-only groups are offline proposals and must not be treated as formal identity.
5. Existing groups with target extension are proposals; production groups are unchanged.

## 9. Result

**FULL HISTORICAL QUESTION IDENTITY RECOGNITION COMPLETE — RESULTS READY FOR OWNER DECISION.**

The result is a recognition result, not a production merge or admission change.
