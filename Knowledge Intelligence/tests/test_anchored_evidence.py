"""Anchored-evidence tests: extraction, deterministic verification, v0.3 semantics."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "Knowledge Canonical"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from knowledge_intelligence.anchors import extract_anchors, quote_from_anchor  # noqa: E402
from knowledge_intelligence.anchored import validate_kr_v03, validate_qkm_v03  # noqa: E402


def test_extract_anchors_are_exact_offsets():
    text = "第一句是证据。第二句也是证据！\n第三句。"
    anchors = extract_anchors(text)
    assert anchors
    for anchor in anchors:
        assert text[anchor["start"] : anchor["end"]] == anchor["text"]
        assert anchor["text"] in text


def test_paraphrase_is_not_an_anchor():
    text = "原文说：渗透作用需要半透膜。"
    anchors = extract_anchors(text)
    paraphrased = "渗透作用必须有半透膜"
    assert all(anchor["text"] != paraphrased for anchor in anchors)
    with pytest.raises(ValueError):
        quote_from_anchor(anchors, "A999")


def test_cross_segment_text_is_not_a_single_anchor():
    text = "第一段证据。第二段证据。"
    anchors = extract_anchors(text)
    combined = anchors[0]["text"] + anchors[1]["text"]
    assert all(anchor["text"] != combined for anchor in anchors)


def _kr_target(rid="r1"):
    text = "渗透作用需要半透膜。半透膜两侧有浓度差。"
    anchors = extract_anchors(text)
    return {
        "relation_id": rid,
        "source_node_id": "n1",
        "target_node_id": "n2",
        "evidence_level": "source_evidence",
        "prior_status": "needs_review",
        "anchors": anchors,
    }, anchors


def _kr_output(rid="r1", decision="rule_accepted_prerequisite", anchor_ids=None, confidence="high"):
    return {
        "relation_id": rid,
        "decision": decision,
        "suggested_relation_type": "prerequisite" if decision.startswith("rule_accepted") else "none",
        "direction": "source_is_prerequisite_of_target" if decision == "rule_accepted_prerequisite" else "not_applicable",
        "rule_ids": ["KR-2.1"],
        "reason": "test",
        "evidence_anchor_ids": anchor_ids if anchor_ids is not None else ["A1"],
        "confidence_level": confidence,
        "abstain": False,
    }


def test_kr_accepts_only_with_anchor_and_builds_exact_quote():
    target, anchors = _kr_target()
    result = validate_kr_v03([target], [_kr_output(anchor_ids=["A1"])], {"n1": {}, "n2": {}}, [])
    row = result["outputs"][0]
    assert row["decision"] == "rule_accepted_prerequisite"
    assert row["evidence_quote"] == anchors[0]["text"]
    assert row["evidence_verified"] is True
    assert row["path_eligible"] is True


def test_kr_without_anchor_is_needs_review():
    target, _ = _kr_target()
    result = validate_kr_v03([target], [_kr_output(anchor_ids=[])], {"n1": {}, "n2": {}}, [])
    row = result["outputs"][0]
    assert row["decision"] == "needs_review"
    assert row["evidence_verified"] is False


def test_kr_unknown_anchor_is_rejected():
    target, _ = _kr_target()
    result = validate_kr_v03([target], [_kr_output(anchor_ids=["A999"])], {"n1": {}, "n2": {}}, [])
    row = result["outputs"][0]
    assert row["decision"] == "needs_review"
    assert result["errors"]


def test_kr_low_confidence_downgraded():
    target, _ = _kr_target()
    result = validate_kr_v03([target], [_kr_output(confidence="low")], {"n1": {}, "n2": {}}, [])
    assert result["outputs"][0]["decision"] == "needs_review"


def test_kr_wrong_direction_downgraded():
    target, _ = _kr_target()
    output = _kr_output()
    output["direction"] = "reverse_suspected"
    result = validate_kr_v03([target], [output], {"n1": {}, "n2": {}}, [])
    assert result["outputs"][0]["decision"] == "needs_review"


def test_kr_cycle_with_prior_accepted_edges_downgraded():
    target, _ = _kr_target()
    result = validate_kr_v03(
        [target], [_kr_output()], {"n1": {}, "n2": {}}, [("n2", "n1")]
    )
    assert result["outputs"][0]["decision"] == "needs_review"
    assert result["cycle_edges"]


def _qkm_target(qid="q1"):
    text = "已知函数 f(x)=x^2，求 f(1) 的值。答案：1"
    anchors = extract_anchors(text)
    return {
        "question_id": qid,
        "revision_id": "rev1",
        "subject": "数学",
        "input_sha256": "hash1",
        "text": text,
        "anchors": anchors,
        "candidate_node_ids": ["n1", "n2"],
    }, anchors


def _qkm_output(qid="q1", status="rule_accepted", anchor_ids=None, node="n1", role="primary", confidence="high"):
    return {
        "question_id": qid,
        "revision_id": "rev1",
        "input_sha256": "hash1",
        "status": status,
        "mappings": (
            [
                {
                    "node_id": node,
                    "role": role,
                    "reason": "core function evaluation",
                    "evidence_anchor_ids": anchor_ids or ["A1"],
                    "confidence_level": confidence,
                    "rule_ids": ["QKM-3.1"],
                }
            ]
            if status != "no_match"
            else []
        ),
        "reason": "test",
        "abstain": False,
    }


def test_qkm_accepts_verbatim_anchor():
    target, anchors = _qkm_target()
    result = validate_qkm_v03([target], [_qkm_output()], {"n1": {"subject": "数学"}, "n2": {"subject": "数学"}})
    row = result["outputs"][0]
    assert row["status"] == "rule_accepted"
    assert row["mappings"][0]["evidence_quote"] == anchors[0]["text"]


def test_qkm_unknown_node_is_rejected():
    target, _ = _qkm_target()
    result = validate_qkm_v03(
        [target], [_qkm_output(node="n9")], {"n1": {"subject": "数学"}, "n2": {"subject": "数学"}}
    )
    assert result["outputs"][0]["status"] == "needs_review"
    assert not result["outputs"][0]["mappings"]


def test_qkm_missing_anchor_is_rejected():
    target, _ = _qkm_target()
    output = _qkm_output()
    output["mappings"][0]["evidence_anchor_ids"] = []
    result = validate_qkm_v03([target], [output], {"n1": {"subject": "数学"}, "n2": {"subject": "数学"}})
    assert result["outputs"][0]["status"] == "needs_review"


def test_qkm_revision_or_hash_mismatch_invalid():
    target, _ = _qkm_target()
    output = _qkm_output()
    output["revision_id"] = "rev2"
    result = validate_qkm_v03([target], [output], {"n1": {"subject": "数学"}, "n2": {"subject": "数学"}})
    assert result["outputs"][0]["status"] == "invalid"


def test_qkm_role_order_violation_downgraded():
    target, _ = _qkm_target()
    output = _qkm_output()
    output["mappings"] = [
        {
            "node_id": "n2",
            "role": "supporting",
            "reason": "support",
            "evidence_anchor_ids": ["A1"],
            "confidence_level": "high",
            "rule_ids": ["QKM-3.3"],
        },
        {
            "node_id": "n1",
            "role": "primary",
            "reason": "core",
            "evidence_anchor_ids": ["A1"],
            "confidence_level": "high",
            "rule_ids": ["QKM-3.1"],
        },
    ]
    result = validate_qkm_v03([target], [output], {"n1": {"subject": "数学"}, "n2": {"subject": "数学"}})
    assert result["outputs"][0]["status"] == "needs_review"


def test_qkm_no_match_with_mappings_is_needs_review():
    target, _ = _qkm_target()
    output = _qkm_output()
    output["status"] = "no_match"
    result = validate_qkm_v03([target], [output], {"n1": {"subject": "数学"}, "n2": {"subject": "数学"}})
    assert result["outputs"][0]["status"] == "needs_review"
