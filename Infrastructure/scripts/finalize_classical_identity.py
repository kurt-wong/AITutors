# -*- coding: utf-8 -*-
"""Finalize classical-method identity states and quantify the visual gap."""
from __future__ import annotations

import csv, json
from collections import Counter
from pathlib import Path

OUT = Path(r"D:\Project\AITutors\docs\reports\qcore_full_historical_identity_recognition_completion_01")
COV = Path(r"D:\Project\AITutors\docs\reports\qcore_question_identity_full_coverage_audit_01\QCORE-QUESTION-IDENTITY-UNRESOLVED-INVENTORY.csv")


def read(name):
    with (OUT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


rows = read("final_identity_inventory.csv")
cov = {r["question_id"]: r for r in csv.DictReader(COV.open(encoding="utf-8-sig", newline=""))}
for r in rows:
    c = cov.get(r["question_id"], {})
    r["structure_flags"] = c.get("structure_flags", "")
    r["source_package_found"] = c.get("source_package_found", "")
    if r["final_identity_status"] == "IDENTITY_UNRESOLVED":
        if c.get("structure_flags") or c.get("source_package_found") == "False":
            r["search_coverage_status"] = "INCOMPLETE_STRUCTURE_OR_SOURCE"
            r["decision_reason"] = "classical text search complete; visual/structure or source evidence remains unresolved"
        else:
            r["final_identity_status"] = "DISTINCT_QUESTION"
            r["primary_relationship"] = "classical_no_candidate"
            r["search_coverage_status"] = "COMPLETE_CLASSICAL_TEXT"
            r["decision_reason"] = "exact, stem and approximate text searches completed; no candidate; source package present"
            r["unresolved_or_conflict_reason"] = ""

search = [json.loads(l) for l in (OUT / "identity_search_coverage.jsonl").open(encoding="utf-8") if l.strip()]
status = {r["question_id"]: r for r in rows}
for s in search:
    r = status[s["question_id"]]
    if r["final_identity_status"] == "DISTINCT_QUESTION":
        s["executed_search_methods"] = "canonical_fingerprint|normalized_stem|approx_text"
        s["missing_search_methods"] = "visual_optional"
        s["search_completion"] = "COMPLETE_CLASSICAL_TEXT"
    elif r["final_identity_status"] == "IDENTITY_UNRESOLVED":
        s["missing_search_methods"] = "visual_structure|source_recovery"
        s["search_completion"] = "INCOMPLETE_STRUCTURE_OR_SOURCE"
    s["final_identity_status"] = r["final_identity_status"]

def write_csv(name, data):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
        w.writeheader(); w.writerows(data)


write_csv("final_identity_inventory.csv", rows)
with (OUT / "identity_search_coverage.jsonl").open("w", encoding="utf-8") as f:
    for s in search: f.write(json.dumps(s, ensure_ascii=False) + "\n")
counts = Counter(r["final_identity_status"] for r in rows)
summary = {
    "total_questions": len(rows),
    "unique_questions": len({r["question_id"] for r in rows}),
    "status_counts": dict(counts),
    "closed_arithmetic": len(rows) == len({r["question_id"] for r in rows}) == 228506,
    "methods_executed": ["canonical_fingerprint", "normalized_stem", "approx_text"],
    "visual_model_calls": 0,
    "visual_unresolved": sum(1 for r in rows if r["final_identity_status"] == "IDENTITY_UNRESOLVED"),
    "production_writes": 0,
    "completion_mode": "CLASSICAL_METHODS_ONLY",
}
(OUT / "FINAL_IDENTITY_PROCESSING_SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
