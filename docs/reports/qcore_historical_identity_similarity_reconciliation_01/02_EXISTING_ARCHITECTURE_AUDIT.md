# Existing QCore Architecture Audit

Read-only audit of production QCore at `qcore_six_subject_accept_01`.

## 1. Question / Instance / Revision

- `qcore_questions` stores logical Question identity.
- `qcore_question_instances` stores source appearances; one Question may have multiple Instances.
- `qcore_revisions` stores immutable content/revision facts.
- Historical `content_fingerprint` and `occurrence_fingerprint` are currently NULL for all 228,506 historical Questions/Instances. The new identity mechanism is live for future writes but has not backfilled historical rows.

## 2. Existing relation capability

No production table named `qcore_question_relations`, `question_similarity`, or equivalent exists.

No existing `SIMILAR_TO` table, pair uniqueness constraint, multi-dimensional relation record, or relation evidence store was found.

`knowledge_mappings` are teaching-content mappings exposed through the Student API's `knowledge_reader` hook. A shared KnowledgeNode is only a teaching tag, not a question-identity or similarity proof.

## 3. Admission / identity chain

Actual path:

```text
Manifest
  -> Strict Adapter mapping
  -> Admission (content fingerprint + occurrence fingerprint)
  -> Repository (Question lookup / Revision / Instance)
  -> Candidate audit
  -> Student API read
```

The new identity path is already production-active. This audit must not modify it.

## 4. Student API boundary

Existing routes include:

```text
GET /student/questions
GET /student/questions/{question_id}
GET /student/questions/{question_id}/published-bundle
```

No similarity/relation endpoint exists. DeepTutor consumes QCore through the Student API proxy; it does not query QCore PostgreSQL directly as the supported path.

## 5. Minimal extension proposal

A future, separately authorized implementation should add one normalized relation table rather than another question store:

```text
qcore_question_relations
  relation_id
  question_a_id
  question_b_id
  relation_type              -- SIMILAR_TO (SAME is identity, not this table)
  relation_dimensions        -- JSONB array: CONDITION_VARIANT, OPTION_VARIANT, ...
  evidence_refs              -- JSONB
  evidence_summary
  confidence
  source
  created_by
  created_at
  relation_version
  review_status
  unique (least(question_a_id, question_b_id),
          greatest(question_a_id, question_b_id),
          relation_version)
```

Rules:

- enforce canonical A/B ordering and one symmetric pair;
- no automatic transitivity;
- no identity or publication mutation;
- no automatic Admission trigger;
- no KnowledgeNode-only derivation;
- Student API may later expose a read-only relation view;
- relation store must be rebuildable from evidence.

This is a design conclusion only. No table, migration, API or production code was created in this task.

## 6. Historical candidate generator audit

The candidate CSV says the candidate basis is identical revision `content_hash` across more than one `source_document_id`. The original generator script was not preserved in the repository, so the exact normalization implementation cannot be independently replayed; the generated CSV and current candidate evidence were audited instead.

Observed defects and limits:

- 4,019 groups contain 8,301 member rows but only 8,175 unique Questions; 126 Question appearances are shared across groups.
- Group sizes are 2 (3,792 groups), 3 (192), 4 (34), 5 (1); total pairwise comparisons = 4,582.
- Candidate grouping is exact content-hash based, so it cannot find near variants; similarity is audited separately.
- Exact hash does not prove source images were compared; this audit requires source PDF/manifest/MD presence for SAME.
- Candidate groups are not a merge decision and are not disjoint.
- No candidate algorithm defect was repaired in this task; this is an audit finding for a future generator revision.

