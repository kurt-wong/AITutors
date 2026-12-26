from types import SimpleNamespace

from fastapi.testclient import TestClient

from strict_adapter.knowledge_mapping_store import KnowledgeMappingStore, MappingValidationError
from strict_adapter.student_api import create_student_app


def _nodes(primary="kfch2:物理:primary", secondary="kfch2:物理:secondary"):
    return [
        {"node_id": primary, "role": "primary", "evidence_quote": "exact quote", "confidence": 0.9, "evidence_anchor": {"verified": True}},
        {"node_id": secondary, "role": "secondary", "parent_primary_node_id": primary, "evidence_quote": "secondary quote", "evidence_anchor": {"verified": True}},
    ]


def test_store_requires_explicit_review_and_preserves_versions(tmp_path):
    store = KnowledgeMappingStore(tmp_path / "m.sqlite3")
    v1 = "v1"
    store.put_version(question_id="q1", revision_id="r1", mapping_version=v1,
                      mappings=_nodes(), status="needs_review", input_sha256="h1")
    assert store.get("q1", "r1")["available"] is False
    accepted = store.review(question_id="q1", revision_id="r1", mapping_version=v1,
                            decision="accept", reviewed_by="reviewer")
    assert accepted["status"] == "accepted"
    v2 = "v2"
    store.put_version(question_id="q1", revision_id="r1", mapping_version=v2,
                      mappings=_nodes(secondary="kfch2:物理:other"), status="needs_review", input_sha256="h1")
    store.review(question_id="q1", revision_id="r1", mapping_version=v2,
                 decision="accept", reviewed_by="reviewer")
    assert store.get("q1", "r1")["mapping_version"] == v2
    old = store.get("q1", "r1", v1)
    assert old["mapping_version"] == v1 and old["status"] == "accepted"
    assert store.accepted_question_ids_for_node("kfch2:物理:primary") == ["q1"]


def test_store_blocks_contextual_and_duplicate_primary(tmp_path):
    store = KnowledgeMappingStore(tmp_path / "m.sqlite3")
    try:
        store.put_version(question_id="q1", revision_id="r1", mapping_version="v",
                          mappings=[{"node_id": "n", "role": "contextual", "evidence_quote": "q"}])
    except MappingValidationError as exc:
        assert "non-canonical role" in str(exc)
    else:
        raise AssertionError("contextual role was accepted")
    try:
        store.put_version(question_id="q1", revision_id="r1", mapping_version="v",
                          mappings=[
                              {"node_id": "a", "role": "primary", "evidence_quote": "q"},
                              {"node_id": "b", "role": "primary", "evidence_quote": "q"},
                          ])
    except MappingValidationError as exc:
        assert "exactly one primary" in str(exc)
    else:
        raise AssertionError("two primary nodes were accepted")


def test_student_api_formal_mapping_route(tmp_path):
    store = KnowledgeMappingStore(tmp_path / "m.sqlite3")
    store.put_version(question_id="q1", revision_id="r1", mapping_version="v1",
                      mappings=_nodes(), status="needs_review")
    store.review(question_id="q1", revision_id="r1", mapping_version="v1",
                 decision="accept", reviewed_by="reviewer")

    def reader(question_id, *, revision_id=None, include_candidates=False, mapping_version=None):
        return store.get(question_id, revision_id, mapping_version, include_candidates=include_candidates)

    one_reader = lambda qid: SimpleNamespace(published_revision=lambda: SimpleNamespace(revision_id="r1"))
    app = create_student_app(lambda *a, **k: [], one_reader=one_reader, formal_mapping_reader=reader)
    client = TestClient(app)
    response = client.get("/student/questions/q1/knowledge-mappings", params={"revision_id": "r1"})
    assert response.status_code == 200
    body = response.json()
    assert body["mapping_version"] == "v1"
    assert body["status"] == "accepted"
    assert len(body["nodes"]) == 2


def test_store_rejects_direct_accepted_and_empty_acceptance(tmp_path):
    store = KnowledgeMappingStore(tmp_path / "m.sqlite3")
    try:
        store.put_version(question_id="q1", revision_id="r1", mapping_version="v",
                          mappings=_nodes(), status="accepted")
    except MappingValidationError as exc:
        assert "invalid status" in str(exc)
    else:
        raise AssertionError("put_version accepted a terminal accepted status")
    store.put_version(question_id="q1", revision_id="r1", mapping_version="empty",
                      mappings=[], status="needs_review")
    try:
        store.review(question_id="q1", revision_id="r1", mapping_version="empty",
                     decision="accept", reviewed_by="reviewer")
    except MappingValidationError as exc:
        assert "without nodes" in str(exc)
    else:
        raise AssertionError("empty mapping version was accepted")


def test_store_rejects_unverified_evidence(tmp_path):
    store = KnowledgeMappingStore(tmp_path / "m.sqlite3")
    nodes = _nodes()
    nodes[0]["evidence_anchor"] = {"verified": False}
    store.put_version(question_id="q1", revision_id="r1", mapping_version="v",
                      mappings=nodes, status="needs_review")
    try:
        store.review(question_id="q1", revision_id="r1", mapping_version="v",
                     decision="accept", reviewed_by="reviewer")
    except MappingValidationError as exc:
        assert "verified" in str(exc)
    else:
        raise AssertionError("unverified evidence was accepted")


def test_student_api_formal_route_requires_current_published_revision(tmp_path):
    store = KnowledgeMappingStore(tmp_path / "m.sqlite3")
    store.put_version(question_id="q1", revision_id="r1", mapping_version="v1",
                      mappings=_nodes(), status="needs_review")
    store.review(question_id="q1", revision_id="r1", mapping_version="v1",
                 decision="accept", reviewed_by="reviewer")

    def reader(question_id, *, revision_id=None, include_candidates=False, mapping_version=None):
        return store.get(question_id, revision_id, mapping_version, include_candidates=include_candidates)

    one_reader = lambda qid: SimpleNamespace(published_revision=lambda: SimpleNamespace(revision_id="r1"))
    app = create_student_app(lambda *a, **k: [], one_reader=one_reader, formal_mapping_reader=reader)
    client = TestClient(app)
    assert client.get("/student/questions/q1/knowledge-mappings", params={"revision_id": "r2"}).status_code == 404
    assert client.get("/student/questions/unknown/knowledge-mappings").status_code == 404
    # Candidate flag was removed from the learner-facing route; a candidate-only version is not returned.
    store.put_version(question_id="q2", revision_id="r1", mapping_version="c",
                      mappings=_nodes(), status="needs_review")
    assert client.get("/student/questions/q2/knowledge-mappings", params={"revision_id": "r1"}).status_code == 404


def test_auto_confirm_has_no_human_review_and_projection_strips_internals(tmp_path):
    store = KnowledgeMappingStore(tmp_path / "m.sqlite3")
    store.put_version(question_id="q1", revision_id="r1", mapping_version="v",
                      mappings=_nodes(), status="needs_review")
    confirmed = store.auto_confirm(question_id="q1", revision_id="r1", mapping_version="v")
    assert confirmed["status"] == "accepted"
    assert confirmed["reviewed_by"] is None
    assert confirmed["confirmation_method"] == "rule_auto"
    projection = KnowledgeMappingStore.student_projection(confirmed)
    assert "versions" not in projection and "reviewed_by" not in projection
    assert "review_note" not in projection and "source_run_id" not in projection
    assert [n["node_id"] for n in projection["nodes"]] == ["kfch2:物理:primary", "kfch2:物理:secondary"]
