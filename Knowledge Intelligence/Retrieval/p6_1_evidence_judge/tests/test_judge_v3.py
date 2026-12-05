"""Validation tests for Evidence Judge v3 (E1 = RELATED_EXPANSION, no network)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import judge_v3  # noqa: E402

PROMPT = "v3"
SAMPLE = {
    "sample_id": "S09", "subject": "政治", "query": "人民代表大会制度",
    "evidence": [
        {"source_id": "u1", "material_id": "m1", "pdf_page": 31,
         "trust_status": "eligible",
         "text": "毛泽东思想是马克思列宁主义基本原理同中国具体实际相结合的产物。"},
    ],
}


def out(**kw):
    base = {
        "sample_id": "S09", "assessment": "RELATED_EXPANSION",
        "relevance_basis": {"source_id": "u1",
                            "quote": "毛泽东思想是马克思列宁主义基本原理同中国具体实际相结合的产物",
                            "explains": "同属政治学科的知识主题"},
        "supported_claims": [], "missing_claims": ["人民代表大会制度的组织原则"],
        "evidence_quotes": [], "reasoning_summary": "同科主题相关，但不支持该问题。",
    }
    base.update(kw)
    return json.dumps(base, ensure_ascii=False)


@pytest.fixture(autouse=True)
def _cache(tmp_path, monkeypatch):
    monkeypatch.setattr(judge_v3, "HERE", tmp_path)
    yield


def client(text, calls=None):
    def fake(model, messages):
        if calls is not None:
            calls.append(1)
        return text, {"seconds": 0.01}
    return fake


def test_e1_related_expansion_needs_no_support():
    rec = judge_v3.judge(SAMPLE, "fake", PROMPT, client=client(out()),
                         use_cache=False)
    assert rec["status"] == "VALID", rec["errors"]
    assert rec["derived_grade"] == "E1"


def test_mapping_all_assessments():
    cases = {"SUFFICIENT": "E3", "PARTIAL": "E2",
             "RELATED_EXPANSION": "E1", "UNRELATED": "E0"}
    for assess, grade in cases.items():
        data = json.loads(out(assessment=assess))
        if assess in ("SUFFICIENT", "PARTIAL"):
            data["evidence_quotes"] = [{"source_id": "u1",
                                        "quote": "毛泽东思想是马克思列宁主义基本原理",
                                        "supports": "x"}]
        if assess == "UNRELATED":
            data["relevance_basis"] = None
        rec = judge_v3.judge(SAMPLE, "fake", PROMPT,
                             client=client(json.dumps(data, ensure_ascii=False)),
                             use_cache=False)
        assert rec["status"] == "VALID", (assess, rec["errors"])
        assert rec["derived_grade"] == grade


def test_sufficient_without_quote_invalid():
    data = json.loads(out(assessment="SUFFICIENT", evidence_quotes=[]))
    rec = judge_v3.judge(SAMPLE, "fake", PROMPT,
                         client=client(json.dumps(data, ensure_ascii=False)),
                         use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"
    assert any("support claim without evidence" in e for e in rec["errors"])


def test_related_without_basis_invalid():
    data = json.loads(out())
    data["relevance_basis"] = None
    rec = judge_v3.judge(SAMPLE, "fake", PROMPT,
                         client=client(json.dumps(data, ensure_ascii=False)),
                         use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"


def test_fake_quote_in_basis_invalid():
    data = json.loads(out())
    data["relevance_basis"]["quote"] = "人民代表大会制度是根本政治制度"
    rec = judge_v3.judge(SAMPLE, "fake", PROMPT,
                         client=client(json.dumps(data, ensure_ascii=False)),
                         use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"
    assert any("quote not found" in e for e in rec["errors"])


def test_unknown_source_id_invalid():
    data = json.loads(out())
    data["relevance_basis"]["source_id"] = "u404"
    rec = judge_v3.judge(SAMPLE, "fake", PROMPT,
                         client=client(json.dumps(data, ensure_ascii=False)),
                         use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"


def test_empty_evidence_forces_no_evidence():
    empty = dict(SAMPLE, evidence=[])
    data = json.loads(out(assessment="SUFFICIENT", relevance_basis=None,
                          evidence_quotes=[]))
    rec = judge_v3.judge(empty, "fake", PROMPT,
                         client=client(json.dumps(data, ensure_ascii=False)),
                         use_cache=False)
    assert rec["status"] == "VALID"
    assert rec["derived_grade"] == "NO_EVIDENCE"


def test_illegal_assessment():
    data = json.loads(out(assessment="E1"))
    rec = judge_v3.judge(SAMPLE, "fake", PROMPT,
                         client=client(json.dumps(data, ensure_ascii=False)),
                         use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"


def test_cache_round_trip():
    fake = client(out())
    first = judge_v3.judge(SAMPLE, "fake", PROMPT, client=fake, use_cache=True)
    second = judge_v3.judge(SAMPLE, "fake", PROMPT, client=fake, use_cache=True)
    assert first["status"] == second["status"] == "VALID"
    assert second["cached"] is True
