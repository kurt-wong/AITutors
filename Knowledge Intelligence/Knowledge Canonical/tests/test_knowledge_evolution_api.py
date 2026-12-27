"""Minimal runtime read API is bounded and never exposes unpublished content."""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from knowledge_canonical.api import create_app
from knowledge_canonical.evolution import KnowledgeEvolutionStore


def test_read_api_returns_baseline_and_candidate_views(tmp_path: Path) -> None:
    evolution = KnowledgeEvolutionStore(root=tmp_path / "evolution")
    event = evolution.create_node_candidate(
        canonical_name="API 候选节点",
        subject="化学",
        local_key="api-candidate",
        source={"material_id": "lm-api"},
        actor="test-ingest",
    )
    client = TestClient(create_app(evolution=evolution))
    node = event["node"]["node_id"]
    assert client.get("/health").status_code == 200
    response = client.get(f"/knowledge/v1/nodes/{node}")
    assert response.status_code == 200
    assert response.json()["status"] == "candidate"
    assert client.get("/knowledge/v1/nodes/kfch:missing").status_code == 404
    events = client.get("/knowledge/v1/evolution/events").json()["events"]
    assert events and events[0]["op"] == "node_created"
    assert client.get("/knowledge/v1/evolution/stats").status_code == 200
    contents = client.get(f"/knowledge/v1/nodes/{node}/contents")
    assert contents.status_code == 200
    mapping = client.get("/knowledge/v1/question-mappings/q-1/rev-1").json()
    assert mapping["candidates"] == []


def test_read_api_exposes_no_write_operation_and_handles_missing_nodes(tmp_path: Path) -> None:
    evolution = KnowledgeEvolutionStore(root=tmp_path / "evolution")
    event = evolution.create_node_candidate(
        canonical_name="API 只读节点",
        subject="化学",
        local_key="api-readonly",
        source={"material_id": "lm-api"},
        actor="test-ingest",
    )
    client = TestClient(create_app(evolution=evolution))
    node = event["node"]["node_id"]
    # Writes are service-layer only; the HTTP surface does not accept them.
    posted = client.post(f"/knowledge/v1/nodes/{node}", json={"canonical_name": "x"})
    assert posted.status_code == 405
    assert client.get("/knowledge/v1/nodes/kfch:missing/contents").status_code == 404
    later = client.get(
        "/knowledge/v1/evolution/events", params={"after_seq": event["seq"]}
    ).json()["events"]
    assert later == []
    assert client.get("/knowledge/v1/nodes/" + node + "/contents", params={"tier": "fact"}).json()[
        "contents"
    ] == []
