# -*- coding: utf-8 -*-
"""Augment final five-state inventory with high-confidence approximate-text links."""
from __future__ import annotations

import csv, json, hashlib
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(r"D:\Project\AITutors\docs\reports\qcore_full_historical_identity_recognition_completion_01")


def read_csv(name):
    with (OUT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


rows = read_csv("final_identity_inventory.csv")
by = {r["question_id"]: r for r in rows}
pairs = [json.loads(l) for l in (OUT / "identity_approx_text_candidates.jsonl").open(encoding="utf-8") if l.strip()]
by_q = defaultdict(list)
for p in pairs:
    by_q[p["question_a_id"]].append(p["question_b_id"])
    by_q[p["question_b_id"]].append(p["question_a_id"])

changed = 0
for q, r in by.items():
    if r["final_identity_status"] != "IDENTITY_UNRESOLVED" or not by_q.get(q):
        continue
    r["final_identity_status"] = "SIMILAR_VARIANT"
    r["primary_relationship"] = "approx_char3_jaccard"
    r["matched_question_ids"] = "|".join(sorted(set(by_q[q]))[:5])
    r["evidence_refs"] = "identity_approx_text_candidates.jsonl; character 3-gram Jaccard >= 0.90"
    r["search_coverage_status"] = "PARTIAL_APPROX_TEXT"
    r["decision_reason"] = "approximate text candidate; semantic and visual verification still missing"
    r["unresolved_or_conflict_reason"] = ""
    changed += 1

# search coverage augmentation
search = [json.loads(l) for l in (OUT / "identity_search_coverage.jsonl").open(encoding="utf-8") if l.strip()]
for s in search:
    if s["final_identity_status"] == "IDENTITY_UNRESOLVED" or s["question_id"] in by and by[s["question_id"]]["final_identity_status"] == "SIMILAR_VARIANT":
        s["executed_search_methods"] = "canonical_fingerprint|normalized_stem|approx_text"
        s["missing_search_methods"] = "semantic|asset_visual|visual_model"
        s["search_completion"] = "PARTIAL_APPROX_TEXT"
        s["final_identity_status"] = by[s["question_id"]]["final_identity_status"]

# candidate relations: retain + append approximate
relations = [json.loads(l) for l in (OUT / "identity_candidate_relations.jsonl").open(encoding="utf-8") if l.strip()]
seen = {tuple(sorted((r["question_a_id"], r["question_b_id"]))) for r in relations}
for p in pairs:
    key = tuple(sorted((p["question_a_id"], p["question_b_id"])))
    if key in seen:
        continue
    seen.add(key)
    relations.append({
        "candidate_id": "approx_" + hashlib.sha256("|".join(key).encode()).hexdigest(),
        "relation_candidate": "SIMILAR_CANDIDATE",
        "question_a_id": p["question_a_id"],
        "question_b_id": p["question_b_id"],
        "relation_type": "SIMILAR_VARIANT",
        "matching_method": "approx_char3_jaccard",
        "similarity_features": {"text_jaccard": p["text_jaccard"]},
        "candidate_score": p["text_jaccard"],
        "evidence_refs": p["evidence"],
        "examination_status": "EXAMINED_APPROX_TEXT",
        "final_disposition": "SIMILAR_CANDIDATE",
        "exclusion_reason": "",
        "review_status": "AUDIT_ONLY",
    })


def write_csv(name, data):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
        w.writeheader(); w.writerows(data)


write_csv("final_identity_inventory.csv", rows)
with (OUT / "identity_search_coverage.jsonl").open("w", encoding="utf-8") as f:
    for s in search: f.write(json.dumps(s, ensure_ascii=False) + "\n")
with (OUT / "identity_candidate_relations.jsonl").open("w", encoding="utf-8") as f:
    for r in relations: f.write(json.dumps(r, ensure_ascii=False) + "\n")

counts = Counter(r["final_identity_status"] for r in rows)
summary = {
    "total_questions": len(rows),
    "unique_questions": len({r["question_id"] for r in rows}),
    "status_counts": dict(counts),
    "candidate_relations": len(relations),
    "approx_pairs": len(pairs),
    "approx_changed_targets": changed,
    "search_methods_executed": ["canonical_fingerprint", "normalized_stem", "approx_text"],
    "search_methods_not_executed": ["semantic", "asset_visual", "visual_model"],
    "multimodal_calls": 0,
    "semantic_index_built": False,
    "production_writes": 0,
    "closed_arithmetic": len(rows) == len({r["question_id"] for r in rows}) == 228506,
}
(OUT / "FINAL_IDENTITY_PROCESSING_SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
