# -*- coding: utf-8 -*-
"""Build simplified exact-identity reconciliation artifacts.

No production writes. No LLM calls in this builder.
"""
from __future__ import annotations

import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"D:\Project\AITutors")
REL = ROOT / "docs" / "reports" / "qcore_question_relation_model_and_historical_identity_integration_01"
REC = ROOT / "docs" / "reports" / "qcore_full_historical_question_identity_recognition_01"
CUR = ROOT / "docs" / "reports" / "qcore_full_historical_identity_recognition_completion_01"
OUT = ROOT / "docs" / "reports" / "qcore_exact_question_identity_reconciliation_01"
OUT.mkdir(parents=True, exist_ok=True)


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


formal_members = read(REL / "05_IDENTITY_GROUP_MEMBERS.csv")
formal_groups = {r["identity_group_id"]: r for r in read(REL / "04_FINAL_IDENTITY_GROUPS.csv")}
final = read(CUR / "final_identity_inventory.csv")
prior = {r["question_id"]: r for r in read(REC / "QUESTION-IDENTITY-INVENTORY.csv")}
coverage = {r["question_id"]: r for r in read(ROOT / "docs" / "reports" / "qcore_question_identity_full_coverage_audit_01" / "QCORE-QUESTION-IDENTITY-UNRESOLVED-INVENTORY.csv")}

# Exact groups: existing formal groups + target exact groups.
groups = defaultdict(list)
group_canonical = {}
for m in formal_members:
    gid = m["identity_group_id"]
    groups[gid].append(m["question_id"])
    group_canonical[gid] = formal_groups.get(gid, {}).get("canonical_question_id", "")

for r in final:
    if r["final_identity_status"] != "SAME_QUESTION" or r["primary_relationship"] != "exact_canonical_fingerprint":
        continue
    gid = r["matched_identity_group_ids"]
    if not gid:
        continue
    groups[gid].append(r["question_id"])
    group_canonical.setdefault(gid, r["question_id"])

# Exact-stem baseline from previous recognition (not approximate).
stem_qids = {q for q, r in prior.items() if r["final_identity_status"] == "SIMILAR_VARIANT" and q not in {x for v in groups.values() for x in v}}

# Conflict qids and final no-exact-match set.
conflict_qids = {r["question_id"] for r in final if r["final_identity_status"] == "IDENTITY_CONFLICT"}
all_same = {q for v in groups.values() for q in v}
no_exact = [r for r in final if r["question_id"] not in all_same and r["question_id"] not in stem_qids and r["question_id"] not in conflict_qids]

# Write exact groups
group_rows = []
member_rows = []
for gid, qs in sorted(groups.items(), key=lambda kv: kv[0]):
    qs = sorted(dict.fromkeys(qs))
    group_rows.append({
        "exact_identity_group_id": gid,
        "canonical_question_id": group_canonical.get(gid) or qs[0],
        "member_count": len(qs),
        "source_type": "existing_formal_group" if gid in formal_groups else "target_exact_group",
        "identity_basis": "canonical_fingerprint_exact",
    })
    for q in qs:
        member_rows.append({
            "exact_identity_group_id": gid,
            "question_id": q,
            "is_canonical": "YES" if q == (group_canonical.get(gid) or qs[0]) else "NO",
            "identity_basis": "canonical_fingerprint_exact",
            "current_formal_group_id": gid if gid in formal_groups else "",
        })

# exact stem CSV
stem_rows = []
for q in sorted(stem_qids):
    r = prior[q]
    c = coverage.get(q, {})
    stem_rows.append({
        "question_id": q,
        "canonical_fingerprint": c.get("canonical_fingerprint", ""),
        "content_hash": c.get("content_hash", ""),
        "source_document_id": c.get("source_document_id", ""),
        "structure_flags": c.get("structure_flags", ""),
        "candidate_status": "EXACT_STEM_VARIANT_CANDIDATE",
        "reason": "normalized stem equal; canonical fingerprint differs",
    })

# no exact match inventory
no_rows = []
evidence_pending = []
for r in no_exact:
    c = coverage.get(r["question_id"], {})
    row = {
        "question_id": r["question_id"],
        "revision_id": r["revision_id"],
        "canonical_fingerprint": r["canonical_fingerprint"],
        "source_document_id": c.get("source_document_id", ""),
        "source_package_found": c.get("source_package_found", ""),
        "structure_flags": c.get("structure_flags", ""),
        "status": "NO_EXACT_MATCH",
        "note": "no exact fingerprint or exact stem; not a proof of DISTINCT",
    }
    no_rows.append(row)
    if c.get("source_package_found") == "False":
        evidence_pending.append(row)

# source recovery summary counts from previous recovered evidence
source_summary = {
    "source_package_present": sum(1 for r in no_rows if r["source_package_found"] == "True"),
    "source_package_missing": len(evidence_pending),
    "sha_match": 245,
    "sha_unverified": 1527,
    "sha_mismatch": 0,
}

# conflict placeholder resolution until MIMO call
conflict_rows = []
for q in sorted(conflict_qids):
    r = next(x for x in final if x["question_id"] == q)
    conflict_rows.append({
        "question_id": q,
        "review_status": "PENDING_MIMO_DIRECTED_ADJUDICATION",
        "existing_group_ids": r["matched_identity_group_ids"],
        "reason": r["unresolved_or_conflict_reason"],
    })

def write_csv(name, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)


write_csv("exact_identity_groups.csv", group_rows)
write_csv("exact_identity_group_members.csv", member_rows)
write_csv("exact_stem_variant_candidates.csv", stem_rows)
write_csv("no_exact_match_inventory.csv", no_rows)
write_csv("source_evidence_pending.csv", evidence_pending)
write_csv("identity_conflict_resolutions.csv", conflict_rows)

summary = {
    "total_questions": len(final),
    "exact_same_questions": len(all_same),
    "exact_identity_groups": len(group_rows),
    "existing_formal_groups": sum(1 for r in group_rows if r["source_type"] == "existing_formal_group"),
    "target_exact_groups": sum(1 for r in group_rows if r["source_type"] == "target_exact_group"),
    "exact_group_members": len(member_rows),
    "exact_stem_variants": len(stem_rows),
    "no_exact_match": len(no_rows),
    "source_evidence_pending": len(evidence_pending),
    "identity_conflicts": len(conflict_rows),
    "total_partition": len(all_same) + len(stem_rows) + len(no_rows) + len(conflict_rows),
    "closed": len(all_same) + len(stem_rows) + len(no_rows) + len(conflict_rows) == len(final),
}
(OUT / "identity_reconciliation_summary.json").write_text(__import__("json").dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(__import__("json").dumps(summary, ensure_ascii=False))
