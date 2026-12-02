"""KR-0.3 / QKM-0.3 increment integrity and immutability tests."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "Knowledge Canonical"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from knowledge_canonical import CanonicalStore  # noqa: E402

KR02 = ROOT / "Knowledge Relations" / "v0.2"
QKM02 = ROOT / "Question Mapping" / "v0.2"
KR03 = ROOT / "Knowledge Relations" / "v0.3"
QKM03 = ROOT / "Question Mapping" / "v0.3"
ASSESS = ROOT / "assessments"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


OLD_HASHES = {
    KR02 / "results.jsonl": "fb6ec8e907b38ac269c9e34ead73d898fed9fc859ac9ae33c8b190f3560dd6fc",
    KR02 / "manifest.json": "84117bfeaee130de3a7ccb49766b9cc657832b937871abbe7ea7a9ca8ae4d177",
    QKM02 / "results.jsonl": "100d8dbaf1c9a11ad747f93012ca751d944191cbd5ad7ee57ea1396572b7838b",
    QKM02 / "manifest.json": "974ac40c10b918f543a598d871246dae1a8c0fcecd49e82df51c3972575a1b7c",
}


def test_old_v02_assets_are_byte_identical():
    for path, expected in OLD_HASHES.items():
        assert sha(path) == expected, path


def test_kr03_covers_exactly_18_targets():
    rows = read_jsonl(KR03 / "results.jsonl")
    assert len(rows) == 18
    assert {row["prior_status"] for row in rows} == {"needs_review"}
    decisions = {}
    for row in rows:
        decisions[row["decision"]] = decisions.get(row["decision"], 0) + 1
        if row["decision"].startswith("rule_accepted"):
            assert row["evidence_verified"] is True
            assert row["evidence_quote"]
    assert decisions == {
        "rule_accepted_prerequisite": 7,
        "rule_accepted_related": 3,
        "needs_review": 8,
    }


def test_qkm03_covers_exactly_25_targets():
    rows = read_jsonl(QKM03 / "results.jsonl")
    assert len(rows) == 25
    assert {row["prior_status"] for row in rows} == {"needs_review", "no_match"}
    statuses = {}
    for row in rows:
        statuses[row["status"]] = statuses.get(row["status"], 0) + 1
    assert statuses == {"rule_accepted": 22, "needs_review": 2, "no_match": 1}


def test_qkm03_accepted_quotes_are_verbatim_anchors():
    inputs = {row["question_id"]: row for row in read_jsonl(QKM03 / "inputs.jsonl")}
    for row in read_jsonl(QKM03 / "results.jsonl"):
        if row["status"] != "rule_accepted":
            continue
        text = inputs[row["question_id"]]["text"]
        for mapping in row["mappings"]:
            assert mapping["evidence_quote"] in text
            start = mapping["evidence_offsets"]["start"]
            end = mapping["evidence_offsets"]["end"]
            assert text[start:end] == mapping["evidence_quote"]


def test_kr03_accepted_quotes_match_baseline_evidence():
    store = CanonicalStore(root=ROOT / "Knowledge Canonical")
    for row in read_jsonl(KR03 / "results.jsonl"):
        if not row["decision"].startswith("rule_accepted"):
            continue
        evidence = store.relation_evidence(row["relation_id"])["evidence_refs"]
        sources = [str(ref.get("evidence_quote") or "") for ref in evidence]
        assert any(row["evidence_quote"] in source for source in sources)
        assert row["path_eligible"] == (row["decision"] == "rule_accepted_prerequisite")


def test_comparison_has_all_43_records():
    rows = read_jsonl(ASSESS / "43-record-comparison.jsonl")
    assert len(rows) == 43
    assert {row["v0_2_status"] for row in rows} <= {"needs_review", "no_match"}
    assert {row["v0_3_status"] for row in rows} <= {
        "rule_accepted",
        "needs_review",
        "no_match",
        "rule_accepted_prerequisite",
        "rule_accepted_related",
    }
    assert all(row["evidence_verified"] for row in rows if row["final_disposition"] == "accepted")


def test_asset_index_keeps_v02_and_adds_v03_increments():
    index = json.loads((ROOT / "manifests" / "asset_index.json").read_text(encoding="utf-8"))
    assert index["assets"]["knowledge_relations"]["asset_version"] == "KR-0.2"
    assert index["assets"]["question_mapping"]["asset_version"] == "QKM-0.2"
    assert index["increments"]["knowledge_relations"][0]["asset_version"] == "KR-0.3"
    assert index["increments"]["question_mapping"][0]["asset_version"] == "QKM-0.3"
    assert index["increments"]["knowledge_relations"][0]["validation_status"] == "passed"
    assert index["increments"]["question_mapping"][0]["validation_status"] == "passed"
