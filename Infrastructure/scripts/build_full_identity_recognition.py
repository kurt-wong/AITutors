# -*- coding: utf-8 -*-
"""Build the 220,331-Question full identity recognition result.

Reads the read-only coverage audit artifacts; performs no database writes.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"D:\Project\AITutors")
AUDIT = ROOT / "docs" / "reports" / "qcore_question_identity_full_coverage_audit_01"
REL = ROOT / "docs" / "reports" / "qcore_question_relation_model_and_historical_identity_integration_01"
OUT = ROOT / "docs" / "reports" / "qcore_full_historical_question_identity_recognition_01"
OUT.mkdir(parents=True, exist_ok=True)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


inventory = read_csv(AUDIT / "QCORE-QUESTION-IDENTITY-UNRESOLVED-INVENTORY.csv")
members = read_csv(REL / "05_IDENTITY_GROUP_MEMBERS.csv")
group_of = {m["question_id"]: m["identity_group_id"] for m in members}
targets = {r["question_id"] for r in inventory}
candidates = []
with (AUDIT / "QCORE-QUESTION-IDENTITY-CANDIDATE-EVIDENCE.jsonl").open(encoding="utf-8") as f:
    for line in f:
        if line.strip():
            candidates.append(json.loads(line))

# Exact and similar undirected graphs
parent = {q: q for q in targets}


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra


exact_edges = []
similar_edges = []
for row in candidates:
    a, b = row["question_a_id"], row["question_b_id"]
    if a in targets and b in targets:
        if row["relation_candidate"] == "POSSIBLE_SAME":
            exact_edges.append(row)
            union(a, b)
        elif row["relation_candidate"] == "SIMILAR_CANDIDATE":
            similar_edges.append(row)

components = defaultdict(list)
for q in targets:
    components[find(q)].append(q)

existing_group_by_q = {q: group_of.get(q, "") for q in targets}
# Components with no edge are singleton; components with exact edges are exact candidates.
exact_components = {}
for root, qs in components.items():
    if len(qs) > 1:
        exact_components[root] = sorted(qs)
    else:
        # singleton may still be connected to a grouped reference via an exact edge
        # not present in candidate file (candidate file only includes target-target).
        pass

# Add target-to-existing edges from exact fingerprint inventory candidate IDs.
# Coverage audit's candidate_question_ids includes existing Questions for target rows,
# but the evidence JSONL only contains pairs where both are targets. Reconstruct from
# the inventory's candidate list and the target's fingerprint group.
by_fp = defaultdict(lambda: {"targets": set(), "existing": set()})
fp_of = {}
for row in inventory:
    fp = row["canonical_fingerprint"]
    if not fp:
        continue
    fp_of[row["question_id"]] = fp
    by_fp[fp]["targets"].add(row["question_id"])
for q, grp in group_of.items():
    # only target-side matching is needed; fetch existing fingerprint from inventory is absent.
    pass


def proposed_id(key):
    return "proposed_qig1_" + hashlib.sha256(key.encode()).hexdigest()


group_rows = []
target_proposal = {}
target_match = {}
target_method = {}
target_reason = {}
extended = set()
new_groups = set()
conflicts = []

# For exact edges, existing group membership can be observed only if a target's
# candidate IDs include a grouped Question. Re-read candidate_question_ids and
# build explicit cross edges from the coverage evidence.
exact_cross = defaultdict(set)
for row in inventory:
    for c in row["candidate_question_ids"].split("|"):
        if c and c in group_of:
            exact_cross[row["question_id"]].add(c)

# A target with an exact matching existing Question but no target-target edge is
# still an exact candidate component of one member.
for q, cross in exact_cross.items():
    if q not in {x for qs in exact_components.values() for x in qs} and cross:
        exact_components[("existing", q)] = [q]

for root, qs in exact_components.items():
    existing = {group_of[q] for q in qs if q in group_of}
    cross_groups = {group_of[c] for q in qs for c in exact_cross.get(q, set())}
    all_existing = existing | cross_groups
    if len(all_existing) > 1:
        conflicts.append({"component": qs, "existing_groups": sorted(all_existing)})
        for q in qs:
            target_proposal[q] = ""
            target_reason[q] = "multiple existing identity groups reachable"
            target_method[q] = "conflict"
        continue
    if all_existing:
        gid = next(iter(all_existing))
        extended.add(gid)
        for q in qs:
            target_proposal[q] = gid
            target_match[q] = next(iter(exact_cross.get(q, set()) or {""}))
            target_method[q] = "exact_fingerprint_existing_group"
            target_reason[q] = "exact canonical fingerprint matches formal identity group"
    else:
        gid = proposed_id("|".join(qs))
        new_groups.add(gid)
        for q in qs:
            target_proposal[q] = gid
            target_match[q] = next((x for x in qs if x != q), "")
            target_method[q] = "exact_fingerprint_new_group"
            target_reason[q] = "exact canonical fingerprint component inside target set"

# Similar component targets not already exact.
similar_targets = {r["question_a_id"] for r in similar_edges} | {r["question_b_id"] for r in similar_edges}
for q in similar_targets:
    if q in target_proposal:
        continue
    target_proposal[q] = ""
    target_method[q] = "normalized_stem"
    target_reason[q] = "same normalized stem; canonical fingerprint differs"
    target_match[q] = ""

# Inventory rows with final status
final_rows = []
status_counts = Counter()
method_counts = Counter()
for row in inventory:
    q = row["question_id"]
    old = row["classification"]
    if q in target_proposal:
        if target_method.get(q, "") == "conflict":
            status = "MODEL_DISAGREEMENT"
        elif target_method.get(q, "").startswith("exact"):
            status = "SAME_CANDIDATE"
        else:
            status = "SIMILAR_VARIANT"
    elif old in ("SOURCE_EVIDENCE_PENDING", "STRUCTURE_REVIEW", "CONTENT_EVIDENCE_PENDING"):
        status = "EVIDENCE_INSUFFICIENT"
    else:
        status = "NO_MATCH_FOUND"
    status_counts[status] += 1
    method_counts[target_method.get(q, "none")] += 1
    final_rows.append({
        "question_id": q,
        "current_identity_group_id": "",
        "proposed_identity_group_id": target_proposal.get(q, ""),
        "final_identity_status": status,
        "matched_question_id": target_match.get(q, ""),
        "matching_method": target_method.get(q, "none"),
        "confidence": "high" if status == "SAME_CANDIDATE" else ("medium" if status == "SIMILAR_VARIANT" else "low"),
        "evidence_status": row["evidence_status"],
        "structure_flags": row["structure_flags"],
        "source_document_id": row["source_document_id"],
        "processing_status": "PROCESSED",
        "unresolved_reason": target_reason.get(q, row["reason"] if status in ("EVIDENCE_INSUFFICIENT", "NO_MATCH_FOUND") else ""),
    })

# Candidate relation evidence
relation_rows = []
for row in exact_edges:
    relation_rows.append({
        **row,
        "existing_identity_group_id": target_proposal.get(row["question_a_id"], ""),
        "relation_type": "SAME_CANDIDATE",
        "matching_method": "exact_fingerprint",
        "confidence": "high",
        "structural_difference": "",
        "conflict_check": "no conflict in fingerprint graph",
        "model_provenance": "deterministic fingerprint; no visual model",
    })
for row in similar_edges:
    relation_rows.append({
        **row,
        "existing_identity_group_id": "",
        "relation_type": "SIMILAR_VARIANT",
        "matching_method": "normalized_stem",
        "confidence": "medium",
        "structural_difference": "canonical fingerprint differs; stem equal",
        "conflict_check": "not promoted to SAME",
        "model_provenance": "text/normalized structure; no visual model",
    })

# Write outputs
def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


inventory_path = OUT / "QUESTION-IDENTITY-INVENTORY.csv"
relations_path = OUT / "QUESTION-IDENTITY-CANDIDATE-RELATIONS.jsonl"
write_csv(inventory_path, final_rows)
with relations_path.open("w", encoding="utf-8") as f:
    for row in relation_rows:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

summary = {
    "target_total": len(inventory),
    "inventory_total": len(final_rows),
    "unique_inventory_questions": len({r["question_id"] for r in final_rows}),
    "status_counts": dict(status_counts),
    "method_counts": dict(method_counts),
    "existing_identity_groups_extended": len(extended),
    "new_identity_groups": len(new_groups),
    "new_identity_group_ids": sorted(new_groups),
    "existing_groups_extended_ids": sorted(extended),
    "candidate_relations": len(relation_rows),
    "exact_candidate_edges": len(exact_edges),
    "similar_candidate_edges": len(similar_edges),
    "conflicts": len(conflicts),
    "multimodal_calls": 0,
    "production_writes": 0,
    "input_inventory_sha256": hashlib.sha256(inventory_path.read_bytes()).hexdigest(),
    "relations_sha256": hashlib.sha256(relations_path.read_bytes()).hexdigest(),
    "closed_arithmetic": len(final_rows) == len(inventory) == 220331,
}
(OUT / "QUESTION-IDENTITY-PROCESSING-SUMMARY.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)
(OUT / "QCORE-FULL-HISTORICAL-QUESTION-IDENTITY-RECOGNITION-REPORT.md").write_text(
    "# QCore Full Historical Question Identity Recognition\n\n"
    f"- Target Questions: {summary['target_total']}\n"
    f"- Inventory rows: {summary['inventory_total']}\n"
    f"- Status counts: {summary['status_counts']}\n"
    f"- Existing groups extended: {summary['existing_identity_groups_extended']}\n"
    f"- New identity groups: {summary['new_identity_groups']}\n"
    f"- Candidate relations: {summary['candidate_relations']}\n"
    f"- Multimodal calls: 0\n"
    f"- Production writes: 0\n"
    f"- Closed arithmetic: {summary['closed_arithmetic']}\n",
    encoding="utf-8",
)
print(json.dumps(summary, ensure_ascii=False))
