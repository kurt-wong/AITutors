"""Rulebook, asset-index, and deterministic-validation tests (no model calls)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from knowledge_intelligence.assets import read_json, sha256_file
from knowledge_intelligence.validation import validate_mappings, validate_relations

ROOT = Path(__file__).resolve().parents[1]
KC = ROOT / "Knowledge Canonical"


def _nodes():
    return {
        "n1": {"node_id": "n1", "subject": "数学"},
        "n2": {"node_id": "n2", "subject": "数学"},
        "n3": {"node_id": "n3", "subject": "数学"},
    }


def _relation_inputs():
    return [
        {
            "relation_id": "r1",
            "source_node_id": "n1",
            "target_node_id": "n2",
            "evidence_level": "source_evidence",
            "evidence_refs": [{"page": 1, "evidence_quote": "A 是 B 的基础"}],
        },
        {
            "relation_id": "r2",
            "source_node_id": "n2",
            "target_node_id": "n1",
            "evidence_level": "source_evidence",
            "evidence_refs": [{"page": 2, "evidence_quote": "B 是 A 的基础"}],
        },
    ]


def _relation_output(rid, source, target, decision, confidence="high", quote="A 是 B 的基础"):
    return {
        "relation_id": rid,
        "source_node_id": source,
        "target_node_id": target,
        "decision": decision,
        "suggested_relation_type": "prerequisite" if decision.startswith("rule_accepted") else "none",
        "direction": "source_is_prerequisite_of_target" if decision == "rule_accepted_prerequisite" else "not_applicable",
        "rule_ids": ["KR-2.1"],
        "reason": "test",
        "evidence_quote": quote,
        "confidence_level": confidence,
        "abstain": False,
    }


def test_rulebooks_are_versioned_and_complete():
    for rel, version, decisions_key in (
        ("Knowledge Relations/rulebooks/KR-RULEBOOK-0.2.json", "KR-0.2", "allowed_decisions"),
        ("Question Mapping/rulebooks/QKM-RULEBOOK-0.2.json", "QKM-0.2", "allowed_status"),
    ):
        payload = read_json(ROOT / rel)
        assert payload["rulebook_version"] == version
        assert payload[decisions_key]
        assert payload["rules"]
        assert all(rule.get("id") and rule.get("text") for rule in payload["rules"])


def test_asset_index_hashes_match_files():
    index = read_json(ROOT / "manifests" / "asset_index.json")
    kf = index["assets"]["knowledge_foundation"]["manifest_sha256"]
    assert kf == "56076aee5556b3dcdc4dc5d4c3e9e4a3597ce306481333c43d92d4a4df4598ea"
    kfc = index["assets"]["knowledge_canonical"]["manifest_sha256"]
    assert kfc == sha256_file(KC / "manifest.json")
    assert index["assets"]["knowledge_relations"]["rulebook_hash"] == sha256_file(
        ROOT / "Knowledge Relations" / "rulebooks" / "KR-RULEBOOK-0.2.json"
    )
    assert index["assets"]["question_mapping"]["rulebook_hash"] == sha256_file(
        ROOT / "Question Mapping" / "rulebooks" / "QKM-RULEBOOK-0.2.json"
    )


def test_kfc_migrated_asset_is_unchanged():
    manifest = read_json(KC / "manifest.json")
    assert manifest["counts"]["nodes"] == 7230
    assert manifest["counts"]["relations"] == 5056
    assert manifest["baseline"]["manifest_sha256"] == (
        "56076aee5556b3dcdc4dc5d4c3e9e4a3597ce306481333c43d92d4a4df4598ea"
    )
    nodes = sum(1 for _ in (KC / "canonical_nodes.jsonl").open(encoding="utf-8"))
    relations = sum(1 for _ in (KC / "canonical_relations.jsonl").open(encoding="utf-8"))
    assert (nodes, relations) == (7230, 5056)


def test_relation_accepts_valid_prerequisite():
    result = validate_relations(_relation_inputs(), [_relation_output("r1", "n1", "n2", "rule_accepted_prerequisite")], _nodes())
    row = result["outputs"][0]
    assert row["decision"] == "rule_accepted_prerequisite"
    assert row["path_eligible"] is True


def test_relation_low_confidence_is_downgraded():
    result = validate_relations(
        _relation_inputs(),
        [_relation_output("r1", "n1", "n2", "rule_accepted_prerequisite", confidence="low")],
        _nodes(),
    )
    row = result["outputs"][0]
    assert row["decision"] == "needs_review"
    assert row["path_eligible"] is False


def test_relation_quote_must_be_verbatim():
    result = validate_relations(
        _relation_inputs(),
        [_relation_output("r1", "n1", "n2", "rule_accepted_prerequisite", quote="not in evidence")],
        _nodes(),
    )
    assert result["outputs"][0]["decision"] == "needs_review"


def test_relation_semantic_derived_cannot_be_prerequisite():
    inputs = _relation_inputs()[:1]
    inputs[0]["evidence_level"] = "semantic_derived"
    result = validate_relations(
        inputs, [_relation_output("r1", "n1", "n2", "rule_accepted_prerequisite")], _nodes()
    )
    assert result["outputs"][0]["decision"] == "needs_review"


def test_relation_cycle_is_downgraded():
    outputs = [
        _relation_output("r1", "n1", "n2", "rule_accepted_prerequisite"),
        _relation_output(
            "r2", "n2", "n1", "rule_accepted_prerequisite", quote="B 是 A 的基础"
        ),
    ]
    result = validate_relations(_relation_inputs(), outputs, _nodes())
    assert result["cycle_edges"]
    assert all(row["decision"] == "needs_review" for row in result["outputs"])
    assert result["ok"] is False


def test_relation_missing_output_is_unresolved_and_incomplete():
    result = validate_relations(_relation_inputs(), [], _nodes())
    assert result["missing_outputs"] == 2
    assert all(row["decision"] == "unresolved" for row in result["outputs"])
    assert result["ok"] is False


def _mapping_inputs():
    return [
        {
            "question_id": "q1",
            "revision_id": "rev1",
            "subject": "数学",
            "input_sha256": "hash1",
            "text": "已知函数 f(x)=x^2，求 f(1) 的值。答案：1",
            "candidate_node_ids": ["n1", "n2"],
        }
    ]


def _mapping_output(mappings, status="rule_accepted", qid="q1", rev="rev1", sha="hash1"):
    return {
        "question_id": qid,
        "revision_id": rev,
        "input_sha256": sha,
        "status": status,
        "mappings": mappings,
        "reason": "test",
        "abstain": False,
    }


def _mapping(node="n1", role="primary", quote="求 f(1) 的值", confidence="high"):
    return {
        "node_id": node,
        "role": role,
        "reason": "core function evaluation",
        "evidence_quote": quote,
        "confidence_level": confidence,
        "rule_ids": ["QKM-3.1"],
    }


def test_mapping_accepts_valid_primary():
    result = validate_mappings(
        _mapping_inputs(), [_mapping_output([_mapping()])], _nodes()
    )
    assert result["outputs"][0]["status"] == "rule_accepted"
    assert result["outputs"][0]["mappings"][0]["role"] == "primary"


def test_mapping_rejects_unknown_node():
    result = validate_mappings(
        _mapping_inputs(), [_mapping_output([_mapping(node="n9")])], _nodes()
    )
    assert result["outputs"][0]["status"] == "needs_review"
    assert not result["outputs"][0]["mappings"]


def test_mapping_rejects_non_verbatim_quote():
    result = validate_mappings(
        _mapping_inputs(), [_mapping_output([_mapping(quote="not in question")])], _nodes()
    )
    assert result["outputs"][0]["status"] == "needs_review"


def test_mapping_low_confidence_downgrades():
    result = validate_mappings(
        _mapping_inputs(), [_mapping_output([_mapping(confidence="low")])], _nodes()
    )
    assert result["outputs"][0]["status"] == "needs_review"


def test_mapping_no_match_must_be_empty():
    result = validate_mappings(
        _mapping_inputs(), [_mapping_output([_mapping()], status="no_match")], _nodes()
    )
    assert result["outputs"][0]["status"] == "needs_review"


def test_mapping_revision_or_hash_mismatch_is_invalid():
    result = validate_mappings(
        _mapping_inputs(),
        [_mapping_output([_mapping()], rev="rev2", sha="other")],
        _nodes(),
    )
    assert result["outputs"][0]["status"] == "invalid"
    assert result["outputs"][0]["mappings"] == []


def test_mapping_role_order_is_enforced():
    mappings = [_mapping(role="supporting"), _mapping(role="primary")]
    result = validate_mappings(_mapping_inputs(), [_mapping_output(mappings)], _nodes())
    assert result["outputs"][0]["status"] == "needs_review"


def test_mapping_missing_output_is_incomplete():
    result = validate_mappings(_mapping_inputs(), [], _nodes())
    assert result["missing_outputs"] == 1
    assert result["ok"] is False
