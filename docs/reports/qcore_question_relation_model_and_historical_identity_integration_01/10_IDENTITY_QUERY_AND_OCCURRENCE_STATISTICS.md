# Identity Query and Occurrence Statistics

## Service

`strict_adapter/question_identity_query.py`

`identity_view(session, question_id)` returns:

- identity group id and status;
- canonical Question;
- all member Questions;
- all member Question Instances;
- paper count (distinct `source_document_id`);
- occurrence count (Instance count);
- year distribution when a 20xx year is present in the source document name;
- exam-type distribution for recognized terms (月考/期中/期末/联考/统练/模拟/高考/中考);
- SIMILAR relations for group members.

## Student API

Added optional route:

```text
GET /student/questions/{question_id}/identity
```

It is backed by the QCore relation tables. If no identity reader is configured it returns 503 (fail closed); unknown Question returns 404. Existing list/detail/published routes are unchanged.

Verified production response:

```text
HTTP 200
identity_group_id 0e312df5-83e7-5544-98f7-8e3eb76e5c48
question_count 2
occurrence_count 2
paper_count 2
```

## Statistics rules

```text
question_count   = distinct Questions in the identity group
occurrence_count = Question Instances in the group
paper_count      = distinct source_document_id
```

`paper_count` is deliberately separate from `occurrence_count`; duplicate Instances from the same paper do not increase paper_count. Year/exam fields are returned only when present in source metadata; missing metadata is empty, not guessed.

## Boundary

DeepTutor remains a Student API consumer. No direct DeepTutor PostgreSQL path and no copied identity database were introduced.
