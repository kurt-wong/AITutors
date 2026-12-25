# Final Identity Quality Report

## Coverage

```text
Total Questions            228,506
Unique final rows          228,506
Five-state sum             228,506
```

## Final states

```text
SAME_QUESTION          21,462
SIMILAR_VARIANT        77,654
DISTINCT_QUESTION     117,654
IDENTITY_UNRESOLVED    11,678
IDENTITY_CONFLICT          58
```

## Search methods actually executed

```text
canonical_fingerprint       EXECUTED
normalized_stem             EXECUTED
approx_text                 EXECUTED (character 3-gram Jaccard >= 0.90)
semantic / embedding        NOT EXECUTED
asset_visual / multimodal   NOT EXECUTED
visual model calls          0
```

## Validation status

```text
SAME precision              NOT_COMPUTED_NO_INDEPENDENT_LABELS
SAME false-positive rate    NOT_COMPUTED_NO_INDEPENDENT_LABELS
SIMILAR error rate          NOT_COMPUTED_NO_INDEPENDENT_LABELS
Recall                      NOT_COMPUTED_NO_INDEPENDENT_LABELS
```

No independent human-labeled validation set exists. No precision/recall number was invented.

## DISTINCT

`DISTINCT_QUESTION = 117,654` is a **classical-method** result:

- exact fingerprint, normalized stem and approximate char-n-gram searches were executed;
- no candidate was found;
- source package was present;
- no structure flag required visual review.

It is not a full visual exclusion. The limitation is explicit in the report and search coverage.

## UNRESOLVED

`IDENTITY_UNRESOLVED = 11,678`:

- 11,598 structured/image/formula/table/composite records;
- 175 source-package-pending records;
- 95 overlap both conditions.

Visual/structure review was not executed. These remain unresolved for that reason, not because search was skipped entirely.

## Conflicts

`IDENTITY_CONFLICT = 58`; no conflict was silently resolved.

## Production safety

Production QCore was read-only; no relation, Question, Revision or Instance was changed.
