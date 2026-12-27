"""Safe persistence: explicit root, serialized writers, journal integrity/recovery."""
from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from knowledge_canonical.evolution import (
    EVOLUTION_ROOT_ENV,
    KnowledgeEvolutionError,
    KnowledgeEvolutionStore,
)
from knowledge_canonical.query import CanonicalStore

BASELINE = "kfch2:化学:3a74542918c0b4d8"


def _source() -> dict:
    return {
        "material_id": "lm-persistence-test",
        "unit_id": "unit-001",
        "page": 1,
        "line_id": "p01-l001",
        "sha256": "c" * 64,
    }


def _new_store(root: Path) -> KnowledgeEvolutionStore:
    return KnowledgeEvolutionStore(canonical=CanonicalStore(), root=root)


def _create(store: KnowledgeEvolutionStore, local_key: str = "persist-key") -> dict:
    return store.create_node_candidate(
        canonical_name="持久化候选",
        subject="化学",
        local_key=local_key,
        source=_source(),
        actor="test-ingest",
    )


def _events_path(root: Path) -> Path:
    return root / "events.jsonl"


def test_explicit_root_is_required_and_env_is_supported(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv(EVOLUTION_ROOT_ENV, raising=False)
    with pytest.raises(KnowledgeEvolutionError, match="not configured"):
        KnowledgeEvolutionStore(canonical=CanonicalStore(), root=None)
    monkeypatch.setenv(EVOLUTION_ROOT_ENV, str(tmp_path / "env-evolution"))
    writer = KnowledgeEvolutionStore(canonical=CanonicalStore())
    reader = KnowledgeEvolutionStore(canonical=CanonicalStore())
    created = _create(writer)
    assert writer.root == (tmp_path / "env-evolution").resolve() or writer.root == tmp_path / "env-evolution"
    assert [e["event_id"] for e in reader.list_events()] == [created["event_id"]]
    assert reader.get_node(created["node"]["node_id"]) is not None


def test_evolution_root_inside_source_module_is_rejected(tmp_path: Path) -> None:
    canonical = CanonicalStore()
    with pytest.raises(KnowledgeEvolutionError, match="source directory"):
        KnowledgeEvolutionStore(canonical=canonical, root=canonical.root)
    with pytest.raises(KnowledgeEvolutionError, match="source directory"):
        KnowledgeEvolutionStore(canonical=canonical, root=canonical.root / "evolution")
    allowed = KnowledgeEvolutionStore(canonical=canonical, root=tmp_path / "dedicated-evolution")
    assert allowed.root == tmp_path / "dedicated-evolution"


def test_incomplete_trailing_record_fails_closed_and_recovery_preserves_history(
    tmp_path: Path,
) -> None:
    root = tmp_path / "evolution"
    store = _new_store(root)
    created = _create(store)
    events_path = _events_path(root)
    raw_before = events_path.read_text(encoding="utf-8")
    assert raw_before.endswith("\n")
    # Simulate an interrupted write: a trailing fragment without newline.
    with events_path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write('{"op": "node_created", "seq": 2')
    with pytest.raises(KnowledgeEvolutionError, match="incomplete or corrupted trailing record"):
        _new_store(root)
    with pytest.raises(KnowledgeEvolutionError, match="incomplete or corrupted trailing record"):
        store.list_events()
    # Accepted history on disk is untouched; safe recovery keeps it intact.
    raw_after = events_path.read_text(encoding="utf-8")
    assert raw_after.startswith(raw_before)
    valid_prefix = raw_after[: raw_after.rfind("\n") + 1]
    events_path.write_text(valid_prefix, encoding="utf-8")
    recovered = _new_store(root)
    events = recovered.list_events()
    assert [e["event_id"] for e in events] == [created["event_id"]]
    assert recovered.get_node(created["node"]["node_id"]) is not None
    assert recovered.version() == store.version() or recovered.version().startswith("kevo-")


def test_corrupted_json_and_inconsistent_sequence_fail_closed(tmp_path: Path) -> None:
    root = tmp_path / "evolution"
    store = _new_store(root)
    _create(store)
    events_path = _events_path(root)
    valid_line = events_path.read_text(encoding="utf-8")
    events_path.write_text(valid_line + "{not valid json}\n", encoding="utf-8")
    with pytest.raises(KnowledgeEvolutionError, match="invalid JSON"):
        _new_store(root)
    bad_seq = {
        "seq": 99,
        "event_id": "kev-manual",
        "op": "content_added",
    }
    events_path.write_text(valid_line + json.dumps(bad_seq) + "\n", encoding="utf-8")
    with pytest.raises(KnowledgeEvolutionError, match="unexpected sequence 99"):
        _new_store(root)
    # A complete valid second event is accepted and keeps a contiguous sequence.
    good_second = {
        "seq": 2,
        "event_id": "kev-manual-ok",
        "op": "node_status_changed",
    }
    events_path.write_text(valid_line + json.dumps(good_second) + "\n", encoding="utf-8")
    assert len(_new_store(root).list_events()) == 2


def test_concurrent_conflicting_status_changes_are_serialized(tmp_path: Path) -> None:
    root = tmp_path / "evolution"
    base = _new_store(root)
    created = _create(base)
    node_id = created["node"]["node_id"]
    writers = [_new_store(root), _new_store(root)]
    barrier = threading.Barrier(2)

    def attempt(index: int):
        barrier.wait()
        try:
            event = writers[index].set_status(
                node_id,
                "confirmed",
                actor=f"writer-{index}",
                evidence={"decision": "approved", "source": _source()},
            )
            return ("ok", event["event_id"])
        except KnowledgeEvolutionError as exc:
            return ("error", str(exc))

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, [0, 1]))
    outcomes = sorted(status for status, _ in results)
    assert outcomes == ["error", "ok"]
    error_message = [detail for status, detail in results if status == "error"][0]
    assert "status already confirmed" in error_message
    events = _new_store(root).list_events()
    assert [e["op"] for e in events] == ["node_created", "node_status_changed"]
    assert [e["seq"] for e in events] == [1, 2]
    assert _new_store(root).get_node(node_id)["status"] == "confirmed"


def test_concurrent_duplicate_candidate_creation_creates_single_node(tmp_path: Path) -> None:
    root = tmp_path / "evolution"
    stores = [_new_store(root), _new_store(root)]
    barrier = threading.Barrier(2)

    def attempt(index: int):
        barrier.wait()
        try:
            event = _create(stores[index], "concurrent-same-key")
            return ("ok", event["node"]["node_id"])
        except KnowledgeEvolutionError as exc:
            return ("error", str(exc))

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, [0, 1]))
    assert sorted(status for status, _ in results) == ["error", "ok"]
    assert any("already exists" in detail for status, detail in results if status == "error")
    reader = _new_store(root)
    events = reader.list_events()
    assert [e["op"] for e in events] == ["node_created"]
    assert reader.stats()["evolution_nodes"] == 1


def test_idempotent_retries_keep_sequence_contiguous(tmp_path: Path) -> None:
    root = tmp_path / "evolution"
    store = _new_store(root)
    node_event = _create(store)
    node_id = node_event["node"]["node_id"]
    content = store.add_content(
        node_id, body="重复内容", source=_source(), actor="test-ingest", content_key="dup"
    )
    content_again = store.add_content(
        node_id, body="重复内容", source=_source(), actor="test-ingest", content_key="dup"
    )
    relation = store.add_relation(
        source_node_id=node_id,
        target_node_id=BASELINE,
        relation_type="related",
        actor="test-ingest",
        source=_source(),
        evidence_level="semantic_derived",
    )
    relation_again = store.add_relation(
        source_node_id=node_id,
        target_node_id=BASELINE,
        relation_type="related",
        actor="test-ingest",
        source=_source(),
        evidence_level="semantic_derived",
    )
    mapping = store.add_question_mapping_candidate(
        question_id="q-persist",
        revision_id="r-persist",
        node_ids=[node_id],
        actor="test-ingest",
        source={"run": "persist"},
    )
    mapping_again = store.add_question_mapping_candidate(
        question_id="q-persist",
        revision_id="r-persist",
        node_ids=[node_id],
        actor="test-ingest",
        source={"run": "persist"},
    )
    assert content["event_id"] == content_again["event_id"]
    assert relation["event_id"] == relation_again["event_id"]
    assert mapping["event_id"] == mapping_again["event_id"]
    events = _new_store(root).list_events()
    assert [e["seq"] for e in events] == [1, 2, 3, 4]
    assert [e["op"] for e in events] == [
        "node_created",
        "content_added",
        "relation_added",
        "question_mapping_candidate",
    ]
    assert _events_path(root).read_text(encoding="utf-8").endswith("\n")


def test_failed_operation_does_not_append_or_break_sequence(tmp_path: Path) -> None:
    root = tmp_path / "evolution"
    store = _new_store(root)
    created = _create(store)
    events_path = _events_path(root)
    before = events_path.read_text(encoding="utf-8")
    with pytest.raises(KnowledgeEvolutionError, match="invalid canonical relation type"):
        store.add_relation(
            source_node_id=created["node"]["node_id"],
            target_node_id=BASELINE,
            relation_type="invented",
            actor="test-ingest",
            source=_source(),
            evidence_level="source_evidence",
        )
    with pytest.raises(KnowledgeEvolutionError, match="unknown knowledge node"):
        store.add_content("kfch:missing", body="x", source=_source(), actor="test-ingest")
    assert events_path.read_text(encoding="utf-8") == before
    content = store.add_content(
        created["node"]["node_id"],
        body="后续合法内容",
        source=_source(),
        actor="test-ingest",
        content_key="after-failure",
    )
    events = _new_store(root).list_events()
    assert [e["seq"] for e in events] == [1, 2]
    assert events[-1]["event_id"] == content["event_id"]


def test_rollback_preserves_original_journal_history(tmp_path: Path) -> None:
    root = tmp_path / "evolution"
    store = _new_store(root)
    created = _create(store)
    node_id = created["node"]["node_id"]
    content = store.add_content(
        node_id, body="待回滚内容", source=_source(), actor="test-ingest", content_key="rollback"
    )
    events_path = _events_path(root)
    before_rollback = events_path.read_text(encoding="utf-8")
    rollback = store.rollback(content["event_id"], actor="test-ingest", reason="revert")
    after_rollback = events_path.read_text(encoding="utf-8")
    assert after_rollback.startswith(before_rollback)
    reader = _new_store(root)
    assert reader.contents(node_id) == []
    events = reader.list_events()
    assert [e["seq"] for e in events] == [1, 2, 3]
    assert [e["op"] for e in events] == ["node_created", "content_added", "rollback"]
    assert events[-1]["event_id"] == rollback["event_id"]
    assert events[1]["event_id"] == content["event_id"]
    with pytest.raises(KnowledgeEvolutionError, match="already rolled back"):
        store.rollback(content["event_id"], actor="test-ingest", reason="again")
