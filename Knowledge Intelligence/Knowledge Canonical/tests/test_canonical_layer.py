"""Semantic-model and integration tests for the canonical knowledge layer."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from knowledge_canonical import CanonicalStore
from knowledge_canonical.builder import BASELINE_MANIFEST_SHA256, build, check


@pytest.fixture(scope="module")
def store() -> CanonicalStore:
    return CanonicalStore()


def _all_relations(store, canonical_type=None):
    values = list(store.relations.values())
    if canonical_type:
        values = [r for r in values if r["canonical_relation_type"] == canonical_type]
    return values


def test_manifest_is_the_accepted_baseline_and_files_match(store):
    manifest = store.manifest
    assert manifest["baseline"]["manifest_sha256"] == BASELINE_MANIFEST_SHA256
    assert manifest["baseline"]["version"] == "V0.1-usable"
    assert manifest["counts"]["nodes"] == 7230
    assert manifest["counts"]["relations"] == 5056
    assert manifest["counts"]["contents"] == 12744
    import hashlib

    for name, meta in manifest["files"].items():
        digest = hashlib.sha256((store.root / name).read_bytes()).hexdigest()
        assert digest == meta["sha256"], name


def test_counts_and_canonical_relation_types(store):
    assert len(store.nodes) == 7230
    assert len(store.relations) == 5056
    types = {}
    for relation in store.relations.values():
        types[relation["canonical_relation_type"]] = types.get(relation["canonical_relation_type"], 0) + 1
    assert types == {"contains": 1781, "is_a": 313, "prerequisite": 90, "related": 2872}


def test_status_is_never_promoted(store):
    statuses = {node["status"] for node in store.nodes.values()}
    assert statuses == {"candidate", "uncertain", "unresolved"}
    assert "confirmed" not in statuses
    assert {relation["status"] for relation in store.relations.values()} == {"candidate"}


def test_prerequisite_is_source_evidenced_but_never_path_eligible(store):
    prerequisites = _all_relations(store, "prerequisite")
    assert len(prerequisites) == 90
    assert all(r["evidence_level"] == "source_evidence" for r in prerequisites)
    assert all(r["direction_review_required"] for r in prerequisites)
    assert all(not r["path_eligible"] for r in prerequisites)
    assert store.prerequisite_edges() == []
    assert store.stats()["path_eligible_relations"] == 0


def test_prerequisite_has_no_cycle(store):
    graph = {}
    for relation in _all_relations(store, "prerequisite"):
        graph.setdefault(relation["canonical_source_node_id"], []).append(
            relation["canonical_target_node_id"]
        )
    color = {}

    def visit(node):
        color[node] = 1
        for nxt in graph.get(node, []):
            if color.get(nxt) == 1:
                return True
            if color.get(nxt, 0) == 0 and visit(nxt):
                return True
        color[node] = 2
        return False

    assert not any(visit(node) for node in list(graph) if color.get(node, 0) == 0)


def test_semantic_derived_relations_are_never_path_or_prerequisite(store):
    derived = [r for r in store.relations.values() if r["evidence_level"] == "semantic_derived"]
    assert len(derived) == 298
    assert {r["canonical_relation_type"] for r in derived} <= {"related", "contains", "is_a"}
    assert all(r["canonical_relation_type"] != "prerequisite" for r in derived)
    assert all(r["consumer_use_baseline"] == ["related"] for r in derived)
    assert all(not r["path_eligible"] for r in derived)


def test_derived_contains_is_not_structural_by_default(store):
    source_pairs = {
        (r["canonical_source_node_id"], r["canonical_target_node_id"])
        for r in store.relations.values()
        if r["canonical_relation_type"] == "contains" and r["evidence_level"] == "source_evidence"
    }
    sample = next(
        r
        for r in store.relations.values()
        if r["canonical_relation_type"] == "contains"
        and r["evidence_level"] == "semantic_derived"
        and (r["canonical_source_node_id"], r["canonical_target_node_id"]) not in source_pairs
    )
    parent = sample["canonical_source_node_id"]
    child = sample["canonical_target_node_id"]
    assert child not in [item["node_id"] for item in store.children(parent)]
    assert child in [item["node_id"] for item in store.children(parent, include_derived=True)]


def test_part_of_becomes_contains_parent_to_child(store):
    sample = next(
        r
        for r in store.relations.values()
        if r["original_relation_type"] == "part_of" and r["evidence_level"] == "source_evidence"
    )
    assert sample["canonical_relation_type"] == "contains"
    assert sample["canonical_source_node_id"] == sample["target_node_id"]
    assert sample["canonical_target_node_id"] == sample["source_node_id"]
    parent = sample["canonical_source_node_id"]
    child = sample["canonical_target_node_id"]
    assert any(item["node_id"] == child for item in store.children(parent))
    assert any(item["node_id"] == parent for item in store.parents(child))


def test_has_part_keeps_direction(store):
    sample = next(r for r in store.relations.values() if r["original_relation_type"] == "has_part")
    assert sample["canonical_relation_type"] == "contains"
    assert sample["canonical_source_node_id"] == sample["source_node_id"]
    assert sample["canonical_target_node_id"] == sample["target_node_id"]


def test_node_lookup_returns_definition_and_source(store):
    node_id = next(iter(store.nodes))
    node = store.get_node(node_id)
    assert node["definition"]
    assert node["scope"]
    assert node["source_version"] == "V0.1-usable"
    identity = store.canonical_to_original(node_id)
    assert identity["canonical_node_id"] == identity["original_node_id"] == node_id
    sources = store.sources(node_id)
    assert sources["baseline_manifest_sha256"] == BASELINE_MANIFEST_SHA256
    assert sources["source_record"]["line"] >= 1
    assert store.get_node("kfch:不存在:0000") is None


def test_same_name_nodes_are_returned_together_not_merged(store):
    counts = {}
    for node in store.nodes.values():
        counts.setdefault(node["canonical_name"], []).append(node["node_id"])
    name, node_ids = next((name, ids) for name, ids in counts.items() if len(ids) > 1)
    hits = store.resolve_name(name)
    hit_ids = {hit["node_id"] for hit in hits}
    assert set(node_ids) <= hit_ids
    assert len(node_ids) > 1
    assert len(set(node_ids)) == len(node_ids)


def test_multi_source_identity_and_provenance_are_preserved(store):
    # Each formal node has exactly one source_ref and one provenance row; where
    # the baseline merged multiple source objects, merged_from retains them.
    merged = [n for n in store.nodes.values() if n.get("merged_from")]
    assert len(merged) == 50
    node = merged[0]
    node_id = node["node_id"]
    assert node["merged_from"]
    sources = store.sources(node_id, include_provenance=True)
    assert sources["source_refs"]
    assert len(sources["provenance"]) == 1
    assert sources["provenance"][0]["entity_type"] == "knowledge_node"
    assert sources["provenance"][0]["entity_id"] == node_id


def test_alias_lookup_returns_all_matches(store):
    node = next(n for n in store.nodes.values() if n.get("aliases"))
    hits = store.resolve_name(node["aliases"][0], subject=node["subject"])
    assert hits and any(hit["node_id"] == node["node_id"] for hit in hits)
    assert all("node" in hit for hit in hits)
    assert store.resolve_name("") == []


def test_contents_are_read_from_baseline_by_node(store):
    # First content row gives a node that must have at least one content.
    baseline = Path(store.manifest["baseline"]["path"])
    first = None
    for path in (baseline / "knowledge_contents").glob("*.jsonl"):
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    first = json.loads(line)
                    break
        if first:
            break
    node_id = first["related_node_ids"][0]
    rows = store.contents_for_node(node_id)
    assert any(row["content_id"] == first["content_id"] for row in rows)
    assert all(row["consumer_tier"] in {"fact", "explanation"} for row in rows)


def test_quarantine_nodes_never_enter_canonical_layer(store):
    baseline = Path(store.manifest["baseline"]["path"])
    quarantined = set()
    for path in (baseline / "quarantine").glob("*.jsonl"):
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                row = json.loads(line)
                if row.get("entity_type") == "knowledge_node" and row.get("node_id"):
                    quarantined.add(row["node_id"])
    assert quarantined
    assert not (quarantined & set(store.nodes))


def test_relation_evidence_is_read_back_from_baseline(store):
    relation = next(
        r for r in store.relations.values() if r["evidence_level"] == "source_evidence"
    )
    evidence = store.relation_evidence(relation["relation_id"])
    assert evidence["evidence_level"] == "source_evidence"
    assert evidence["evidence_refs"]
    assert evidence["source_record_sha256"] == relation["definition_source"]["record_sha256"]


def test_qcore_mapping_resolves_and_revision_is_enforced(store):
    mapping = store.question_nodes("0354e2c6-fbf9-4a60-8e5b-056dcd7b8fe9")
    assert mapping["available"] and mapping["nodes"]
    assert {n["role"] for n in mapping["nodes"]} <= {"primary", "secondary", "supporting"}
    assert all(n["resolved"] for n in mapping["nodes"])
    revision = mapping["revision_id"]
    scope = store.learning_evidence_scope("0354e2c6-fbf9-4a60-8e5b-056dcd7b8fe9", revision)
    assert scope["available"] and scope["nodes"]
    mismatch = store.learning_evidence_scope(
        "0354e2c6-fbf9-4a60-8e5b-056dcd7b8fe9", "00000000-0000-4000-8000-000000000000"
    )
    assert mismatch["available"] is False
    assert mismatch["reason"] == "revision_mismatch"
    missing = store.learning_evidence_scope("not-a-question", "r")
    assert missing["available"] is False
    assert missing["reason"] == "no_mapping_row"


def test_manifest_records_qcore_mapping_compatibility(store):
    mapping = store.manifest["qcore_mapping"]
    assert mapping["rows"] == 169
    assert mapping["mapped_questions"] == 162
    assert mapping["no_match_questions"] == 7
    assert mapping["distinct_node_ids"] == mapping["distinct_resolved"] == 283
    assert mapping["unresolved_sample"] == []


def test_layer_validate_is_clean(store):
    result = store.validate()
    assert result["ok"], result["errors"]


def test_build_is_deterministic(tmp_path):
    result = check()
    assert result["match"] is True
    rebuilt = build(tmp_path)
    assert rebuilt["counts"]["nodes"] == 7230
    assert rebuilt["files"]["canonical_nodes.jsonl"]["rows"] == 7230
    assert rebuilt["files"]["canonical_relations.jsonl"]["rows"] == 5056
    assert rebuilt["baseline"]["verified"] is True
    assert rebuilt["baseline"]["manifest_sha256"] == BASELINE_MANIFEST_SHA256
