# Baseline and Existing Architecture

## Live baseline

```text
Root HEAD (observed)    b03382b51
Alembic before task     8d3e5f6a7b21
Questions               228,506
Revisions               246,164
Instances               228,506
Published               228,492
Unpublished                  14
```

## Existing QCore architecture

- `qcore_questions`: logical Question facts.
- `qcore_revisions`: immutable revision content.
- `qcore_question_instances`: source-paper occurrences.
- `content_fingerprint` / `occurrence_fingerprint`: already added by migration `8d3e5f6a7b21`.
- `qcore_candidates`, `qcore_evidence_*`, asset/material refs: provenance and audit support.
- No formal SAME identity group or similarity relation table existed.
- Student API exposed list/detail/published-bundle; no identity endpoint.
- DeepTutor consumes QCore through Student API; no direct PostgreSQL path changed.

## Reuse decision

The new model adds relation tables only and keeps Question, Revision and Instance as the authoritative facts. No parallel question store and no physical merge.

## Audit input

```text
R1  03/04/06 candidate and pairwise audit
R2  06/07 recovered reclassification
R2  02/03 original-source and manifest recovery
```

The final groups are derived from actual SAME pairs, not from copying 4,019 candidate groups.
