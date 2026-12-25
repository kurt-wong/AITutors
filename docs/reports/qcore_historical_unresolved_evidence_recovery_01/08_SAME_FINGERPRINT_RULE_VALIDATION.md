# SAME_QUESTION Fingerprint Rule Validation

## Rule

Production fingerprint implementation:
`Question Core/question_core/contracts/v1/question_identity.py`
`canonical_question_fingerprint()`.

It canonicalizes question content bodies, options, materials, structural
parent/child fields and image asset content hashes, while excluding source
document IDs, segment IDs, printed numbers, line numbers, source labels,
answers and explanation blocks.

## Sample

- First-round SAME groups: 3036
- Deterministic sample groups: 372 (304 systematic 10% plus 68 targeted image/table/formula/chem groups)
- Sample Questions checked: 778
- Fingerprint mismatches within sampled groups: 0

Sampled content signals:

- image: 109
- math: 0
- table: 62
- chem: 0
- assets: 111
- options: 147

## Finding

No sampled SAME group has a differing canonical fingerprint. The enriched sample
includes image, table, asset and option-bearing questions; no MathBlock/ChemicalBlock-typed
records were observed in this sample, so formula/chemical rendering remains covered by the
rule review rather than visual comparison. The production fingerprint includes those
block types and asset hashes where present.

This is a rule/logic and sample validation, not a claim that every original
PDF was visually compared for all 3,036 groups. Source-package presence and
the canonical fingerprint remain the binding evidence for first-round SAME.

## Exceptions

- none in sample

