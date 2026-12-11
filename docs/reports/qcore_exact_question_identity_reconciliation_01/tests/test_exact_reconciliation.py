"""Read-only artifact tests for exact identity reconciliation."""
from __future__ import annotations
import csv, json
from pathlib import Path

OUT = Path(r"D:\Project\AITutors\docs\reports\qcore_exact_question_identity_reconciliation_01")

def rows(name):
    with (OUT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def test_partition_closes_and_all_ids_unique():
    groups = rows("exact_identity_groups.csv")
    members = rows("exact_identity_group_members.csv")
    stem = rows("exact_stem_variant_candidates.csv")
    no = rows("no_exact_match_inventory.csv")
    conflicts = rows("identity_conflict_resolutions.csv")
    assert len(members) == 21462
    assert len({r["question_id"] for r in members}) == 21462
    assert len(groups) == 10128
    assert len(stem) == 3554
    assert len(no) == 203432
    assert len(conflicts) == 58
    assert len(members) + len(stem) + len(no) + len(conflicts) == 228506

def test_group_members_reconcile():
    groups = {r["exact_identity_group_id"]: r for r in rows("exact_identity_groups.csv")}
    members = rows("exact_identity_group_members.csv")
    counts = {}
    for m in members:
        counts[m["exact_identity_group_id"]] = counts.get(m["exact_identity_group_id"], 0) + 1
    assert all(int(g["member_count"]) == counts[g["exact_identity_group_id"]] for g in groups.values())
    assert sum(int(g["member_count"]) for g in groups.values()) == 21462

def test_no_exact_is_not_distinct():
    no = rows("no_exact_match_inventory.csv")
    assert all(r["status"] == "NO_EXACT_MATCH" for r in no)
    assert not any(r["status"] == "DISTINCT_QUESTION" for r in no)

def test_source_pending_and_conflicts():
    pending = rows("source_evidence_pending.csv")
    assert len(pending) == 175
    assert all(r["source_package_found"] == "False" for r in pending)
    mimo = rows("identity_conflict_resolutions_mimo.csv")
    assert len(mimo) == 5
    assert all(r["review_status"] == "LLM_ADJUDICATED" for r in mimo)
    assert {r["decision"] for r in mimo} <= {"SAME_QUESTION", "SIMILAR_VARIANT", "DISTINCT_QUESTION", "IDENTITY_UNRESOLVED", "IDENTITY_CONFLICT"}

def test_zero_production_and_closed_summary():
    s = json.loads((OUT / "identity_reconciliation_summary.json").read_text(encoding="utf-8"))
    assert s["total_questions"] == 228506
    assert s["exact_same_questions"] == 21462
    assert s["exact_identity_groups"] == 10128
    assert s["exact_stem_variants"] == 3554
    assert s["no_exact_match"] == 203432
    assert s["identity_conflicts"] == 58
    assert s["source_evidence_pending"] == 175
    assert s["production_writes"] == 0
    assert s["git_commit_push"] == 0
    assert s["closed"] is True

