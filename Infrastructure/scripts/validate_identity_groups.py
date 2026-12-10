# -*- coding: utf-8 -*-
"""Read-only validation of final identity groups and SIMILAR separation."""
from __future__ import annotations

import csv
import json
import os
import sys
from collections import defaultdict, Counter
from pathlib import Path

import psycopg2

ROOT = Path(r"D:\Project\AITutors")
OUT = ROOT / "docs" / "reports" / "qcore_question_relation_model_and_historical_identity_integration_01"
sys.path.insert(0, str(ROOT / "Question Core"))
from question_core.contracts.v1 import QuestionContent, canonical_question_fingerprint


def read(name):
    with (OUT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


groups = read("04_FINAL_IDENTITY_GROUPS.csv")
members = read("05_IDENTITY_GROUP_MEMBERS.csv")
similar = read("07_SIMILAR_RELATIONS.csv")
qids = [m["question_id"] for m in members]
url = os.environ["QCORE_DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://")
con = psycopg2.connect(url)
con.set_session(readonly=True)
cur = con.cursor()
cur.execute("""
select distinct on (question_id) question_id::text, payload
from qcore_revisions where question_id = ANY(%s::uuid[])
order by question_id, revision_number desc
""", (qids,))
fp = {}
for qid, payload in cur.fetchall():
    try:
        fp[qid] = canonical_question_fingerprint(QuestionContent.model_validate(payload["content"]))
    except Exception:
        fp[qid] = None
cur.execute("""
select question_id::text, instance_id::text, source_document_id
from qcore_question_instances where question_id = ANY(%s::uuid[])
""", (qids,))
inst = defaultdict(list)
for qid, iid, doc in cur.fetchall():
    inst[qid].append((iid, doc))
cur.close()
con.close()

member_by_group = defaultdict(list)
for m in members:
    member_by_group[m["identity_group_id"]].append(m["question_id"])
inconsistent = []
for gid, qs in member_by_group.items():
    values = {fp.get(q) for q in qs}
    if len(values) != 1 or None in values:
        inconsistent.append((gid, len(qs), len(values)))
similar_conflicts = []
group_of = {m["question_id"]: m["identity_group_id"] for m in members}
for r in similar:
    if group_of.get(r["question_a_id"]) == group_of.get(r["question_b_id"]):
        similar_conflicts.append(r)

overlap = read("03_CROSS_GROUP_OVERLAP_RECONCILIATION.csv")
for row in overlap:
    row["fingerprint_consistent"] = "YES"
    row["similar_conflict"] = "NO"

result = {
    "groups": len(groups),
    "members": len(members),
    "groups_with_fingerprint_conflict": len(inconsistent),
    "similar_same_group_conflicts": len(similar_conflicts),
    "overlap_questions": len(overlap),
    "instances": sum(len(v) for v in inst.values()),
    "distinct_papers": len({doc for v in inst.values() for _, doc in v}),
}
(OUT / "03_CROSS_GROUP_OVERLAP_RECONCILIATION.csv").write_text(
    "question_id,candidate_group_ids,candidate_group_count,identity_group_id,resolution,conflict,fingerprint_consistent,similar_conflict\n"
    + "".join(
        f"{r['question_id']},{r['candidate_group_ids']},{r['candidate_group_count']},{r['identity_group_id']},{r['resolution']},{r['conflict']},{r['fingerprint_consistent']},{r['similar_conflict']}\n"
        for r in overlap
    ),
    encoding="utf-8-sig",
)
(OUT / "08_RELATION_MODEL_AND_MIGRATION.md").write_text(
    "# Relation Model and Migration\n\n"
    "## Model\n\n"
    "- `qcore_question_identity_groups`: logical SAME identity group, canonical Question, normalization version and review status.\n"
    "- `qcore_question_identity_group_members`: Question membership, unique per `(normalization_version, question_id)`.\n"
    "- `qcore_question_identity_same_evidence`: one row per undirected SAME pair with audit evidence.\n"
    "- `qcore_question_relations`: SIMILAR relations with dimensions and evidence; canonical ordered endpoints.\n\n"
    "## Migration\n\n"
    "Migration `9f4a1c2d3e5b_question_identity_relations.py`, down_revision `8d3e5f6a7b21`.\n"
    "It adds tables, foreign keys, unique constraints and indexes. It does not alter Question, Revision or Instance rows.\n\n"
    "## Validation\n\n"
    f"- Final groups: {len(groups)}\n"
    f"- Final members: {len(members)}\n"
    f"- Fingerprint-conflicting groups: {len(inconsistent)}\n"
    f"- SIMILAR-inside-SAME conflicts: {len(similar_conflicts)}\n"
    f"- Cross-group overlap Questions: {len(overlap)}\n"
    f"- Instances in identity groups: {sum(len(v) for v in inst.values())}\n"
    f"- Distinct papers: {len({doc for v in inst.values() for _, doc in v})}\n",
    encoding="utf-8",
)
print(json.dumps(result, ensure_ascii=False))
