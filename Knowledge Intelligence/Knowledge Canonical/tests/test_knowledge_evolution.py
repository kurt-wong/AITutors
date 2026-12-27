"""Continuous knowledge evolution overlay: identity, provenance, rollback."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from knowledge_canonical.evolution import (
    KnowledgeEvolutionError,
    KnowledgeEvolutionStore,
)
from knowledge_canonical.query import CanonicalStore

BASELINE_NODE = "kfch2:化学:3a74542918c0b4d8"


def _store(tmp_path: Path) -> KnowledgeEvolutionStore:
    return KnowledgeEvolutionStore(canonical=CanonicalStore(), root=tmp_path / "evolution")


def _material_source():
    return {
        "material_id": "lm-test-evolution",
        "unit_id": "unit-001",
        "page": 3,
        "block_id": "p3-b02",
        "sha256": "a" * 64,
    }


def _create(evo: KnowledgeEvolutionStore, local_key: str = "candidate-key") -> str:
    created = evo.create_node_candidate(
        canonical_name="候选节点",
        subject="化学",
        local_key=local_key,
        source=_material_source(),
        actor="test-ingest",
    )
    return created["node"]["node_id"]


def test_new_material_adds_candidate_without_changing_baseline(tmp_path: Path) -> None:
    before = CanonicalStore().manifest["baseline"]["manifest_sha256"]
    evo = _store(tmp_path)
    created = evo.create_node_candidate(
        canonical_name="氧化还原反应的电荷守恒",
        subject="化学",
        local_key="charge-conservation",
        source=_material_source(),
        actor="test-ingest",
        description="候选知识点，等待审核。",
        scope="仅限本条教学材料提出的候选。",
    )
    node_id = created["node"]["node_id"]
    node = evo.get_node(node_id)
    assert node["status"] == "candidate"
    assert node["canonical_name"] == "氧化还原反应的电荷守恒"
    assert node["source"]["material_id"] == "lm-test-evolution"
    assert evo.stats()["baseline_nodes"] == 7230
    assert evo.stats()["baseline_manifest_unchanged"] is True
    assert evo.stats()["baseline_manifest_sha256_actual"] == before
    assert evo.stats()["evolution_nodes"] == 1


def test_identity_is_stable_and_content_is_additive(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    first = evo.create_node_candidate(
        canonical_name="候选节点",
        subject="化学",
        local_key="stable-key",
        source=_material_source(),
        actor="test-ingest",
    )
    node_id = first["node"]["node_id"]
    # Same source/local key is the same candidate identity, not a new node.
    with pytest.raises(KnowledgeEvolutionError):
        evo.create_node_candidate(
            canonical_name="改名候选",
            subject="化学",
            local_key="stable-key",
            source=_material_source(),
            actor="test-ingest",
        )
    evo.add_content(
        node_id,
        body="电荷守恒：反应前后电荷总数相等。",
        source={**_material_source(), "page": 4},
        actor="test-ingest",
        content_key="charge-rule",
    )
    evo.add_content(
        node_id,
        body="另一种教材表述：电子得失总数相等。",
        source={**_material_source(), "material_id": "lm-test-evolution-2"},
        actor="test-ingest",
        content_key="electron-rule",
    )
    assert len(evo.contents(node_id)) == 2
    assert evo.get_node(node_id)["node_id"] == node_id


def test_status_transition_requires_explicit_evidence(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    node_id = evo.create_node_candidate(
        canonical_name="候选节点",
        subject="化学",
        local_key="status-key",
        source=_material_source(),
        actor="test-ingest",
    )["node"]["node_id"]
    with pytest.raises(KnowledgeEvolutionError):
        evo.set_status(node_id, "confirmed", actor="", evidence={})
    evo.set_status(
        node_id,
        "confirmed",
        actor="owner-review",
        evidence={"decision": "test-only", "source": _material_source()},
    )
    assert evo.get_node(node_id)["status"] == "confirmed"
    assert evo.stats()["nodes_by_status"]["confirmed"] == 1


def test_merge_preserves_old_id_and_never_deletes(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    created = evo.create_node_candidate(
        canonical_name="重复候选",
        subject="化学",
        local_key="merge-key",
        source=_material_source(),
        actor="test-ingest",
    )
    loser = created["node"]["node_id"]
    evo.merge_nodes(
        winner_node_id=BASELINE_NODE,
        loser_node_id=loser,
        actor="owner-review",
        evidence={"decision": "test-only"},
    )
    assert evo.get_node(loser)["merged_into"] == BASELINE_NODE
    assert evo.get_node(BASELINE_NODE) is not None
    assert evo.stats()["baseline_nodes"] == 7230


def test_rollback_is_append_only_and_dependency_safe(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    created = evo.create_node_candidate(
        canonical_name="待回滚候选",
        subject="化学",
        local_key="rollback-key",
        source=_material_source(),
        actor="test-ingest",
    )
    node_id = created["node"]["node_id"]
    content_event = evo.add_content(
        node_id,
        body="候选内容。",
        source=_material_source(),
        actor="test-ingest",
        content_key="rollback-content",
    )
    # The node has a dependent content event: fail closed.
    with pytest.raises(KnowledgeEvolutionError):
        evo.rollback(created["event_id"], actor="owner-review", reason="test")
    evo.rollback(content_event["event_id"], actor="owner-review", reason="test")
    assert evo.contents(node_id) == []
    assert any(e["op"] == "rollback" for e in evo.list_events())
    # The rollback event is retained in the journal.
    assert len(evo.events) >= 3


def test_question_mapping_candidates_do_not_inherit_across_revisions(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    node = BASELINE_NODE
    event = evo.add_question_mapping_candidate(
        question_id="q-1",
        revision_id="rev-1",
        node_ids=[node],
        actor="mapping-candidate-job",
        source={"mapping_run": "test", "evidence": "lexical"},
    )
    assert event["op"] == "question_mapping_candidate"
    assert len(evo.question_mapping_candidates("q-1", "rev-1")) == 1
    assert evo.question_mapping_candidates("q-1", "rev-2") == []
    assert evo.question_mapping_candidates("q-1", "rev-1")[0]["status"] == "candidate"


def test_separate_instance_sees_new_events_and_incremental_after_seq(tmp_path: Path) -> None:
    root = tmp_path / "evolution"
    writer = KnowledgeEvolutionStore(root=root)
    reader = KnowledgeEvolutionStore(root=root)
    first = writer.create_node_candidate(
        canonical_name="跨实例节点",
        subject="化学",
        local_key="cross-instance",
        source=_material_source(),
        actor="test-ingest",
    )
    assert reader.stats()["evolution_nodes"] == 1
    second = writer.add_content(
        first["node"]["node_id"],
        body="跨实例写入内容",
        source=_material_source(),
        actor="test-ingest",
        content_key="cross-instance-content",
    )
    events = reader.list_events(after_seq=first["seq"])
    assert [e["event_id"] for e in events] == [second["event_id"]]
    assert reader.contents(first["node"]["node_id"])[0]["body"] == "跨实例写入内容"


def test_relation_and_split_rollback_dependencies(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    node_id = evo.create_node_candidate(
        canonical_name="父节点",
        subject="化学",
        local_key="split-parent",
        source=_material_source(),
        actor="test-ingest",
    )["node"]["node_id"]
    relation = evo.add_relation(
        source_node_id=node_id,
        target_node_id=BASELINE_NODE,
        relation_type="related",
        actor="test-ingest",
        source=_material_source(),
        evidence_level="semantic_derived",
    )
    assert relation["relation"]["relation_id"] in evo._state()["relations"]
    split = evo.split_node(
        parent_node_id=node_id,
        children=[{"canonical_name": "子节点", "local_key": "split-child"}],
        actor="owner-review",
        evidence={"decision": "test-only"},
    )
    child_id = split["children"][0]["node_id"]
    evo.add_content(
        child_id,
        body="子节点内容",
        source=_material_source(),
        actor="test-ingest",
    )
    with pytest.raises(KnowledgeEvolutionError):
        evo.rollback(split["event_id"], actor="owner-review", reason="test")
    assert evo.get_node(child_id) is not None


def test_relation_id_is_stable_across_source_key_order(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    node = BASELINE_NODE
    a = evo.add_relation(
        source_node_id=node,
        target_node_id=node,
        relation_type="related",
        actor="test",
        source={"b": 2, "a": 1},
        evidence_level="semantic_derived",
    )
    b = evo.add_relation(
        source_node_id=node,
        target_node_id=node,
        relation_type="related",
        actor="test",
        source={"a": 1, "b": 2},
        evidence_level="semantic_derived",
    )
    assert a["event_id"] == b["event_id"]
    assert len(evo.list_events()) == 1


def test_concurrent_instances_append_unique_sequences(tmp_path: Path) -> None:
    root = tmp_path / "evolution"
    writers = [KnowledgeEvolutionStore(root=root) for _ in range(2)]

    def create(index: int):
        return writers[index].create_node_candidate(
            canonical_name=f"并发候选 {index}",
            subject="化学",
            local_key=f"concurrent-{index}",
            source=_material_source(),
            actor="test-ingest",
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        events = list(pool.map(create, [0, 1]))
    seqs = sorted(e["seq"] for e in events)
    assert seqs == [1, 2]
    assert len({e["event_id"] for e in events}) == 2
    assert len(KnowledgeEvolutionStore(root=root).list_events()) == 2


# ---- business-behavior hardening tests (main-stack integration) ----------


def test_confirmation_requires_source_evidence(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    node_id = _create(evo, "evidence-key")
    for bad_evidence in (
        {},
        {"decision": "llm-generated"},
        {"decision": "approved", "source": {}},
        {"decision": "approved", "source": "   "},
    ):
        with pytest.raises(KnowledgeEvolutionError):
            evo.set_status(node_id, "confirmed", actor="reviewer", evidence=bad_evidence)
    assert evo.get_node(node_id)["status"] == "candidate"
    assert all(e["op"] != "node_status_changed" for e in evo.list_events())
    evo.set_status(
        node_id,
        "confirmed",
        actor="reviewer",
        evidence={"decision": "approved", "source": _material_source()},
    )
    assert evo.get_node(node_id)["status"] == "confirmed"


def test_ai_generated_candidate_is_not_auto_confirmed(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    created = evo.create_node_candidate(
        canonical_name="AI 候选节点",
        subject="化学",
        local_key="ai-generated",
        source=_material_source(),
        actor="llm-extractor",
    )
    node_id = created["node"]["node_id"]
    assert created["node"]["status"] == "candidate"
    evo.add_content(node_id, body="模型生成的说明文字。", source=_material_source(), actor="llm-extractor")
    relation = evo.add_relation(
        source_node_id=node_id,
        target_node_id=BASELINE_NODE,
        relation_type="related",
        actor="llm-extractor",
        source=_material_source(),
        evidence_level="semantic_derived",
    )
    assert relation["relation"]["status"] == "candidate"
    assert evo.get_node(node_id)["status"] == "candidate"
    assert evo.stats()["nodes_by_status"].get("confirmed", 0) == 0


def test_invalid_status_transitions_are_rejected_without_state_change(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    node_id = _create(evo, "transition-key")
    version_before = evo.version()
    events_before = len(evo.list_events())
    with pytest.raises(KnowledgeEvolutionError):
        evo.set_status(node_id, "archived", actor="reviewer", evidence={"source": _material_source()})
    with pytest.raises(KnowledgeEvolutionError):
        evo.set_status(node_id, "candidate", actor="reviewer", evidence={"source": _material_source()})
    assert evo.get_node(node_id)["status"] == "candidate"
    assert evo.version() == version_before
    assert len(evo.list_events()) == events_before
    evo.set_status(node_id, "unresolved", actor="reviewer", evidence={"reason": "ambiguous identity"})
    with pytest.raises(KnowledgeEvolutionError):
        evo.set_status(
            node_id,
            "confirmed",
            actor="reviewer",
            evidence={"decision": "approved", "source": _material_source()},
        )
    assert evo.get_node(node_id)["status"] == "unresolved"


def test_rejected_candidate_retains_history_and_cannot_be_confirmed(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    node_id = _create(evo, "reject-key")
    evo.set_status(
        node_id,
        "rejected",
        actor="reviewer",
        evidence={"reason": "not canonical", "source": _material_source()},
    )
    assert evo.get_node(node_id)["status"] == "rejected"
    history = [e for e in evo.list_events() if e.get("op") == "node_status_changed"]
    assert history[-1]["from_status"] == "candidate"
    assert history[-1]["status"] == "rejected"
    assert history[-1]["actor"] == "reviewer"
    assert history[-1]["evidence"]["reason"] == "not canonical"
    with pytest.raises(KnowledgeEvolutionError):
        evo.set_status(
            node_id,
            "confirmed",
            actor="reviewer",
            evidence={"decision": "approved", "source": _material_source()},
        )
    assert evo.get_node(node_id)["status"] == "rejected"


def test_repeat_operations_are_idempotent_without_duplicates(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    node_id = _create(evo, "repeat-key")
    with pytest.raises(KnowledgeEvolutionError):
        evo.create_node_candidate(
            canonical_name="改名候选",
            subject="化学",
            local_key="repeat-key",
            source=_material_source(),
            actor="test-ingest",
        )
    assert len([e for e in evo.list_events() if e["op"] == "node_created"]) == 1
    content_a = evo.add_content(
        node_id, body="重复内容", source=_material_source(), actor="test-ingest", content_key="dup"
    )
    content_b = evo.add_content(
        node_id, body="重复内容", source=_material_source(), actor="test-ingest", content_key="dup"
    )
    assert content_a["event_id"] == content_b["event_id"]
    assert len(evo.contents(node_id)) == 1
    relation_a = evo.add_relation(
        source_node_id=node_id,
        target_node_id=BASELINE_NODE,
        relation_type="related",
        actor="test-ingest",
        source=_material_source(),
        evidence_level="semantic_derived",
    )
    relation_b = evo.add_relation(
        source_node_id=node_id,
        target_node_id=BASELINE_NODE,
        relation_type="related",
        actor="test-ingest",
        source=_material_source(),
        evidence_level="semantic_derived",
    )
    assert relation_a["event_id"] == relation_b["event_id"]
    assert len(evo._state()["relations"]) == 1
    mapping_a = evo.add_question_mapping_candidate(
        question_id="q-dup",
        revision_id="r-dup",
        node_ids=[node_id],
        actor="job",
        source={"run": "dup"},
    )
    mapping_b = evo.add_question_mapping_candidate(
        question_id="q-dup",
        revision_id="r-dup",
        node_ids=[node_id],
        actor="job",
        source={"run": "dup"},
    )
    assert mapping_a["event_id"] == mapping_b["event_id"]
    assert len(evo.question_mapping_candidates("q-dup", "r-dup")) == 1


def test_mapping_candidate_requires_source_and_actor(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    with pytest.raises(KnowledgeEvolutionError):
        evo.add_question_mapping_candidate(
            question_id="q", revision_id="r", node_ids=[BASELINE_NODE], actor="", source={"run": "x"}
        )
    with pytest.raises(KnowledgeEvolutionError):
        evo.add_question_mapping_candidate(
            question_id="q", revision_id="r", node_ids=[BASELINE_NODE], actor="job", source={}
        )
    assert evo.list_events() == []


def test_failed_operations_do_not_partially_mutate_state(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    node_id = _create(evo, "failure-key")
    version_before = evo.version()
    events_before = len(evo.list_events())
    attempts = [
        lambda: evo.add_relation(
            source_node_id=node_id,
            target_node_id=BASELINE_NODE,
            relation_type="not_a_type",
            actor="test",
            source=_material_source(),
            evidence_level="source_evidence",
        ),
        lambda: evo.add_relation(
            source_node_id=node_id,
            target_node_id=BASELINE_NODE,
            relation_type="prerequisite",
            actor="test",
            source=_material_source(),
            evidence_level="semantic_derived",
        ),
        lambda: evo.merge_nodes(
            winner_node_id=node_id, loser_node_id=node_id, actor="test", evidence={"decision": "x"}
        ),
        lambda: evo.add_content(node_id, body="   ", source=_material_source(), actor="test"),
        lambda: evo.set_status(node_id, "confirmed", actor="", evidence={}),
        lambda: evo.rollback("kev-missing", actor="test", reason="x"),
    ]
    for attempt in attempts:
        with pytest.raises(KnowledgeEvolutionError):
            attempt()
    assert evo.version() == version_before
    assert len(evo.list_events()) == events_before
    assert evo.get_node(node_id)["status"] == "candidate"
    assert evo.contents(node_id) == []


def test_rollback_restores_previous_state_and_keeps_history(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    node_id = _create(evo, "recover-key")
    version_created = evo.version()
    content = evo.add_content(
        node_id, body="可恢复内容", source=_material_source(), actor="test-ingest", content_key="recover"
    )
    version_with_content = evo.version()
    assert version_with_content != version_created
    evo.rollback(content["event_id"], actor="owner-review", reason="revert content")
    assert evo.contents(node_id) == []
    assert evo.version() != version_with_content
    assert evo.get_node(node_id)["status"] == "candidate"
    confirmed = evo.set_status(
        node_id,
        "confirmed",
        actor="owner-review",
        evidence={"decision": "approved", "source": _material_source()},
    )
    assert evo.get_node(node_id)["status"] == "confirmed"
    evo.rollback(confirmed["event_id"], actor="owner-review", reason="revoke confirmation")
    assert evo.get_node(node_id)["status"] == "candidate"
    ops = [e["op"] for e in evo.list_events()]
    assert ops.count("rollback") == 2
    # The original decision events remain in the append-only history.
    assert any(e["event_id"] == content["event_id"] for e in evo.list_events())
    assert any(e["event_id"] == confirmed["event_id"] for e in evo.list_events())
    with pytest.raises(KnowledgeEvolutionError):
        evo.rollback(confirmed["event_id"], actor="owner-review", reason="again")


def test_merge_rollback_restores_source_identity_and_history(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    loser = _create(evo, "merge-rollback-key")
    merge = evo.merge_nodes(
        winner_node_id=BASELINE_NODE,
        loser_node_id=loser,
        actor="owner-review",
        evidence={"decision": "test-only"},
    )
    merged = evo.get_node(loser)
    assert merged["merged_into"] == BASELINE_NODE
    assert merged["identity_preserved"] is True
    merge_events = [e for e in evo.list_events() if e["op"] == "node_merged"]
    assert len(merge_events) == 1
    assert merge_events[0]["loser_node_id"] == loser
    assert merge_events[0]["winner_node_id"] == BASELINE_NODE
    evo.rollback(merge["event_id"], actor="owner-review", reason="merge reverted")
    restored = evo.get_node(loser)
    assert restored["node_id"] == loser
    assert restored["status"] == "candidate"
    assert "merged_into" not in restored
    assert any(e["event_id"] == merge["event_id"] for e in evo.list_events())


def test_complete_controlled_evolution_path(tmp_path: Path) -> None:
    evo = _store(tmp_path)
    material = {
        "material_id": "lm-chem-2026-001",
        "unit_id": "u-17",
        "page": 5,
        "block_id": "p5-b03",
        "sha256": "b" * 64,
    }
    created = evo.create_node_candidate(
        canonical_name="氧化还原反应中的电子守恒",
        subject="化学",
        local_key="electron-conservation-2026",
        source=material,
        actor="material-ingestion-job",
        description="候选：来自教材第 5 页。",
    )
    node_id = created["node"]["node_id"]
    candidate = evo.get_node(node_id)
    assert candidate["status"] == "candidate"
    assert candidate["source"] == material
    assert candidate["origin"] == "evolution_overlay"
    version_candidate = evo.version()
    content = evo.add_content(
        node_id,
        body="反应前后电子得失总数相等。",
        source={**material, "page": 6},
        actor="material-ingestion-job",
        evidence_level="semantic_derived",
        content_key="electron-rule",
    )
    # 1) candidate stays pending until an authorized confirmation
    assert evo.get_node(node_id)["status"] == "candidate"
    with pytest.raises(KnowledgeEvolutionError):
        evo.set_status(node_id, "confirmed", actor="review-job", evidence={"decision": "approved"})
    assert evo.get_node(node_id)["status"] == "candidate"
    # 2) valid authorized confirmation with source evidence
    evo.set_status(
        node_id,
        "confirmed",
        actor="owner-review",
        evidence={"decision": "approved", "source": material, "note": "isolated-test-only"},
    )
    canonical = evo.get_node(node_id)
    assert canonical["status"] == "confirmed"
    assert canonical["contents"][0]["content_id"] == content["content"]["content_id"]
    assert evo.version() != version_candidate
    events = evo.list_events()
    assert [e["op"] for e in events] == ["node_created", "content_added", "node_status_changed"]
    assert events[2]["from_status"] == "candidate"
    assert events[2]["status"] == "confirmed"
    assert events[2]["actor"] == "owner-review"
    assert events[2]["evidence"]["source"] == material
    # 3) readback + baseline integrity + versioned history
    assert evo.get_node(node_id)["node_id"] == node_id
    assert evo.stats()["baseline_nodes"] == 7230
    assert evo.stats()["baseline_manifest_unchanged"] is True
    assert evo.stats()["evolution_nodes"] == 1
    assert len(evo.list_events(after_seq=events[0]["seq"])) == 2
    # 4) safe repeated execution
    with pytest.raises(KnowledgeEvolutionError):
        evo.create_node_candidate(
            canonical_name="改名候选",
            subject="化学",
            local_key="electron-conservation-2026",
            source=material,
            actor="material-ingestion-job",
        )
    assert len([e for e in evo.list_events() if e["op"] == "node_created"]) == 1
    repeat_content = evo.add_content(
        node_id,
        body="反应前后电子得失总数相等。",
        source={**material, "page": 6},
        actor="material-ingestion-job",
        evidence_level="semantic_derived",
        content_key="electron-rule",
    )
    assert repeat_content["event_id"] == content["event_id"]
    with pytest.raises(KnowledgeEvolutionError):
        evo.set_status(
            node_id,
            "confirmed",
            actor="owner-review",
            evidence={"decision": "approved", "source": material},
        )


def test_baseline_node_identity_and_status_are_preserved(tmp_path: Path) -> None:
    canonical = CanonicalStore()
    evo = KnowledgeEvolutionStore(canonical=canonical, root=tmp_path / "evolution")
    before = canonical.get_node(BASELINE_NODE)
    assert before is not None
    after = evo.get_node(BASELINE_NODE)
    assert after["node_id"] == BASELINE_NODE
    assert after["canonical_name"] == before["canonical_name"]
    assert after["status"] == before["status"]
    _create(evo, "unrelated-key")
    unchanged = evo.get_node(BASELINE_NODE)
    assert unchanged["status"] == before["status"]
    assert unchanged["canonical_name"] == before["canonical_name"]
    assert evo.stats()["baseline_nodes"] == 7230
    assert evo.stats()["baseline_manifest_unchanged"] is True
