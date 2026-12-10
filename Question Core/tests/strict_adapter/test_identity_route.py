"""Read-only contract test for the optional Student API identity route."""
from __future__ import annotations

from fastapi.testclient import TestClient

from strict_adapter.student_api import create_student_app


def _view(question_id):
    return {
        "identity_group_id": "g1",
        "canonical_question_id": question_id,
        "question_count": 1,
        "occurrence_count": 1,
        "paper_count": 1,
        "members": [{"question_id": question_id}],
        "instances": [],
        "similar_relations": [],
    }


def test_identity_route_returns_group_and_stats():
    app = create_student_app(lambda: [], identity_reader=_view)
    client = TestClient(app)
    response = client.get("/student/questions/q1/identity")
    assert response.status_code == 200
    body = response.json()
    assert body["identity_group_id"] == "g1"
    assert body["question_count"] == 1
    assert body["paper_count"] == 1


def test_identity_route_is_optional_and_fails_closed():
    app = create_student_app(lambda: [])
    client = TestClient(app)
    response = client.get("/student/questions/q1/identity")
    assert response.status_code == 503
