"""Real-material knowledge accumulation: provenance, trusted confirmation, relationships."""
from __future__ import annotations

from pathlib import Path

import pytest

from knowledge_canonical.accumulation import (
    AccumulationAuthorizationError,
    KnowledgeAccumulationService,
)
from knowledge_canonical.evolution import (
    KnowledgeEvolutionError,
    KnowledgeEvolutionStore,
)
from knowledge_canonical.query import CanonicalStore
from knowledge_canonical.sources import TeachingMaterialSource

TM_ROOT = Path(__file__).resolve().parents[2] / "Teaching Materials" / "v0.1"
INGEST_ACTOR = "material-ingestion-job"
REVIEW_ACTOR = "owner-review"

UNIT_ION_INFERENCE = "tmu-7ca5d9ee-p16-u015"      # 疑难突破提高 离子推断 (p16)
UNIT_ELECTRON_BRIDGE = "tmu-7ca5d9ee-p17-u019"    # 电子转移的表示方法 (p17)
UNIT_COLLOID = "tmu-7ca5d9ee-p08-u007"            # 5 · 胶体 (p8)
UNIT_REDOX_FEATURE = "tmu-7ca5d9ee-p17-u017"      # 氧化还原反应的特征和本质 (p17)

BASELINE_REDOX = "kfch2:化学:3a74542918c0b4d8"    # 氧化还原反应
BASELINE_ION_COEXIST = "kfch2:化学:cea722ec98439257"  # 离子共存
BASELINE_COLLOID = "kfch2:化学:377c2389287e698e"  # 胶体
BASELINE_TYNDALL = "kfch2:化学:c36eb81aee66e41e"  # 丁达尔效应
BASELINE_ION_REACTION = "kfch2:化学:a77b3ba852c90a70"  # 离子反应


@pytest.fixture(scope="module")
def source() -> TeachingMaterialSource:
    return TeachingMaterialSource(TM_ROOT)


def _store(tmp_path: Path, source: TeachingMaterialSource) -> KnowledgeEvolutionStore:
    return KnowledgeEvolutionStore(
        canonical=CanonicalStore(),
        root=tmp_path / "evolution",
        source_resolver=source,
    )


def _ingest(store: KnowledgeEvolutionStore, source) -> KnowledgeAccumulationService:
    return KnowledgeAccumulationService(
        store, source, actor_id=INGEST_ACTOR, scopes={"propose"}
    )


def _review(store: KnowledgeEvolutionStore, source) -> KnowledgeAccumulationService:
    return KnowledgeAccumulationService(
        store, source, actor_id=REVIEW_ACTOR, scopes={"propose", "confirm", "reject"}
    )


def test_candidate_creation_does_not_require_confirmation_privileges(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = _store(tmp_path, source)
    ingestion = _ingest(store, source)
    assert "confirm" not in ingestion.scopes
    result = ingestion.propose_node_from_unit(
        UNIT_ELECTRON_BRIDGE,
        canonical_name="氧化还原反应中电子转移的表示方法",
        subject="化学",
        local_key="electron-transfer-representation",
        description="候选：教材第 17 页介绍双线桥法与单线桥法。",
        aliases=["电子转移表示方法"],
    )
    node_id = result["node_id"]
    assert node_id.startswith("kfch2:evo:")
    node = store.get_node(node_id)
    assert node["status"] == "candidate"
    assert node["source"] == source.reference(UNIT_ELECTRON_BRIDGE)
    assert node["source"]["locator"]["unit_id"] == UNIT_ELECTRON_BRIDGE
    assert node["created_by"] == INGEST_ACTOR
    # Identity overlaps are returned as review hints, not auto-merged.
    assert any(hit["match"] in {"canonical_name", "alias", "substring"} for hit in result["overlaps"])
    assert any(hit["canonical_name"] == "氧化还原反应" for hit in result["overlaps"])


def test_untrusted_caller_cannot_confirm_and_no_event_is_appended(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = _store(tmp_path, source)
    ingestion = _ingest(store, source)
    node_id = ingestion.propose_node_from_unit(
        UNIT_ION_INFERENCE,
        canonical_name="离子推断",
        subject="化学",
        local_key="ion-inference",
    )["node_id"]
    events_before = store.list_events()
    version_before = store.version()
    with pytest.raises(AccumulationAuthorizationError):
        ingestion.confirm_node(node_id, unit_id=UNIT_ION_INFERENCE)
    with pytest.raises(AccumulationAuthorizationError):
        ingestion.reject_node(node_id, reason="not allowed")
    with pytest.raises(AccumulationAuthorizationError):
        ingestion.confirm_relation("ker-x", unit_id=UNIT_ION_INFERENCE)
    assert store.get_node(node_id)["status"] == "candidate"
    assert store.list_events() == events_before
    assert store.version() == version_before
    assert not [e for e in store.list_events() if e["op"] == "node_status_changed"]
    # A trusted context must carry a non-empty actor identity.
    with pytest.raises(AccumulationAuthorizationError):
        KnowledgeAccumulationService(store, source, actor_id="  ", scopes={"confirm"})


def test_trusted_caller_confirms_with_valid_evidence_and_context_actor(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = _store(tmp_path, source)
    ingestion = _ingest(store, source)
    review = _review(store, source)
    node_id = ingestion.propose_node_from_unit(
        UNIT_ION_INFERENCE,
        canonical_name="离子推断",
        subject="化学",
        local_key="ion-inference",
    )["node_id"]
    # No source evidence at all -> rejected, no event.
    with pytest.raises(KnowledgeEvolutionError, match="structured source reference"):
        review.confirm_node(node_id, note="actor=untrusted-model-output")
    # Prose passed as source reference -> rejected, no event.
    with pytest.raises(KnowledgeEvolutionError, match="structured source reference"):
        review.confirm_node(node_id, source_reference="model prose")
    assert store.get_node(node_id)["status"] == "candidate"
    assert not [e for e in store.list_events() if e["op"] == "node_status_changed"]
    # Valid provenance from the trusted context confirms; actor comes from the context.
    event = review.confirm_node(
        node_id, unit_id=UNIT_ION_INFERENCE, note="actor=untrusted-model-output"
    )
    assert event["actor"] == REVIEW_ACTOR
    assert event["from_status"] == "candidate"
    assert event["status"] == "confirmed"
    assert event["evidence"]["decision"] == "confirmed"
    assert event["evidence"]["actor_context"]["actor_id"] == REVIEW_ACTOR
    assert event["evidence"]["source_validation"][0]["resolved"] is True
    assert store.get_node(node_id)["status"] == "confirmed"


def test_confirmation_decisions_remain_auditable_and_rejection_is_terminal(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = _store(tmp_path, source)
    ingestion = _ingest(store, source)
    review = _review(store, source)
    node_id = ingestion.propose_node_from_unit(
        UNIT_COLLOID,
        canonical_name="胶体的丁达尔效应",
        subject="化学",
        local_key="colloid-tyndall-overlap",
    )["node_id"]
    event = review.reject_node(
        node_id, reason="overlaps existing baseline node 丁达尔效应", unit_id=UNIT_COLLOID
    )
    assert event["actor"] == REVIEW_ACTOR
    assert event["status"] == "rejected"
    assert event["evidence"]["decision"] == "rejected"
    assert "丁达尔效应" in event["evidence"]["reason"]
    assert store.get_node(node_id)["status"] == "rejected"
    with pytest.raises(KnowledgeEvolutionError):
        review.confirm_node(node_id, unit_id=UNIT_COLLOID)
    with pytest.raises(KnowledgeEvolutionError):
        review.reject_node(node_id, reason="again")


def test_real_accumulation_identity_and_duplicate_ingestion(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = _store(tmp_path, source)
    ingestion = _ingest(store, source)
    first = ingestion.propose_node_from_unit(
        UNIT_ELECTRON_BRIDGE,
        canonical_name="电子转移的表示方法",
        subject="化学",
        local_key="electron-transfer-methods",
    )
    node_id = first["node_id"]
    with pytest.raises(KnowledgeEvolutionError, match="already exists"):
        ingestion.propose_node_from_unit(
            UNIT_ELECTRON_BRIDGE,
            canonical_name="电子转移的表示方法（改名）",
            subject="化学",
            local_key="electron-transfer-methods",
        )
    assert len([e for e in store.list_events() if e["op"] == "node_created"]) == 1
    assert store.stats()["evolution_nodes"] == 1
    # Identity is stable independent of display name; the original name is kept.
    assert store.get_node(node_id)["canonical_name"] == "电子转移的表示方法"


def test_additive_content_on_baseline_node_and_confirmed_overlay_node(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = _store(tmp_path, source)
    ingestion = _ingest(store, source)
    review = _review(store, source)
    baseline_before = store.get_node(BASELINE_REDOX)
    content = ingestion.propose_content_from_unit(
        BASELINE_REDOX,
        UNIT_REDOX_FEATURE,
        body="氧化还原反应的特征是元素化合价的升降，本质是电子的转移。",
        content_key="redox-feature-essence",
        evidence_level="source_evidence",
    )
    assert content["event"]["op"] == "content_added"
    assert content["event"]["node_id"] == BASELINE_REDOX
    repeat = ingestion.propose_content_from_unit(
        BASELINE_REDOX,
        UNIT_REDOX_FEATURE,
        body="氧化还原反应的特征是元素化合价的升降，本质是电子的转移。",
        content_key="redox-feature-essence",
        evidence_level="source_evidence",
    )
    assert repeat["event"]["event_id"] == content["event"]["event_id"]
    after = store.get_node(BASELINE_REDOX)
    assert after["node_id"] == BASELINE_REDOX
    assert after["canonical_name"] == baseline_before["canonical_name"]
    assert after["status"] == baseline_before["status"]
    assert [item["content_id"] for item in store.contents(BASELINE_REDOX)] == [
        content["content_id"]
    ]
    assert store.contents(BASELINE_REDOX)[0]["source"]["locator"]["unit_id"] == UNIT_REDOX_FEATURE
    # A confirmed overlay node can also receive additive candidate content.
    node_id = ingestion.propose_node_from_unit(
        UNIT_ELECTRON_BRIDGE,
        canonical_name="电子转移的表示方法",
        subject="化学",
        local_key="electron-transfer-methods",
    )["node_id"]
    review.confirm_node(node_id, unit_id=UNIT_ELECTRON_BRIDGE)
    extra = ingestion.propose_content_from_unit(
        node_id,
        UNIT_ELECTRON_BRIDGE,
        body="电子转移可用双线桥法或单线桥法表示。",
        content_key="electron-transfer-methods-body",
    )
    node = store.get_node(node_id)
    assert node["status"] == "confirmed"
    assert node["contents"][-1]["content_id"] == extra["content_id"]
    assert store.stats()["baseline_nodes"] == 7230
    assert store.stats()["baseline_manifest_unchanged"] is True


def test_ambiguous_candidate_remains_pending_with_overlap_hints(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = _store(tmp_path, source)
    ingestion = _ingest(store, source)
    result = ingestion.propose_node_from_unit(
        UNIT_COLLOID,
        canonical_name="胶体的丁达尔效应",
        subject="化学",
        local_key="ambiguous-colloid-tyndall",
        aliases=["丁达尔现象"],
    )
    matched = {hit["node_id"] for hit in result["overlaps"]}
    assert BASELINE_TYNDALL in matched
    assert BASELINE_COLLOID in matched
    node = store.get_node(result["node_id"])
    assert node["status"] == "candidate"
    assert store.stats()["nodes_by_status"].get("confirmed", 0) == 0


def test_relationship_lifecycle_proposal_confirmation_rejection(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = _store(tmp_path, source)
    ingestion = _ingest(store, source)
    review = _review(store, source)
    node_id = ingestion.propose_node_from_unit(
        UNIT_ION_INFERENCE,
        canonical_name="离子推断",
        subject="化学",
        local_key="ion-inference",
    )["node_id"]
    review.confirm_node(node_id, unit_id=UNIT_ION_INFERENCE)
    # invalid relation type / missing endpoint are rejected without state change
    events_before = len(store.list_events())
    with pytest.raises(KnowledgeEvolutionError, match="invalid canonical relation type"):
        ingestion.propose_relation_from_unit(
            source_node_id=node_id,
            target_node_id=BASELINE_ION_COEXIST,
            relation_type="invented_type",
            unit_id=UNIT_ION_INFERENCE,
        )
    with pytest.raises(KnowledgeEvolutionError, match="unknown knowledge node"):
        ingestion.propose_relation_from_unit(
            source_node_id=node_id,
            target_node_id="kfch:missing",
            relation_type="related",
            unit_id=UNIT_ION_INFERENCE,
        )
    assert len(store.list_events()) == events_before
    # proposal -> candidate
    relation = ingestion.propose_relation_from_unit(
        source_node_id=node_id,
        target_node_id=BASELINE_ION_COEXIST,
        relation_type="related",
        unit_id=UNIT_ION_INFERENCE,
        evidence_level="semantic_derived",
    )
    relation_id = relation["relation_id"]
    candidate = store.get_relation(relation_id)
    assert candidate["status"] == "candidate"
    assert candidate["source"]["locator"]["unit_id"] == UNIT_ION_INFERENCE
    # trusted confirmation
    version_before = store.version()
    confirmed = review.confirm_relation(relation_id, unit_id=UNIT_ION_INFERENCE)
    assert confirmed["actor"] == REVIEW_ACTOR
    assert confirmed["from_status"] == "candidate"
    assert confirmed["status"] == "confirmed"
    assert confirmed["evidence"]["source_validation"][0]["resolved"] is True
    assert store.version() != version_before
    assert store.get_relation(relation_id)["status"] == "confirmed"
    assert relation_id in {r["relation_id"] for r in store.list_relations(status="confirmed")}
    # a second relation can be proposed and rejected with retained reason/evidence
    relation2 = ingestion.propose_relation_from_unit(
        source_node_id=node_id,
        target_node_id=BASELINE_ION_REACTION,
        relation_type="related",
        unit_id=UNIT_ION_INFERENCE,
        evidence_level="semantic_derived",
    )
    relation2_id = relation2["relation_id"]
    rejected = review.reject_relation(
        relation2_id,
        reason="source text does not directly relate these endpoints",
        unit_id=UNIT_ION_INFERENCE,
    )
    assert rejected["status"] == "rejected"
    assert rejected["evidence"]["decision"] == "rejected"
    assert rejected["evidence"]["reason"] == "source text does not directly relate these endpoints"
    assert store.get_relation(relation2_id)["status"] == "rejected"
    with pytest.raises(KnowledgeEvolutionError):
        review.confirm_relation(relation2_id, unit_id=UNIT_ION_INFERENCE)
    # invalid relation status is rejected
    with pytest.raises(KnowledgeEvolutionError, match="invalid relation status"):
        store.set_relation_status(relation2_id, "promoted", actor=REVIEW_ACTOR, evidence={"x": 1})


def test_unconfirmed_candidate_endpoint_blocks_relation_confirmation(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = _store(tmp_path, source)
    ingestion = _ingest(store, source)
    review = _review(store, source)
    node_id = ingestion.propose_node_from_unit(
        UNIT_ELECTRON_BRIDGE,
        canonical_name="电子转移的表示方法",
        subject="化学",
        local_key="electron-transfer-methods",
    )["node_id"]
    relation = ingestion.propose_relation_from_unit(
        source_node_id=node_id,
        target_node_id=BASELINE_REDOX,
        relation_type="related",
        unit_id=UNIT_ELECTRON_BRIDGE,
        evidence_level="semantic_derived",
    )
    events_before = len(store.list_events())
    with pytest.raises(KnowledgeEvolutionError, match="relation endpoint is not confirmed"):
        review.confirm_relation(relation["relation_id"], unit_id=UNIT_ELECTRON_BRIDGE)
    assert len(store.list_events()) == events_before
    assert store.get_relation(relation["relation_id"])["status"] == "candidate"
    # Confirming the endpoint first unblocks the relation confirmation.
    review.confirm_node(node_id, unit_id=UNIT_ELECTRON_BRIDGE)
    confirmed = review.confirm_relation(relation["relation_id"], unit_id=UNIT_ELECTRON_BRIDGE)
    assert confirmed["status"] == "confirmed"
    assert store.get_relation(relation["relation_id"])["status"] == "confirmed"


def test_relationship_rollback_preserves_history_and_dependency_order(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = _store(tmp_path, source)
    ingestion = _ingest(store, source)
    review = _review(store, source)
    relation = ingestion.propose_relation_from_unit(
        source_node_id=BASELINE_REDOX,
        target_node_id=BASELINE_ION_REACTION,
        relation_type="related",
        unit_id=UNIT_REDOX_FEATURE,
        evidence_level="semantic_derived",
    )
    relation_id = relation["relation_id"]
    confirmed = review.confirm_relation(relation_id, unit_id=UNIT_REDOX_FEATURE)
    # Rolling back the proposal while a status decision exists is blocked.
    with pytest.raises(KnowledgeEvolutionError, match="active dependent events"):
        review.rollback(relation["event"]["event_id"], reason="remove")
    rolled = review.rollback(confirmed["event_id"], reason="revoke relation confirmation")
    assert store.get_relation(relation_id)["status"] == "candidate"
    removed = review.rollback(relation["event"]["event_id"], reason="remove candidate relation")
    assert store.get_relation(relation_id) is None
    ops = [e["op"] for e in store.list_events()]
    assert "relation_added" in ops and "relation_status_changed" in ops
    assert ops.count("rollback") == 2
    assert any(e["event_id"] == confirmed["event_id"] for e in store.list_events())
    assert any(e["event_id"] == relation["event"]["event_id"] for e in store.list_events())
    assert any(e["event_id"] == rolled["event_id"] for e in store.list_events())
    with pytest.raises(KnowledgeEvolutionError):
        review.rollback(confirmed["event_id"], reason="again")
    with pytest.raises(KnowledgeEvolutionError):
        review.rollback(removed["event_id"], reason="not a rollback target")


def test_node_confirmation_rollback_blocked_by_confirmed_relation(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = _store(tmp_path, source)
    ingestion = _ingest(store, source)
    review = _review(store, source)
    node_id = ingestion.propose_node_from_unit(
        UNIT_ELECTRON_BRIDGE,
        canonical_name="电子转移的表示方法",
        subject="化学",
        local_key="electron-transfer-methods",
    )["node_id"]
    node_confirm = review.confirm_node(node_id, unit_id=UNIT_ELECTRON_BRIDGE)
    relation = ingestion.propose_relation_from_unit(
        source_node_id=node_id,
        target_node_id=BASELINE_REDOX,
        relation_type="related",
        unit_id=UNIT_ELECTRON_BRIDGE,
        evidence_level="semantic_derived",
    )
    relation_confirm = review.confirm_relation(relation["relation_id"], unit_id=UNIT_ELECTRON_BRIDGE)
    with pytest.raises(KnowledgeEvolutionError, match="active dependent events"):
        review.rollback(node_confirm["event_id"], reason="demote confirmed node")
    # Safe recovery order: relation confirmation -> relation -> node confirmation.
    review.rollback(relation_confirm["event_id"], reason="revoke relation")
    review.rollback(relation["event"]["event_id"], reason="remove relation")
    review.rollback(node_confirm["event_id"], reason="revoke node confirmation")
    assert store.get_node(node_id)["status"] == "candidate"
    assert store.get_relation(relation["relation_id"]) is None
    assert any(e["event_id"] == node_confirm["event_id"] for e in store.list_events())


def test_complete_real_material_workflow(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = _store(tmp_path, source)
    ingestion = _ingest(store, source)
    review = _review(store, source)
    manifest_before = store.canonical.manifest["baseline"]["manifest_sha256"]
    baseline_nodes = {node_id: node.get("status") for node_id, node in store.canonical.nodes.items()}
    version_start = store.version()
    node_result = ingestion.propose_node_from_unit(
        UNIT_ELECTRON_BRIDGE,
        canonical_name="电子转移的表示方法",
        subject="化学",
        local_key="electron-transfer-methods",
        description="候选：来自真实教辅材料第 17 页。",
    )
    node_id = node_result["node_id"]
    # 1) pending candidate, provenance retained, not auto-confirmed
    assert store.get_node(node_id)["status"] == "candidate"
    assert store.get_node(node_id)["source"]["source_document_id"] == source.source_document_id
    # 2) authorized confirmation via trusted boundary
    review.confirm_node(node_id, unit_id=UNIT_ELECTRON_BRIDGE, note="real-material-demo")
    # 3) additive content from the real segment
    content = ingestion.propose_content_from_unit(
        node_id,
        UNIT_ELECTRON_BRIDGE,
        body="氧化还原反应中电子转移可用双线桥法或单线桥法表示。",
        content_key="electron-transfer-representation-body",
    )
    # 4) proposed + confirmed semantic relationship to an existing baseline node
    relation = ingestion.propose_relation_from_unit(
        source_node_id=node_id,
        target_node_id=BASELINE_REDOX,
        relation_type="related",
        unit_id=UNIT_ELECTRON_BRIDGE,
        evidence_level="semantic_derived",
    )
    review.confirm_relation(relation["relation_id"], unit_id=UNIT_ELECTRON_BRIDGE)
    # 5) readback
    canonical = store.get_node(node_id)
    assert canonical["status"] == "confirmed"
    assert canonical["contents"][0]["content_id"] == content["content_id"]
    assert store.get_relation(relation["relation_id"])["status"] == "confirmed"
    # 6) version + journal history
    assert store.version() != version_start
    ops = [e["op"] for e in store.list_events()]
    assert ops == [
        "node_created",
        "node_status_changed",
        "content_added",
        "relation_added",
        "relation_status_changed",
    ]
    # 7) repeat execution is safe: same node rejected, same content idempotent
    with pytest.raises(KnowledgeEvolutionError, match="already exists"):
        ingestion.propose_node_from_unit(
            UNIT_ELECTRON_BRIDGE,
            canonical_name="电子转移的表示方法",
            subject="化学",
            local_key="electron-transfer-methods",
        )
    repeat_content = ingestion.propose_content_from_unit(
        node_id,
        UNIT_ELECTRON_BRIDGE,
        body="氧化还原反应中电子转移可用双线桥法或单线桥法表示。",
        content_key="electron-transfer-representation-body",
    )
    assert repeat_content["event"]["event_id"] == content["event"]["event_id"]
    assert len([e for e in store.list_events() if e["op"] == "node_created"]) == 1
    # 8) original canonical baseline remains unchanged
    assert store.stats()["baseline_nodes"] == 7230
    assert store.stats()["baseline_manifest_unchanged"] is True
    assert store.canonical.manifest["baseline"]["manifest_sha256"] == manifest_before
    for node_key, status in baseline_nodes.items():
        assert store.get_node(node_key)["status"] == status
    assert store.get_node(BASELINE_REDOX)["status"] == "candidate"
