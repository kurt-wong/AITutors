"""QCore Student API knowledge-node question lookup contract."""
from __future__ import annotations

import json

from fastapi.testclient import TestClient

from strict_adapter.student_api import create_student_app
from strict_adapter.student_api_server import make_knowledge_question_finder


def test_knowledge_finder_reads_derived_mapping(tmp_path):
    mapping = tmp_path / "knowledge.jsonl"
    mapping.write_text(
        json.dumps({
            "question_id": "q-1",
            "mappings": [{"node_id": "kfch:测试:1", "role": "primary"}],
        })
        + "\n"
        + json.dumps({
            "question_id": "q-2",
            "mappings": [{"node_id": "kfch:测试:1", "role": "secondary"}],
        })
        + "\n",
        encoding="utf-8",
    )
    finder = make_knowledge_question_finder(str(mapping))
    assert finder("kfch:测试:1") == ["q-1", "q-2"]
    assert finder("kfch:测试:unknown") == []


def test_knowledge_question_endpoint_is_bounded():
    app = create_student_app(
        reader=lambda limit, offset: [],
        one_reader=lambda question_id: None,
        knowledge_question_finder=lambda node_id: ["q-1", "q-2"],
    )
    client = TestClient(app)
    response = client.get("/student/knowledge/kfch:test:1/questions?limit=1")
    assert response.status_code == 200
    body = response.json()
    assert body["node_id"] == "kfch:test:1"
    # The two mapped IDs are not published/readable aggregates, so neither
    # total nor questions may count them.
    assert body["total"] == 0
    assert body["count"] == 0
    assert body["questions"] == []
