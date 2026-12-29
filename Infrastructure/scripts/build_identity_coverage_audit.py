# -*- coding: utf-8 -*-
"""Read-only full-QCore identity coverage audit.

Scans every Question's latest Revision, checks formal identity membership,
finds exact fingerprint and exact-stem candidates outside existing groups,
and writes audit-only inventory/evidence files.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import psycopg2

ROOT = Path(r"D:\Project\AITutors")
OUT = ROOT / "docs" / "reports" / "qcore_question_identity_full_coverage_audit_01"
OUT.mkdir(parents=True, exist_ok=True)
REL = ROOT / "docs" / "reports" / "qcore_question_relation_model_and_historical_identity_integration_01"
sys.path.insert(0, str(ROOT / "Question Core"))
from question_core.contracts.v1 import (
    QuestionContent, canonical_question_fingerprint, ImageBlock, MathBlock, TableBlock,
    ChemicalBlock, TextBlock,
)


def read_csv(name):
    with (REL / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


members = read_csv("05_IDENTITY_GROUP_MEMBERS.csv")
group_of = {m["question_id"]: m["identity_group_id"] for m in members}

# Source package names available locally; existence only, no content rewrite.
package_dirs = set()
for base in (ROOT / "Question Core" / "runs", ROOT / "Preprocessing" / "runs", ROOT / "ARCHIVE"):
    if not base.is_dir():
        continue
    for dp, dns, _ in os.walk(base):
        dns[:] = [d for d in dns if d not in {".git", "node_modules", ".venv", "__pycache__"}]
        package_dirs.add(Path(dp).name)

url = os.environ["QCORE_DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://")
con = psycopg2.connect(url)
con.set_session(readonly=True)
cur = con.cursor()
cur.execute("""
select q.question_id::text, r.revision_id::text, r.revision_number, r.content_hash, r.payload
from qcore_questions q
join lateral (
  select * from qcore_revisions r where r.question_id=q.question_id
  order by revision_number desc limit 1
) r on true
order by q.question_id
""")
rows = cur.fetchall()
cur.execute("""
select question_id::text, instance_id::text, source_document_id
from qcore_question_instances
""")
instances = defaultdict(list)
for qid, iid, doc in cur.fetchall():
    instances[qid].append((iid, doc))
cur.close()
con.close()


def stem_hash(content):
    vals = []
    for body in content.bodies:
        for b in body.stem_blocks:
            if isinstance(b, TextBlock):
                vals.append(re.sub(r"\s+", " ", b.text).strip())
            elif isinstance(b, MathBlock):
                vals.append("math:" + b.latex.strip())
            elif isinstance(b, ChemicalBlock):
                vals.append("chem:" + b.formula.strip())
    return "stem1_" + hashlib.sha256("\n".join(vals).encode("utf-8")).hexdigest()


def flags(content):
    has_image = any(isinstance(b, ImageBlock) for body in content.bodies for b in body.stem_blocks) or any(
        isinstance(b, ImageBlock) for body in content.bodies for o in body.options for b in o.blocks
    )
    has_math = any(isinstance(b, MathBlock) for body in content.bodies for b in body.stem_blocks) or any(
        isinstance(b, MathBlock) for body in content.bodies for o in body.options for b in o.blocks
    )
    has_table = any(isinstance(b, TableBlock) for body in content.bodies for b in body.stem_blocks)
    has_chem = any(isinstance(b, ChemicalBlock) for body in content.bodies for b in body.stem_blocks)
    has_assets = bool(content.assets)
    composite = any(len(body.options) > 0 for body in content.bodies) and len(content.bodies) > 1
    return {
        "image": has_image, "multi_image": has_image and sum(
            1 for body in content.bodies for b in body.stem_blocks if isinstance(b, ImageBlock)
        ) > 1,
        "math": has_math, "table": has_table, "chem": has_chem,
        "assets": has_assets, "composite": composite,
        "options_image": any(
            isinstance(b, ImageBlock) for body in content.bodies for o in body.options for b in o.blocks
        ),
    }


questions = {}
parse_failures = []
for qid, rid, num, ch, payload in rows:
    try:
        content = QuestionContent.model_validate(payload["content"])
        fp = canonical_question_fingerprint(content)
        sh = stem_hash(content)
        fl = flags(content)
    except Exception as exc:
        if len(parse_failures) < 5:
            parse_failures.append((qid, type(exc).__name__, str(exc)[:300]))
        content, fp, sh, fl = None, None, None, {}
    docs = instances.get(qid) or []
    source = docs[0][1] if docs else ""
    source_ok = bool(source and source in package_dirs)
    questions[qid] = {
        "question_id": qid, "revision_id": rid, "revision_number": num,
        "content_hash": ch, "fingerprint": fp, "stem_hash": sh,
        "flags": fl, "instance_ids": [i[0] for i in docs],
        "source_document_id": source, "source_package_found": source_ok,
        "in_identity_group": qid in group_of, "identity_group_id": group_of.get(qid, ""),
    }
print("parse_failures", len(parse_failures), parse_failures)
print("fingerprinted", sum(1 for v in questions.values() if v["fingerprint"]))

# Existing group coverage
grouped = {q for q, v in questions.items() if v["in_identity_group"]}
ungrouped = {q for q in questions if q not in grouped}

# Exact canonical fingerprint groups across all Questions
by_fp = defaultdict(list)
for q, v in questions.items():
    if v["fingerprint"]:
        by_fp[v["fingerprint"]].append(q)
exact_groups = {fp: qs for fp, qs in by_fp.items() if len(qs) > 1}
exact_pairs = []
exact_uncovered_groups = []
for fp, qs in exact_groups.items():
    qs = sorted(qs)
    if all(q in grouped for q in qs):
        continue
    exact_uncovered_groups.append(fp)
    for i in range(len(qs)):
        for j in range(i + 1, len(qs)):
            exact_pairs.append((qs[i], qs[j], fp))

# Exact normalized stem groups for SIMILAR candidates; only pairs with different fingerprints.
by_stem = defaultdict(list)
for q, v in questions.items():
    if v["stem_hash"] and v["fingerprint"]:
        by_stem[v["stem_hash"]].append(q)
similar_pairs = []
for sh, qs in by_stem.items():
    if len(qs) < 2:
        continue
    qs = sorted(qs)
    for i in range(len(qs)):
        for j in range(i + 1, len(qs)):
            a, b = qs[i], qs[j]
            if questions[a]["fingerprint"] == questions[b]["fingerprint"]:
                continue
            if a in grouped and b in grouped and questions[a]["identity_group_id"] == questions[b]["identity_group_id"]:
                continue
            similar_pairs.append((a, b, sh))
# Deduplicate pairs across stems
seen_pairs = set()
similar_unique = []
for row in similar_pairs:
    key = tuple(sorted((row[0], row[1])))
    if key not in seen_pairs:
        seen_pairs.add(key)
        similar_unique.append(row)
similar_pairs = similar_unique

exact_pair_qids = {q for a, b, _ in exact_pairs for q in (a, b)}
similar_pair_qids = {q for a, b, _ in similar_pairs for q in (a, b)}
exact_by_q = defaultdict(list)
for a, b, fp in exact_pairs:
    exact_by_q[a].append(b)
    exact_by_q[b].append(a)
similar_by_q = defaultdict(list)
for a, b, sh in similar_pairs:
    similar_by_q[a].append(b)
    similar_by_q[b].append(a)

# Classify ungrouped Questions.
inventory = []
class_counts = Counter()
structure_counts = Counter()
for q in sorted(ungrouped):
    v = questions[q]
    if not v["fingerprint"]:
        cls = "CONTENT_EVIDENCE_PENDING"
        reason = "canonical content fingerprint unavailable or invalid"
    elif exact_by_q.get(q):
        cls = "POSSIBLE_SAME"
        reason = "exact canonical fingerprint candidate outside formal identity group"
    elif similar_by_q.get(q):
        cls = "SIMILAR_CANDIDATE"
        reason = "same normalized stem but different canonical fingerprint"
    elif not v["source_package_found"]:
        cls = "SOURCE_EVIDENCE_PENDING"
        reason = "source package not found by source_document_id"
    elif any(v["flags"].get(k) for k in ("image", "math", "table", "chem", "assets", "options_image")):
        cls = "STRUCTURE_REVIEW"
        reason = "structured content and no exact identity candidate in this pass"
    else:
        cls = "NO_MATCH_FOUND"
        reason = "no exact fingerprint or exact-stem candidate in this pass"
    class_counts[cls] += 1
    for k, val in v["flags"].items():
        if val:
            structure_counts[k] += 1
    inventory.append({
        "question_id": q,
        "revision_id": v["revision_id"],
        "instance_id": "|".join(v["instance_ids"]),
        "source_document_id": v["source_document_id"],
        "source_package_found": v["source_package_found"],
        "canonical_fingerprint": v["fingerprint"] or "",
        "content_hash": v["content_hash"],
        "classification": cls,
        "candidate_question_ids": "|".join(sorted(set(exact_by_q.get(q, []) + similar_by_q.get(q, [])))),
        "candidate_evidence": reason,
        "structure_flags": "|".join(k for k, val in v["flags"].items() if val),
        "evidence_status": "SOURCE_PACKAGE_PRESENT" if v["source_package_found"] else "SOURCE_EVIDENCE_PENDING",
        "review_status": "AUDIT_ONLY",
        "reason": reason,
    })

# Candidate evidence
evidence = []
for fp, qs in sorted(exact_groups.items()):
    if all(q in grouped for q in qs):
        continue
    for i in range(len(qs)):
        for j in range(i + 1, len(qs)):
            a, b = sorted((qs[i], qs[j]))
            evidence.append({
                "candidate_id": "samecand_" + hashlib.sha256((a + "|" + b + "|" + fp).encode()).hexdigest(),
                "relation_candidate": "POSSIBLE_SAME",
                "question_a_id": a,
                "question_b_id": b,
                "canonical_fingerprint": fp,
                "evidence": "exact canonical fingerprint outside formal identity groups",
                "source_a": questions[a]["source_document_id"],
                "source_b": questions[b]["source_document_id"],
                "review_status": "AUDIT_ONLY",
            })
for a, b, sh in similar_pairs:
    evidence.append({
        "candidate_id": "simcand_" + hashlib.sha256((a + "|" + b + "|" + sh).encode()).hexdigest(),
        "relation_candidate": "SIMILAR_CANDIDATE",
        "question_a_id": a,
        "question_b_id": b,
        "stem_hash": sh,
        "evidence": "same normalized stem; canonical fingerprint differs",
        "source_a": questions[a]["source_document_id"],
        "source_b": questions[b]["source_document_id"],
        "review_status": "AUDIT_ONLY",
    })

# Existing relation consistency
url2 = os.environ["QCORE_DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://")
con2 = psycopg2.connect(url2)
con2.set_session(readonly=True)
cur2 = con2.cursor()
cur2.execute("select count(*) from qcore_question_identity_groups")
group_total = cur2.fetchone()[0]
cur2.execute("select count(*) from qcore_question_identity_group_members")
member_total = cur2.fetchone()[0]
cur2.execute("select count(*) from qcore_question_identity_same_evidence")
same_total = cur2.fetchone()[0]
cur2.execute("select count(*) from qcore_question_relations")
similar_total = cur2.fetchone()[0]
cur2.execute("select count(*) from (select question_id, count(*) from qcore_question_identity_group_members group by 1 having count(*) > 1) t")
multi_member = cur2.fetchone()[0]
cur2.execute("select count(*) from qcore_question_identity_groups g where not exists (select 1 from qcore_question_identity_group_members m where m.identity_group_id=g.identity_group_id)")
empty_groups = cur2.fetchone()[0]
cur2.execute("select count(*) from qcore_question_identity_group_members m where not exists (select 1 from qcore_questions q where q.question_id=m.question_id)")
orphan_members = cur2.fetchone()[0]
cur2.execute("""select count(*) from qcore_question_relations r
where exists (
  select 1 from qcore_question_identity_group_members a
  join qcore_question_identity_group_members b on a.identity_group_id=b.identity_group_id
  where a.question_id=r.question_a_id and b.question_id=r.question_b_id
)""")
similar_in_same = cur2.fetchone()[0]
cur.close()
con2.close()

# Existing SAME and SIMILAR endpoints consistency (formal tables)
summary = {
    "total_questions": len(questions),
    "identity_grouped_questions": len(grouped),
    "ungrouped_questions": len(ungrouped),
    "questions_with_exact_candidate": len(exact_pair_qids),
    "questions_with_similar_candidate": len(similar_pair_qids),
    "exact_candidate_pairs": len(exact_pairs),
    "exact_candidate_groups": len(exact_uncovered_groups),
    "similar_candidate_pairs": len(similar_pairs),
    "identity_groups_table": group_total,
    "identity_group_members_table": member_total,
    "same_evidence_table": same_total,
    "similar_relations_table": similar_total,
    "multi_group_members": multi_member,
    "empty_groups": empty_groups,
    "orphan_members": orphan_members,
    "similar_inside_same_groups": similar_in_same,
    "ungrouped_classification": dict(class_counts),
    "structure_counts_ungrouped": dict(structure_counts),
    "closed_arithmetic": len(grouped) + len(ungrouped) == len(questions),
}
(OUT / "QCORE-QUESTION-IDENTITY-FULL-COVERAGE-AUDIT.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)
with (OUT / "QCORE-QUESTION-IDENTITY-UNRESOLVED-INVENTORY.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(inventory[0].keys()))
    w.writeheader()
    w.writerows(inventory)
with (OUT / "QCORE-QUESTION-IDENTITY-CANDIDATE-EVIDENCE.jsonl").open("w", encoding="utf-8") as f:
    for row in evidence:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
(OUT / "QCORE-QUESTION-IDENTITY-FULL-COVERAGE-AUDIT-REPORT.md").write_text(
    "# QCore Question Identity Full Coverage Audit\n\n"
    f"- total_questions: {summary['total_questions']}\n"
    f"- identity_grouped_questions: {summary['identity_grouped_questions']}\n"
    f"- ungrouped_questions: {summary['ungrouped_questions']}\n"
    f"- exact_candidate_pairs: {summary['exact_candidate_pairs']}\n"
    f"- similar_candidate_pairs: {summary['similar_candidate_pairs']}\n"
    f"- ungrouped classification: {dict(class_counts)}\n"
    f"- structure counts: {dict(structure_counts)}\n"
    f"- closed_arithmetic: {summary['closed_arithmetic']}\n\n"
    "All outputs are AUDIT_ONLY; no production write was performed.\n",
    encoding="utf-8",
)
print(json.dumps(summary, ensure_ascii=False))
