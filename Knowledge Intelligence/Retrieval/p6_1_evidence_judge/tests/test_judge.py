"""Deterministic validation tests for the P6.1 Evidence Judge (no network)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import judge  # noqa: E402
from reranker_fallback import fallback_order  # noqa: E402

PROMPT = "judge-prompt"
SAMPLE = {
    "sample_id": "S01", "subject": "地理", "query": "海拔是什么？",
    "evidence": [
        {"source_id": "u1", "material_id": "m1", "pdf_page": 3, "trust_status": "eligible",
         "text": "海拔是某地高出海平面的垂直距离。等高线是海拔相等的点的连线。"},
        {"source_id": "u2", "material_id": "m2", "pdf_page": 5, "trust_status": "eligible",
         "text": "地形剖面图可以判断两点之间是否通视。"},
    ],
}


def out(**kw):
    base = {
        "sample_id": "S01", "grade": "E3", "supported_claims": ["海拔定义"],
        "missing_claims": [], "unsupported_claims": [],
        "contradiction_detected": False, "multi_evidence_required": False,
        "evidence_quotes": [{"source_id": "u1", "quote": "海拔是某地高出海平面的垂直距离",
                             "supports": "海拔定义"}],
        "reasoning_summary": "证据直接给出海拔定义。",
    }
    base.update(kw)
    return json.dumps(base, ensure_ascii=False)


def client_then(*texts):
    calls = {"n": 0}

    def fake(model, messages):
        i = min(calls["n"], len(texts) - 1)
        calls["n"] += 1
        return texts[i], {"seconds": 0.01}
    return fake, calls


@pytest.fixture(autouse=True)
def _isolated_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(judge, "_cache_path", lambda: tmp_path / "cache.jsonl")
    yield


def test_valid_output():
    fake, _ = client_then(out())
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "VALID", rec["errors"]
    assert rec["parsed"]["grade"] == "E3"


def test_invalid_json_retry_exhausted():
    fake, calls = client_then("not json at all")
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"
    assert calls["n"] == 2


def test_retry_success():
    fake, calls = client_then("not json", out())
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "VALID"
    assert len(rec["attempts"]) == 2 and calls["n"] == 2


def test_missing_required_field():
    data = json.loads(out())
    del data["grade"]
    fake, _ = client_then(json.dumps(data, ensure_ascii=False))
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"
    assert "missing:grade" in rec["errors"]


def test_illegal_grade():
    fake, _ = client_then(out(grade="E9"))
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"
    assert any("grade_enum" in e for e in rec["errors"])


def test_unknown_source_id():
    fake, _ = client_then(out(evidence_quotes=[
        {"source_id": "u404", "quote": "海拔是某地高出海平面的垂直距离", "supports": "x"}]))
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"
    assert any("unknown source_id" in e for e in rec["errors"])


def test_fake_quote():
    fake, _ = client_then(out(evidence_quotes=[
        {"source_id": "u1", "quote": "海拔等于海平面高度加十米", "supports": "x"}]))
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"
    assert any("quote not found" in e for e in rec["errors"])


def test_quote_from_wrong_unit():
    fake, _ = client_then(out(evidence_quotes=[
        {"source_id": "u2", "quote": "海拔是某地高出海平面的垂直距离", "supports": "x"}]))
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"


def test_untrusted_source_input():
    bad = json.loads(json.dumps(SAMPLE))
    bad["evidence"][0]["trust_status"] = "ocr_unverified"
    fake, _ = client_then(out())
    rec = judge.judge_sample(bad, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"
    assert any("non-eligible" in e for e in rec["errors"])


def test_e3_without_quote():
    fake, _ = client_then(out(evidence_quotes=[]))
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"
    assert any("E3 without evidence" in e for e in rec["errors"])


def test_e3_with_missing_claims():
    fake, _ = client_then(out(missing_claims=["适用条件"]))
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"


def test_no_evidence_with_quote():
    fake, _ = client_then(out(grade="NO_EVIDENCE", missing_claims=["海拔定义"]))
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"
    assert any("NO_EVIDENCE with evidence" in e for e in rec["errors"])


def test_contradiction_without_quote():
    fake, _ = client_then(out(contradiction_detected=True, evidence_quotes=[]))
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"


def test_model_error():
    def boom(model, messages):
        raise TimeoutError("model timeout")
    rec = judge.judge_sample(SAMPLE, "fake", PROMPT, client=boom, use_cache=False)
    assert rec["status"] == "RETRY_EXHAUSTED"
    assert any("model timeout" in e for e in rec["errors"])


def test_cache_reuses_result():
    fake, calls = client_then(out())
    first = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=True)
    second = judge.judge_sample(SAMPLE, "fake", PROMPT, client=fake, use_cache=True)
    assert first["status"] == second["status"] == "VALID"
    assert calls["n"] == 1 and second["cached"] is True


def test_fallback_partial_and_all_failed():
    ids = ["a", "b", "c", "d"]
    scores = {"a": 1.0, "b": 4.0}
    res = fallback_order(ids, scores, {"c"})
    assert res["mode"] == "PARTIAL_SUCCESS"
    assert res["order"][:2] == ["b", "a"] and "c" in res["order"]
    assert res["order"].index("c") > res["order"].index("a")
    all_fail = fallback_order(ids, {}, {"a", "b", "c", "d"})
    assert all_fail["mode"] == "ALL_FAILED_FALLBACK_RRF"
    assert all_fail["order"] == ids
    none_fail = fallback_order(["a", "b"], {"a": 1, "b": 2}, set())
    assert none_fail["order"] == ["b", "a"]
