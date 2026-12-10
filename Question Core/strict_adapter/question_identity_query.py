"""Read-only unified Question identity and occurrence statistics."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID
import re

from sqlalchemy import text
from sqlalchemy.orm import Session

VERSION = "historical-same-v1"


def _uuid(value: str | UUID) -> UUID:
    return value if isinstance(value, UUID) else UUID(str(value))


def identity_view(session: Session, question_id: str | UUID) -> dict[str, Any] | None:
    qid = _uuid(question_id)
    group = session.execute(
        text(
            """select g.identity_group_id::text, g.canonical_question_id::text,
                      g.normalization_version, g.status
               from qcore_question_identity_groups g
               join qcore_question_identity_group_members m
                 on m.identity_group_id = g.identity_group_id
               where m.question_id = :qid and g.normalization_version = :version
               limit 1"""
        ),
        {"qid": qid, "version": VERSION},
    ).mappings().first()
    if group is None:
        return None
    members = session.execute(
        text(
            """select m.question_id::text, m.is_canonical, m.membership_source,
                      m.evidence_ref, m.status
               from qcore_question_identity_group_members m
               where m.identity_group_id = :gid and m.normalization_version = :version
               order by m.is_canonical desc, m.question_id"""
        ),
        {"gid": group["identity_group_id"], "version": VERSION},
    ).mappings().all()
    member_ids = [m["question_id"] for m in members]
    instances = session.execute(
        text(
            """select i.question_id::text, i.instance_id::text, i.source_document_id,
                      i.payload->>'paper_segment_id' as segment,
                      i.section, i.printed_number, i.ordinal
               from qcore_question_instances i
               where i.question_id = ANY(CAST(:qids AS uuid[]))
               order by i.source_document_id, i.ordinal, i.question_id"""
        ),
        {"qids": member_ids},
    ).mappings().all()
    similar = session.execute(
        text(
            """select r.question_a_id::text, r.question_b_id::text,
                      r.relation_type, r.relation_dimensions,
                      r.evidence_refs, r.status
               from qcore_question_relations r
               where (r.question_a_id = ANY(CAST(:qids AS uuid[]))
                      or r.question_b_id = ANY(CAST(:qids AS uuid[])))
                 and r.normalization_version = :version
               order by r.question_a_id, r.question_b_id"""
        ),
        {"qids": member_ids, "version": VERSION},
    ).mappings().all()
    years: dict[str, int] = {}
    exam_types: dict[str, int] = {}
    paper_ids = set()
    for i in instances:
        doc = i["source_document_id"] or ""
        paper_ids.add(doc)
        y = re.search(r"(20\d{2})", doc)
        if y:
            years[y.group(1)] = years.get(y.group(1), 0) + 1
        t = re.search(r"(月考|期中|期末|联考|统练|模拟|高考|中考)", doc)
        if t:
            exam_types[t.group(1)] = exam_types.get(t.group(1), 0) + 1
    return {
        "identity_group_id": group["identity_group_id"],
        "canonical_question_id": group["canonical_question_id"],
        "normalization_version": group["normalization_version"],
        "group_status": group["status"],
        "question_count": len(members),
        "occurrence_count": len(instances),
        "paper_count": len(paper_ids),
        "year_distribution": dict(sorted(years.items())),
        "exam_type_distribution": dict(sorted(exam_types.items())),
        "members": [dict(m) for m in members],
        "instances": [dict(i) for i in instances],
        "similar_relations": [
            {
                **dict(r),
                "relation_dimensions": list(r["relation_dimensions"] or []),
            }
            for r in similar
        ],
        "as_of": datetime.now(timezone.utc).isoformat(),
    }
