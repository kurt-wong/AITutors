# Minimal Architecture Extension Proposal

Status: design only, not implemented.

## Why existing structure is insufficient

QCore can store Question, Occurrence, Revision and publication facts, but it has no durable relation between two **distinct** Questions. Reusing a Question is identity; a Similar Question is a relationship and must not change either Question ID.

## Proposed minimal table

```text
qcore_question_relations
  relation_id            UUID primary key
  question_a_id          UUID not null -> qcore_questions
  question_b_id          UUID not null -> qcore_questions
  relation_type          text not null  -- SIMILAR_TO
  relation_dimensions    jsonb not null -- array, not a single score
  evidence_refs          jsonb not null
  evidence_summary       text
  confidence             numeric / enum
  source                 text
  created_by             text
  created_at             timestamptz
  relation_version       text
  review_status          text
```

Required constraints and behavior:

1. canonical pair ordering (`least` / `greatest` UUID) with a unique pair key;
2. no A→B and B→A duplication;
3. multiple dimensions in JSONB;
4. relation status independent of Question publication and Admission;
5. no transitive closure;
6. no KnowledgeNode-only relation;
7. relation creation and review are separate from identity;
8. relation rows can be rebuilt from evidence and relation_version.

## Consumption boundary

A future Student API read-only relation endpoint may expose relations; DeepTutor must continue consuming the Student API and must not query QCore PostgreSQL directly.

## Not in this task

- no table creation;
- no migration;
- no production code change;
- no Student API change;
- no DeepTutor change.
