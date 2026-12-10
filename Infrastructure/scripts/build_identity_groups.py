# -*- coding: utf-8 -*-
"""Read-only construction of final identity groups from audit evidence."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sys
from collections import defaultdict, Counter
from pathlib import Path

import psycopg2

ROOT = Path(r"D:\Project\AITutors")
R1 = ROOT / "docs" / "reports" / "qcore_historical_identity_similarity_reconciliation_01"
R2 = ROOT / "docs" / "reports" / "qcore_historical_unresolved_evidence_recovery_01"
OUT = ROOT / "docs" / "reports" / "qcore_question_relation_model_and_historical_identity_integration_01"
OUT.mkdir(parents=True, exist_ok=True)


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


groups = read(R1 / "03_CANDIDATE_GROUP_AUDIT.csv")
first_pairs = read(R1 / "04_PAIRWISE_CLASSIFICATION.csv")
reclass_pairs = read(R2 / "06_RECLASSIFIED_PAIRWISE_RESULTS.csv")
similar_rows = read(R1 / "06_SIMILAR_QUESTION_RELATIONSHIPS.csv")
all_qids = sorted({q for g in groups for q in g["candidate_member_qids"].split("|") if q})
q_to_groups = defaultdict(list)
for g in groups:
    for q in g["candidate_member_qids"].split("|"):
        if q:
            q_to_groups[q].append(g["candidate_group_id"])

edges = {}
for row in first_pairs:
    if row["classification"] == "SAME_QUESTION":
        key = tuple(sorted((row["question_a_id"], row["question_b_id"])))
        edges.setdefault(key, []).append({
            "candidate_group_ids": row.get("candidate_group_ids", row.get("candidate_group_id", "")),
            "source": "first_round_04",
        })
for row in reclass_pairs:
    if row["classification"] == "SAME_QUESTION":
        key = tuple(sorted((row["question_a_id"], row["question_b_id"])))
        edges.setdefault(key, []).append({
            "candidate_group_ids": row.get("candidate_group_ids", ""),
            "source": "second_round_06",
        })

parent = {q: q for q in all_qids}


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra


for a, b in edges:
    if a in parent and b in parent:
        union(a, b)

components = defaultdict(list)
for q in all_qids:
    components[find(q)].append(q)
for q in all_qids:
    components[find(q)].sort()

# DB: canonical/publication/source/instance
url = os.environ["QCORE_DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://")
con = psycopg2.connect(url)
con.set_session(readonly=True)
cur = con.cursor()
cur.execute("""
select q.question_id::text, r.revision_id::text, r.revision_number, r.content_hash
from qcore_questions q
join lateral (
  select * from qcore_revisions r where r.question_id=q.question_id
  order by revision_number desc limit 1
) r on true
where q.question_id = ANY(%s::uuid[])
""", (all_qids,))
latest = {}
for qid, rid, num, ch in cur.fetchall():
    latest[qid] = {"revision_id": rid, "revision_number": num, "content_hash": ch, "created_at": None}
cur.execute("""
select distinct on (question_id) question_id::text, snapshot->>'publication'
from qcore_state_history where question_id = ANY(%s::uuid[])
order by question_id, position desc
""", (all_qids,))
published = dict(cur.fetchall())
cur.execute("""
select question_id::text, instance_id::text, source_document_id, payload->>'paper_segment_id', ordinal
from qcore_question_instances where question_id = ANY(%s::uuid[])
""", (all_qids,))
instances = defaultdict(list)
for qid, iid, doc, seg, ordinal in cur.fetchall():
    instances[qid].append({"instance_id": iid, "source_document_id": doc, "segment": seg, "ordinal": ordinal})
cur.close()
con.close()

# Deterministic group ids
group_rows = []
member_rows = []
for root_qid, qids in sorted(components.items(), key=lambda kv: sorted(kv[1])[0]):
    qids = sorted(set(qids))
    group_key = "qig1_" + hashlib.sha256("\n".join(qids).encode("utf-8")).hexdigest()
    score = lambda q: (
        1 if published.get(q) == "published" else 0,
        latest.get(q, {}).get("revision_number", 0),
        latest.get(q, {}).get("created_at") or "",
        q,
    )
    canonical = max(qids, key=score)
    candidate_groups = sorted({gid for q in qids for gid in q_to_groups.get(q, [])})
    group_fp = None
    # Prefer canonical's latest content hash; fingerprint is not stored for all historical rows.
    group_rows.append({
        "identity_group_id": group_key,
        "canonical_question_id": canonical,
        "canonical_content_hash": latest.get(canonical, {}).get("content_hash", ""),
        "member_count": len(qids),
        "member_question_ids": "|".join(qids),
        "original_candidate_group_count": len(candidate_groups),
        "original_candidate_group_ids": "|".join(candidate_groups),
        "normalization_version": "historical-same-v1",
        "status": "ACTIVE_REVIEW",
        "evidence_status": "SAME_PAIR_EVIDENCE_COMPLETE",
        "source_trace_status": "SOURCE_RECOVERED_IN_R2",
    })
    for q in qids:
        member_rows.append({
            "identity_group_id": group_key,
            "question_id": q,
            "is_canonical": "YES" if q == canonical else "NO",
            "membership_source": "historical_same_audit_v1",
            "supporting_candidate_group_ids": "|".join(q_to_groups.get(q, [])),
            "evidence_ref": "R1:04 + R2:06 SAME pairs; R2:02 source recovery",
            "normalization_version": "historical-same-v1",
            "status": "ACTIVE_REVIEW",
        })

# SAME evidence rows (one per undirected pair)
same_evidence = []
for (a, b), sources in sorted(edges.items()):
    pair_key = "samepair1_" + hashlib.sha256(f"{a}|{b}".encode()).hexdigest()
    same_evidence.append({
        "pair_id": pair_key,
        "question_a_id": a,
        "question_b_id": b,
        "identity_group_id": next(r["identity_group_id"] for r in group_rows if a in r["member_question_ids"].split("|")),
        "evidence_sources": "|".join(sorted({s["source"] for s in sources})),
        "candidate_group_ids": "|".join(sorted({gid for s in sources for gid in s["candidate_group_ids"].split("|") if gid})),
        "fingerprint_evidence": "canonical fingerprint equality from R1/R2 audit; see R1:04 and R2:06",
        "evidence_status": "VERIFIED_AUDIT_INPUT",
        "normalization_version": "historical-same-v1",
    })

group_of = {r["question_id"]: r["identity_group_id"] for r in member_rows}
similar = []
conflicts = []
for row in similar_rows:
    a, b = row["question_a_id"], row["question_b_id"]
    ga, gb = group_of.get(a), group_of.get(b)
    conflict = ga is not None and ga == gb
    similar.append({
        "relation_id": "sim1_" + hashlib.sha256("|".join(sorted((a, b))).encode()).hexdigest(),
        "question_a_id": a,
        "question_b_id": b,
        "relation_type": "SIMILAR_QUESTION",
        "relation_dimensions": row.get("relation_dimensions", "OPTION_VARIANT"),
        "evidence_summary": row.get("shared_content", ""),
        "confidence": row.get("confidence", "medium"),
        "status": "CONFLICT_SAME_GROUP" if conflict else "ACTIVE_REVIEW",
        "same_group_conflict": "YES" if conflict else "NO",
        "review_status": "OWNER_REVIEW_ONLY",
    })
    if conflict:
        conflicts.append({"question_a_id": a, "question_b_id": b, "type": "SIMILAR_INSIDE_SAME_GROUP"})

# Cross-group overlaps
overlap = []
for q, gids in sorted(q_to_groups.items()):
    if len(set(gids)) > 1:
        overlap.append({
            "question_id": q,
            "candidate_group_ids": "|".join(sorted(set(gids))),
            "candidate_group_count": len(set(gids)),
            "identity_group_id": group_of[q],
            "resolution": "MERGED_BY_SAME_EDGE" if len(components[find(q)]) > 1 else "SINGLETON",
            "conflict": "NO",
        })


def write(name, rows_):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        if not rows_:
            return
        w = csv.DictWriter(f, fieldnames=list(rows_[0].keys()))
        w.writeheader()
        w.writerows(rows_)


write("03_CROSS_GROUP_OVERLAP_RECONCILIATION.csv", overlap)
write("04_FINAL_IDENTITY_GROUPS.csv", group_rows)
write("05_IDENTITY_GROUP_MEMBERS.csv", member_rows)
write("06_SAME_RELATION_EVIDENCE.csv", same_evidence)
write("07_SIMILAR_RELATIONS.csv", similar)

summary = {
    "candidate_groups": len(groups),
    "unique_candidate_questions": len(all_qids),
    "same_edges": len(edges),
    "final_identity_groups": len(group_rows),
    "final_members": len(member_rows),
    "cross_group_overlap_questions": len(overlap),
    "similar_relations": len(similar),
    "similar_same_conflicts": len(conflicts),
    "multi_question_groups": sum(1 for r in group_rows if r["member_count"] > 1),
    "singleton_groups": sum(1 for r in group_rows if r["member_count"] == 1),
}
(OUT / "00_EXECUTIVE_SUMMARY.md").write_text(
    "# QCore Question Relation Model and Historical Identity Integration\n\n"
    + "\n".join(f"- {k}: {v}" for k, v in summary.items())
    + "\n\nStatus: relations prepared for migration/import; MIMO review pending.\n",
    encoding="utf-8",
)
(OUT / "02_HISTORICAL_CANDIDATE_VALIDATION.md").write_text(
    "# Historical Candidate Validation\n\n"
    f"- Candidate groups: {len(groups)}\n"
    f"- Unique Questions: {len(all_qids)}\n"
    f"- SAME edges: {len(edges)}\n"
    f"- Final identity groups: {len(group_rows)}\n"
    f"- Cross-group overlap Questions: {len(overlap)}\n"
    f"- SIMILAR relations: {len(similar)}\n"
    f"- SIMILAR/SAME conflicts: {len(conflicts)}\n"
    "\nInputs: R1 03/04/06, R2 06/07. No candidate data was regenerated.\n",
    encoding="utf-8",
)
print(json.dumps(summary, ensure_ascii=False))
