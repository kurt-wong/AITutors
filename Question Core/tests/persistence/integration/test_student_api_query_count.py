"""SEC-05: list pagination must not issue per-question queries for the whole DB."""
from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy import event

from question_core.persistence import QuestionCoreRepository, session_scope
from strict_adapter.student_api_server import make_readers

from tests.persistence.synthetic import make_identity, make_instance, make_rich_revision

pytestmark = pytest.mark.pg


def _save(engine, index: int) -> None:
    qid = uuid4()
    revision = make_rich_revision(qid, revision_number=1, revision_id=uuid4())
    from question_core.contracts.v1 import QuestionAggregate

    agg = QuestionAggregate(
        identity=make_identity(qid),
        revisions=(revision,),
        instances=(make_instance(qid, revision.revision_id, instance_id=uuid4()),),
        state_history=(),
    )
    with session_scope(engine) as session:
        QuestionCoreRepository(session).save_question_aggregate(agg)


def _count(engine, action) -> int:
    counter = {"n": 0}

    def before(*args, **kwargs):
        counter["n"] += 1

    event.listen(engine, "before_cursor_execute", before)
    try:
        action()
    finally:
        event.remove(engine, "before_cursor_execute", before)
    return counter["n"]


def test_list_query_count_is_independent_of_total_rows(engine, clean_db) -> None:
    _save(engine, 0)
    _save(engine, 1)
    reader, _ = make_readers(engine)

    before = _count(engine, lambda: reader(limit=2, offset=0))
    for i in range(2, 9):
        _save(engine, i)
    after = _count(engine, lambda: reader(limit=2, offset=0))
    assert after == before
