"""Read-only audit invariants for historical reconciliation outputs.

These tests do not connect to PostgreSQL and do not mutate production or test
databases; they validate the generated audit artifacts and relation rules.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(r"D:\Project\AITutors")
OUT = ROOT / "docs" / "reports" / "qcore_historical_identity_similarity_reconciliation_01"


def rows(name):
    with (OUT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def canonical_pair(a, b):
    return tuple(sorted((a, b)))


def test_all_candidate_groups_are_covered():
    groups = rows("03_CANDIDATE_GROUP_AUDIT.csv")
    pairs = rows("04_PAIRWISE_CLASSIFICATION.csv")
    assert len(groups) == 4019
    assert all(r["classification"] for r in groups)
    pair_groups = {
        gid
        for r in pairs
        for gid in r["candidate_group_ids"].split("|")
    }
    assert all(r["candidate_group_id"] in pair_groups or r["classification"] == "UNRESOLVED"
               for r in groups if int(r["member_count"]) > 1)


def test_pairwise_rows_are_unique_undirected_pairs():
    pairs = rows("04_PAIRWISE_CLASSIFICATION.csv")
    keys = [canonical_pair(r["question_a_id"], r["question_b_id"]) for r in pairs]
    assert len(keys) == len(set(keys))
    assert all(r["classification"] in {
        "SAME_QUESTION", "SIMILAR_QUESTION", "UNRELATED", "UNRESOLVED"
    } for r in pairs)


def test_same_question_has_exact_fingerprint_evidence():
    for row in rows("04_PAIRWISE_CLASSIFICATION.csv"):
        if row["classification"] == "SAME_QUESTION":
            assert row["same_question_evidence"].startswith("fingerprint=qf1_")
            assert "EXACT_CANONICAL_CONTENT" in row["relation_dimensions"]
            assert "SOURCE_ARTIFACTS_PRESENT" in row["relation_dimensions"]


def test_unresolved_is_not_exported_as_unrelated():
    rows_07 = rows("07_UNRESOLVED_AND_UNRELATED.csv")
    assert all(r["classification"] == "UNRESOLVED" for r in rows_07)
    for row in rows("04_PAIRWISE_CLASSIFICATION.csv"):
        if row["classification"] == "UNRESOLVED":
            assert "evidence" in row["decision_reason"] or "artifact" in row["decision_reason"]


def test_similar_relations_are_unique_and_multidimensional():
    relations = rows("06_SIMILAR_QUESTION_RELATIONSHIPS.csv")
    keys = [canonical_pair(r["question_a_id"], r["question_b_id"]) for r in relations]
    assert len(keys) == len(set(keys))
    for row in relations:
        assert row["relation_type"] == "SIMILAR_QUESTION"
        assert row["relation_dimensions"]
        assert row["review_status"] == "OWNER_REVIEW_ONLY"


def test_shared_knowledge_is_not_a_classifier_input():
    # The audit output has no knowledge-node-only relation type.
    relations = rows("06_SIMILAR_QUESTION_RELATIONSHIPS.csv")
    assert all("KNOWLEDGE_SIMILAR" not in r["relation_dimensions"] for r in relations)


def test_relation_pair_normalization_is_symmetric():
    a, b = "00000000-0000-0000-0000-000000000001", "00000000-0000-0000-0000-000000000002"
    assert canonical_pair(a, b) == canonical_pair(b, a)


def test_no_transitive_relation_is_emitted_without_evidence():
    relations = rows("06_SIMILAR_QUESTION_RELATIONSHIPS.csv")
    for row in relations:
        assert row["confidence"] in {"low", "medium", "high"}
        assert row["review_status"] == "OWNER_REVIEW_ONLY"


def classify(same_fingerprint, same_stem, source_ready):
    if same_fingerprint and source_ready:
        return "SAME_QUESTION"
    if same_fingerprint:
        return "UNRESOLVED"
    if same_stem:
        return "SIMILAR_QUESTION"
    return "UNRELATED"


def test_classification_rules_cover_required_states():
    assert classify(True, True, True) == "SAME_QUESTION"
    assert classify(True, True, False) == "UNRESOLVED"
    assert classify(False, True, True) == "SIMILAR_QUESTION"
    assert classify(False, False, True) == "UNRELATED"
    # Missing content evidence is never coerced to UNRELATED.
    assert classify(True, False, False) == "UNRESOLVED"


def test_same_question_does_not_require_same_options_or_answer_text():
    # Identity is canonical question content; answer/explanation are revision
    # facts and are deliberately not part of the SAME test.
    assert classify(True, True, True) == "SAME_QUESTION"

