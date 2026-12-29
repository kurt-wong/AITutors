# -*- coding: utf-8 -*-
"""Build final five-state identity inventory for all 228,506 Questions."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

import psycopg2

ROOT = Path(r"D:\Project\AITutors")
REC = ROOT / "docs" / "reports" / "qcore_full_historical_question_identity_recognition_01"
REL = ROOT / "docs" / "reports" / "qcore_question_relation_model_and_historical_identity_integration_01"
OUT = ROOT / "docs" / "reports" / "qcore_full_historical_identity_recognition_completion_01"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "Question Core"))
from question_core.contracts.v1 import QuestionContent, canonical_question_fingerprint


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


target = read(REC / "QUESTION-IDENTITY-INVENTORY.csv")
coverage_by_qid = {
    r["question_id"]: r
    for r in read(ROOT / "docs" / "reports" / "qcore_question_identity_full_coverage_audit_01" / "QCORE-QUESTION-IDENTITY-UNRESOLVED-INVENTORY.csv")
}
members = read(REL / "05_IDENTITY_GROUP_MEMBERS.csv")
group_of = {m["question_id"]: m["identity_group_id"] for m in members}
member_rows = {m["question_id"]: m for m in members}

url = os.environ["QCORE_DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://")
con = psycopg2.connect(url)
con.set_session(readonly=True)
cur = con.cursor()
member_qids = list(member_rows)
cur.execute("""
select distinct on (r.question_id) r.question_id::text, r.revision_id::text, r.payload
from qcore_revisions r
where r.question_id = ANY(%s::uuid[])
order by r.question_id, r.revision_number desc
""", (member_qids,))
member_latest = {}
for qid, rid, payload in cur.fetchall():
    fp = None
    try:
        fp = canonical_question_fingerprint(QuestionContent.model_validate(payload["content"]))
    except Exception:
        pass
    member_latest[qid] = {"revision_id": rid, "fingerprint": fp}
cur.execute("""
select question_id::text, source_document_id from qcore_question_instances
where question_id = ANY(%s::uuid[])
""", (member_qids,))
member_source = {}
for qid, doc in cur.fetchall():
    member_source.setdefault(qid, doc)
cur.close()
con.close()

final_rows = []
search_rows = []
evidence_rows = []
target_by_q = {r["question_id"]: r for r in target}

for q in sorted(set(target_by_q) | set(group_of)):
    if q in group_of:
        m = member_rows[q]
        rev = member_latest.get(q, {})
        status = "SAME_QUESTION"
        matched_q = q
        matched_g = group_of[q]
        method = "formal_identity_group_member"
        reason = "Question is a member of an existing formal identity group"
        coverage_status = "COMPLETE_FORMAL_GROUP_REFERENCE"
        missing = ""
        structure = ""
        source_id = member_source.get(q, "")
        evidence = "existing formal Identity Group member"
    else:
        r = target_by_q[q]
        cr = coverage_by_qid.get(q, {})
        old = r["final_identity_status"]
        rev = {"revision_id": cr.get("revision_id", ""), "fingerprint": cr.get("canonical_fingerprint", "")}
        matched_g = r.get("proposed_identity_group_id", "")
        matched_q = r.get("matched_question_id", "")
        structure = cr.get("structure_flags", "")
        source_id = cr.get("source_document_id", "")
        if old == "SAME_CANDIDATE":
            status = "SAME_QUESTION"
            method = "exact_canonical_fingerprint"
            reason = "exact canonical fingerprint candidate from full recognition"
            coverage_status = "COMPLETE_EXACT_FINGERPRINT"
            missing = "approx_text|semantic|asset_visual"
            evidence = r.get("matching_method", "")
        elif old == "SIMILAR_VARIANT":
            status = "SIMILAR_VARIANT"
            method = "normalized_stem"
            reason = "same normalized stem, different canonical fingerprint"
            coverage_status = "COMPLETE_STEM_ONLY"
            missing = "approx_text|semantic|asset_visual"
            evidence = r.get("matching_method", "")
        elif old == "MODEL_DISAGREEMENT":
            status = "IDENTITY_CONFLICT"
            method = "conflict"
            reason = "exact component reaches multiple existing identity groups"
            coverage_status = "PARTIAL_CONFLICT_REVIEW"
            missing = "human_conflict_resolution"
            evidence = "multiple existing identity groups reachable"
        else:
            status = "IDENTITY_UNRESOLVED"
            method = "deterministic_only"
            reason = "no exact fingerprint/stem result; approximate semantic and visual searches were not executed"
            coverage_status = "PARTIAL_SEMANTIC_MULTIMODAL_UNAVAILABLE"
            missing = "approx_text|semantic|asset_visual"
            evidence = r.get("unresolved_reason", "deterministic-only search")
    final_rows.append({
        "question_id": q,
        "revision_id": rev.get("revision_id", ""),
        "final_identity_status": status,
        "canonical_fingerprint": rev.get("fingerprint", "") or "",
        "matched_question_ids": matched_q,
        "matched_identity_group_ids": matched_g,
        "primary_relationship": method,
        "evidence_refs": evidence,
        "search_coverage_status": coverage_status,
        "decision_reason": reason,
        "unresolved_or_conflict_reason": reason if status in ("IDENTITY_UNRESOLVED", "IDENTITY_CONFLICT") else "",
    })
    search_rows.append({
        "question_id": q,
        "revision_id": rev.get("revision_id", ""),
        "source_package_id": source_id,
        "canonical_fingerprint": rev.get("fingerprint", "") or "",
        "applicable_search_methods": "canonical_fingerprint|normalized_stem|approx_text|semantic|asset_visual",
        "executed_search_methods": "canonical_fingerprint|normalized_stem",
        "missing_search_methods": missing,
        "candidate_count": len([x for x in cr.get("candidate_question_ids", "").split("|") if x]),
        "search_completion": coverage_status,
        "final_identity_status": status,
        "decision_reason": reason,
    })
    evidence_rows.append({
        "question_id": q,
        "revision_id": rev.get("revision_id", ""),
        "source_package_id": source_id,
        "artifact_refs": evidence,
        "evidence_status": "IDENTITY_GROUP_MEMBER" if q in group_of else ("EXACT_FINGERPRINT" if method.startswith("exact") else "DETERMINISTIC_ONLY"),
        "visual_model_called": False,
    })

# Existing group members need their own search-coverage and evidence records.
covered_search = {r["question_id"] for r in search_rows}
for q, gid in group_of.items():
    if q in covered_search:
        continue
    rev = member_latest.get(q, {})
    search_rows.append({
        "question_id": q,
        "revision_id": rev.get("revision_id", ""),
        "source_package_id": member_source.get(q, ""),
        "canonical_fingerprint": rev.get("fingerprint", "") or "",
        "applicable_search_methods": "formal_identity_group_reference",
        "executed_search_methods": "formal_identity_group_reference",
        "missing_search_methods": "",
        "candidate_count": 0,
        "search_completion": "COMPLETE_FORMAL_GROUP_REFERENCE",
        "final_identity_status": "SAME_QUESTION",
        "decision_reason": "existing formal identity group member",
    })
    evidence_rows.append({
        "question_id": q,
        "revision_id": rev.get("revision_id", ""),
        "source_package_id": member_source.get(q, ""),
        "artifact_refs": "existing formal Identity Group member",
        "evidence_status": "IDENTITY_GROUP_MEMBER",
        "visual_model_called": False,
    })

# Candidate relations from prior recognition; retain examination disposition.
relations = []
with (REC / "QUESTION-IDENTITY-CANDIDATE-RELATIONS.jsonl").open(encoding="utf-8") as f:
    for line in f:
        if not line.strip():
            continue
        r = json.loads(line)
        r["examination_status"] = "EXAMINED_DETERMINISTIC"
        r["final_disposition"] = (
            "SAME_CANDIDATE" if r.get("relation_type") == "SAME_CANDIDATE"
            else "SIMILAR_CANDIDATE"
        )
        r["exclusion_reason"] = ""
        relations.append(r)

conflicts = [r for r in final_rows if r["final_identity_status"] == "IDENTITY_CONFLICT"]

def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


inventory_path = OUT / "final_identity_inventory.csv"
write_csv(inventory_path, final_rows)
with (OUT / "identity_search_coverage.jsonl").open("w", encoding="utf-8") as f:
    for r in search_rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
with (OUT / "identity_evidence_index.jsonl").open("w", encoding="utf-8") as f:
    for r in evidence_rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
with (OUT / "identity_candidate_relations.jsonl").open("w", encoding="utf-8") as f:
    for r in relations:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
with (OUT / "identity_conflicts.jsonl").open("w", encoding="utf-8") as f:
    for r in conflicts:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

counts = Counter(r["final_identity_status"] for r in final_rows)
summary = {
    "total_questions": len(final_rows),
    "unique_questions": len({r["question_id"] for r in final_rows}),
    "status_counts": dict(counts),
    "candidate_relations": len(relations),
    "conflicts": len(conflicts),
    "multimodal_calls": 0,
    "production_writes": 0,
    "search_methods_executed": ["canonical_fingerprint", "normalized_stem"],
    "search_methods_not_executed": ["approx_text", "semantic", "asset_visual", "visual_model"],
    "closed_arithmetic": len(final_rows) == 228506 and len({r["question_id"] for r in final_rows}) == 228506,
}
(OUT / "FINAL_IDENTITY_PROCESSING_SUMMARY.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(summary, ensure_ascii=False))

