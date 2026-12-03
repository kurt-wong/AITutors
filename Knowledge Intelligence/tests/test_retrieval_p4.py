"""P4 retrieval contract/status/composite regression tests."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Knowledge Intelligence"))

from Retrieval.contracts import RetrievalRequest  # noqa: E402
from Retrieval.indexer import DB_PATH, connect, verify_index  # noqa: E402
from Retrieval.service import classify_intent, retrieve  # noqa: E402

pytestmark = pytest.mark.skipif(not DB_PATH.exists(), reason="derived index not built")


def test_index_has_three_source_types_and_no_unpublished_qcore():
    v = verify_index()
    assert v["status"] == "ok"
    assert v["unpublished_qcore"] == 0
    assert set(v["counts"]) == {"qcore_question", "teaching_material", "knowledge_node"}
    assert v["counts"]["qcore_question"] == 169


def test_contract_returns_identity_status_and_evidence():
    r = retrieve(RetrievalRequest(query="找几道抛物线焦点数学题", subject="数学",
                                  intent="question_search", top_k=3))
    assert r.hits
    h = r.hits[0]
    assert h.source_type == "qcore_question"
    assert h.source_id and h.source_revision
    assert h.evidence_refs
    assert h.eligible_for_generation is True


def test_unpublished_negative_and_leakage_zero():
    r = retrieve(RetrievalRequest(query="量子纠缠 高中物理", subject="物理",
                                  intent="question_search",
                                  source_types=("qcore_question",), top_k=5))
    assert r.hits == []
    assert all(h.eligible_for_generation for h in r.hits)


def test_needs_review_is_hidden_by_default_and_marked_when_allowed():
    q = "氧化还原反应 特征 本质"
    hidden = retrieve(RetrievalRequest(query=q, source_types=("teaching_material",), top_k=5))
    assert all(h.eligible_for_generation for h in hidden.hits)
    shown = retrieve(RetrievalRequest(query=q, source_types=("teaching_material",),
                                      top_k=5, allow_auxiliary=True))
    aux = [h for h in shown.hits if not h.eligible_for_generation]
    assert aux, "expected at least one needs_review teaching unit"
    assert all(h.exclusion_reason for h in aux)


def test_composite_parent_child_metadata_survives_index():
    c = connect()
    try:
        row = c.execute(
            "select metadata from documents where source_type='qcore_question' limit 50"
        ).fetchall()
    finally:
        c.close()
    # no source text is rewritten; at least one indexed question must expose a
    # parent/child body tuple from the Student API.
    found = False
    for (raw,) in row:
        bodies = json.loads(raw).get("bodies") or []
        if any(b.get("subs") for b in bodies):
            found = True
            break
    assert found


def test_kfc_candidate_tier_gate():
    c = connect()
    try:
        # V0.1 consumer_contract: fact may be cited; explanation is teaching-aid
        # only.  The derived projection must not flip explanation to formal.
        explanation = c.execute(
            "select count(*) from documents where source_type='knowledge_node' "
            "and trust_level='kfc_explanation'"
        ).fetchone()[0]
        bad = c.execute(
            "select count(*) from documents where trust_level='kfc_explanation' "
            "and eligible=1"
        ).fetchone()[0]
    finally:
        c.close()
    assert explanation > 0
    assert bad == 0


def test_intent_routes_are_deterministic():
    assert classify_intent("找几道数学题") == "question_search"
    assert classify_intent("什么是氧化还原反应") == "knowledge_explanation"
    assert classify_intent("这段内容来自哪本书") == "source_lookup"
