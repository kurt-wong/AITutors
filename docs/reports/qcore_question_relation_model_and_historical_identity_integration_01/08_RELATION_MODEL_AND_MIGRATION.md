# Relation Model and Migration

## Model

- `qcore_question_identity_groups`: logical SAME identity group, canonical Question, normalization version and review status.
- `qcore_question_identity_group_members`: Question membership, unique per `(normalization_version, question_id)`.
- `qcore_question_identity_same_evidence`: one row per undirected SAME pair with audit evidence.
- `qcore_question_relations`: SIMILAR relations with dimensions and evidence; canonical ordered endpoints.

## Migration

Migration `9f4a1c2d3e5b_question_identity_relations.py`, down_revision `8d3e5f6a7b21`.
It adds tables, foreign keys, unique constraints and indexes. It does not alter Question, Revision or Instance rows.

## Validation

- Final groups: 3956
- Final members: 8175
- Fingerprint-conflicting groups: 0
- SIMILAR-inside-SAME conflicts: 0
- Cross-group overlap Questions: 126
- Instances in identity groups: 8175
- Distinct papers: 1547
