"""Two-stage identity regression, isolated PostgreSQL only.

This file exercises the real ``persist_mapping`` admission path.  It must only
run against ``QCORE_TEST_DATABASE_URL``; the fixture refuses production names.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select

from question_core.contracts.v1 import (
    Completeness,
    PreprocessingCandidate,
    QuestionAggregate,
    QuestionIdentity,
    QuestionInstance,
    Revision,
    canonical_question_fingerprint,
)
from question_core.persistence import QuestionCoreRepository, session_scope
from question_core.persistence.models import InstanceRow, QuestionRow, RevisionRow
from strict_adapter.ingest import persist_mapping
from tests.persistence.synthetic import (
    make_preprocessing_candidate,
    make_rich_revision,
)

PAPER_A = "identity_paper_a"
PAPER_B = "identity_paper_b"


def _candidate(key: str):
    data = make_preprocessing_candidate().model_dump(mode="json")
    data["core"]["candidate_id"] = str(uuid4())
    data["core"]["ingestion"]["candidate_idempotency_key"] = key
    candidate = PreprocessingCandidate.model_validate(data)
    return candidate


def _anchor(source: str, section: str = "第二部分", number: int = 12):
    return {
        "paper_segment_id": source,
        "section_id": f"{section}#1",
        "question_numbers": [number],
        "source_hash": "a" * 64,
    }


def _aggregate(
    *,
    qid: UUID,
    source: str,
    section: str = "第二部分",
    ordinal: int = 1,
    content=None,
    answers=None,
) -> QuestionAggregate:
    base = make_rich_revision(qid, revision_number=1)
    content = content or base.content
    answers = base.answers if answers is None else answers
    revision = Revision.create(
        question_id=qid,
        revision_id=uuid4(),
        revision_number=1,
        question_type=base.question_type,
        content=content,
        answers=answers,
        explanation_blocks=base.explanation_blocks,
        evidence=base.evidence,
        created_by="identity-test",
    )
    instance = QuestionInstance(
        instance_id=uuid4(),
        question_id=qid,
        revision_id=revision.revision_id,
        source_document_id=source,
        paper_segment_id=source,
        section=section,
        question_numbers=(12,),
        printed_number="12",
        ordinal=ordinal,
        line_start=10 + ordinal,
        line_end=20 + ordinal,
    )
    return QuestionAggregate(
        identity=QuestionIdentity(
            question_id=qid,
            identity_fingerprint="fp-identity-test",
            content_fingerprint=canonical_question_fingerprint(content),
        ),
        revisions=(revision,),
        instances=(instance,),
        state_history=(),
    )


def _mapping(candidate, source: str, number: int = 12):
    return SimpleNamespace(
        unit_id=f"unit-{number}",
        candidate=candidate,
        identity_anchor=_anchor(source, number=number),
    )


def _admission(aggregate: QuestionAggregate):
    return SimpleNamespace(
        aggregate=aggregate,
        question_id=str(aggregate.identity.question_id),
    )


def _counts(repo):
    return (
        repo.session.execute(select(func.count()).select_from(QuestionRow)).scalar_one(),
        repo.session.execute(select(func.count()).select_from(RevisionRow)).scalar_one(),
        repo.session.execute(select(func.count()).select_from(InstanceRow)).scalar_one(),
    )


def test_cross_source_same_question_reuses_question_and_adds_instance(engine, clean_db):
    qid1, qid2 = uuid4(), uuid4()
    first = _aggregate(qid=qid1, source=PAPER_A)
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        record = persist_mapping(
            repo,
            _mapping(_candidate("qk2_a" + "1" * 38), PAPER_A),
            _admission(first),
            paper_id=PAPER_A,
        )
        assert record["persist"] == "committed_new"
        assert record["question_identity"] == "created"
        assert record["occurrence_identity"] == "created"
        assert record["instance_id"]

    second = _aggregate(qid=qid2, source=PAPER_B)
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        record = persist_mapping(
            repo,
            _mapping(_candidate("qk2_b" + "1" * 38), PAPER_B),
            _admission(second),
            paper_id=PAPER_B,
        )
        assert record["persist"] == "reused_question_instance_added"
        assert record["question_identity"] == "content_fingerprint"
        assert record["occurrence_identity"] == "created"
        assert record["instance_id"]
        agg = repo.get_question_aggregate(qid1)
        assert len(agg.revisions) == 1
        assert len(agg.instances) == 2
        assert {i.source_document_id for i in agg.instances} == {PAPER_A, PAPER_B}
        assert _counts(repo) == (1, 1, 2)


def test_same_source_same_position_is_idempotent(engine, clean_db):
    qid = uuid4()
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        persist_mapping(
            repo,
            _mapping(_candidate("qk2_c" + "1" * 38), PAPER_A),
            _admission(_aggregate(qid=qid, source=PAPER_A)),
            paper_id=PAPER_A,
        )
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        record = persist_mapping(
            repo,
            _mapping(_candidate("qk2_d" + "1" * 38), PAPER_A),
            _admission(_aggregate(qid=uuid4(), source=PAPER_A)),
            paper_id=PAPER_A,
        )
        assert record["persist"] == "skipped_duplicate"
        assert record["occurrence_identity"] == "reused"
        assert _counts(repo) == (1, 1, 1)


def test_same_source_different_position_adds_instance(engine, clean_db):
    qid = uuid4()
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        persist_mapping(
            repo,
            _mapping(_candidate("qk2_e" + "1" * 38), PAPER_A),
            _admission(_aggregate(qid=qid, source=PAPER_A, ordinal=1)),
            paper_id=PAPER_A,
        )
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        record = persist_mapping(
            repo,
            _mapping(_candidate("qk2_f" + "1" * 38), PAPER_A, number=13),
            _admission(_aggregate(qid=uuid4(), source=PAPER_A, ordinal=2)),
            paper_id=PAPER_A,
        )
        assert record["persist"] == "reused_question_instance_added"
        assert _counts(repo) == (1, 1, 2)


def test_different_content_does_not_merge(engine, clean_db):
    base = _aggregate(qid=uuid4(), source=PAPER_A)
    content_data = base.revisions[0].content.model_dump(mode="json")
    # Change the first text block wherever it occurs in the synthetic content.
    for body in content_data.get("bodies", []):
        for block in body.get("stem_blocks", []):
            if block.get("kind") == "text":
                block["text"] = "changed question text"
                break
        else:
            continue
        break
    from question_core.contracts.v1 import QuestionContent

    changed = QuestionContent.model_validate(content_data)
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        persist_mapping(
            repo,
            _mapping(_candidate("qk2_g" + "1" * 38), PAPER_A),
            _admission(base),
            paper_id=PAPER_A,
        )
        other = _aggregate(qid=uuid4(), source=PAPER_B, content=changed)
        record = persist_mapping(
            repo,
            _mapping(_candidate("qk2_h" + "1" * 38), PAPER_B),
            _admission(other),
            paper_id=PAPER_B,
        )
        assert record["persist"] == "committed_new"
        assert _counts(repo) == (2, 2, 2)


def test_historical_question_without_fingerprint_can_add_second_instance(
    engine, clean_db
):
    qid = uuid4()
    first = _aggregate(qid=qid, source=PAPER_A)
    # Simulate a historical qk2 row from before the fingerprint column existed.
    first = QuestionAggregate(
        identity=QuestionIdentity(
            question_id=qid,
            identity_fingerprint="fp-legacy-qk2",
            content_fingerprint=None,
        ),
        revisions=first.revisions,
        instances=first.instances,
        state_history=first.state_history,
    )
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        persist_mapping(
            repo,
            _mapping(_candidate("qk2_k" + "1" * 38), PAPER_A),
            _admission(first),
            paper_id=PAPER_A,
        )
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        second = _aggregate(qid=uuid4(), source=PAPER_B)
        record = persist_mapping(
            repo,
            _mapping(_candidate("qk2_l" + "1" * 38), PAPER_B),
            _admission(second),
            paper_id=PAPER_B,
        )
        assert record["question_identity"] == "legacy_content_hash"
        assert record["persist"] == "reused_question_instance_added"
        assert _counts(repo) == (1, 1, 2)


def test_answer_updates_do_not_change_question_identity(engine, clean_db):
    qid = uuid4()
    first = _aggregate(qid=qid, source=PAPER_A)
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        persist_mapping(
            repo,
            _mapping(_candidate("qk2_i" + "1" * 38), PAPER_A),
            _admission(first),
            paper_id=PAPER_A,
        )
    # Same body, fewer answers -> same Question, new Revision, no Instance.
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        changed = _aggregate(
            qid=uuid4(),
            source=PAPER_A,
            answers=first.revisions[0].answers[:1],
        )
        record = persist_mapping(
            repo,
            _mapping(_candidate("qk2_j" + "1" * 38), PAPER_A),
            _admission(changed),
            paper_id=PAPER_A,
        )
        assert record["question_identity"] == "content_fingerprint"
        assert record["persist"] == "revision_added"
        assert record["occurrence_identity"] == "reused"
        assert _counts(repo) == (1, 2, 1)


def test_concurrent_occurrence_insert_returns_existing_slot(engine, clean_db):
    qid = uuid4()
    aggregate = _aggregate(qid=qid, source=PAPER_A)
    aggregate = QuestionAggregate(
        identity=aggregate.identity,
        revisions=aggregate.revisions,
        instances=(),
        state_history=aggregate.state_history,
    )
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        repo.save_candidate_with_question(
            _candidate("qk2_m" + "1" * 38), aggregate
        )
        instance = QuestionInstance(
            question_id=qid,
            revision_id=aggregate.revisions[0].revision_id,
            source_document_id=PAPER_A,
            paper_segment_id=PAPER_A,
            section="第二部分",
            question_numbers=(12,),
            printed_number="12",
            ordinal=1,
            occurrence_fingerprint="of1_" + "a" * 64,
        )
        first = repo.ensure_instance(instance)
        assert first is True
        second = repo.ensure_instance(
            QuestionInstance(
                question_id=instance.question_id,
                revision_id=instance.revision_id,
                source_document_id=instance.source_document_id,
                paper_segment_id=instance.paper_segment_id,
                section=instance.section,
                question_numbers=instance.question_numbers,
                printed_number=instance.printed_number,
                ordinal=instance.ordinal,
                occurrence_fingerprint=instance.occurrence_fingerprint,
            )
        )
        # The conflict resolves to the existing slot, so the boolean is True
        # and no second row is inserted.
        assert second is True
        assert _counts(repo) == (1, 1, 1)


def test_real_concurrent_question_creation_recovers_winner(engine, clean_db):
    qid_a, qid_b = uuid4(), uuid4()
    first = _aggregate(qid=qid_a, source=PAPER_A)
    second = _aggregate(qid=qid_b, source=PAPER_B)

    def run(aggregate, source, key):
        with session_scope(engine) as session:
            repo = QuestionCoreRepository(session)
            return persist_mapping(
                repo,
                _mapping(_candidate(key), source),
                _admission(aggregate),
                paper_id=source,
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        records = list(pool.map(
            lambda args: run(*args),
            [
                (first, PAPER_A, "qk2_n" + "1" * 38),
                (second, PAPER_B, "qk2_o" + "1" * 38),
            ],
        ))

    question_ids = {record["question_id"] for record in records if "question_id" in record}
    assert len(question_ids) == 1
    with session_scope(engine) as session:
        repo = QuestionCoreRepository(session)
        assert _counts(repo) == (1, 1, 2)
