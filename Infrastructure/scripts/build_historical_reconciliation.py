# -*- coding: utf-8 -*-
"""Read-only historical identity/similarity audit for QCore.

Writes only under docs/reports/...; never writes to PostgreSQL.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

import psycopg2

ROOT = Path(r"D:\Project\AITutors")
OUT = ROOT / "docs" / "reports" / "qcore_historical_identity_similarity_reconciliation_01"
OUT.mkdir(parents=True, exist_ok=True)
CANDIDATES = ROOT / "docs" / "architecture" / "AITUTORS-QCORE-CROSS-SOURCE-MERGE" / "cross_source_question_merge_candidates.csv"

# Read the core contract helpers without importing the server runtime.
import sys
sys.path.insert(0, str(ROOT / "Question Core"))
from question_core.contracts.v1 import QuestionContent, canonical_question_fingerprint

url = os.environ["QCORE_DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://")
con = psycopg2.connect(url)
con.set_session(readonly=True, autocommit=False)
cur = con.cursor()


def text_norm(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def content_parts(content):
    """Fingerprint-like semantic parts used only for evidence/classification."""
    from question_core.contracts.v1 import (
        Asset, ChemicalBlock, ImageBlock, MaterialRef, MathBlock, TableBlock, TextBlock,
    )
    mats = {m.material_id: i for i, m in enumerate(content.materials)}
    assets = {a.asset_id: a for a in content.assets}
    bodies = []
    for body in content.bodies:
        stems = []
        options = []
        for b in body.stem_blocks:
            if isinstance(b, TextBlock):
                stems.append(text_norm(b.text))
            elif isinstance(b, MathBlock):
                stems.append("math:" + text_norm(b.latex))
            elif isinstance(b, ChemicalBlock):
                stems.append("chem:" + text_norm(b.formula))
        for o in body.options:
            vals = []
            for b in o.blocks:
                if isinstance(b, TextBlock):
                    vals.append(text_norm(b.text))
                elif isinstance(b, MathBlock):
                    vals.append("math:" + text_norm(b.latex))
                elif isinstance(b, ImageBlock):
                    a = assets.get(b.asset_id)
                    vals.append("image:" + (a.content_hash or "" if a else ""))
            options.append((o.label, vals))
        bodies.append({"stem": stems, "options": options, "materials": list(body.material_ids)})
    asset_rows = sorted(
        ({"role": a.asset_role, "hash": a.content_hash, "mime": a.mime_type}
         for a in content.assets if a.content_hash),
        key=lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False),
    )
    return {"bodies": bodies, "assets": asset_rows, "materials": len(content.materials)}


def stem_hash(content):
    parts = content_parts(content)
    stems = [b["stem"] for b in parts["bodies"]]
    return "stem1_" + hashlib.sha256(
        json.dumps(stems, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def diff_dimensions(a, b):
    pa, pb = content_parts(a), content_parts(b)
    dims = []
    if pa["bodies"] != pb["bodies"]:
        # Distinguish option/geometry/text structural differences conservatively.
        for x, y in zip(pa["bodies"], pb["bodies"]):
            if x.get("options") != y.get("options"):
                dims.append("OPTION_VARIANT")
            if len(x.get("stem", [])) != len(y.get("stem", [])):
                dims.append("STEM_VARIANT")
        if pa.get("materials") != pb.get("materials"):
            dims.append("CONTEXT_SHARED")
    if pa.get("assets") != pb.get("assets"):
        dims.append("FIGURE_VARIANT")
    # Formula differences may already be in stem text; identify math tokens.
    ma = any("math:" in s for body in pa["bodies"] for s in body["stem"])
    mb = any("math:" in s for body in pb["bodies"] for s in body["stem"])
    if ma or mb:
        if pa["bodies"] != pb["bodies"]:
            dims.append("FORMULA_VARIANT")
    if not dims and pa != pb:
        dims.append("CONTENT_VARIANT")
    return sorted(set(dims))


def read_candidate_groups():
    rows = list(csv.DictReader(CANDIDATES.open(encoding="utf-8-sig", newline="")))
    groups = {}
    for row in rows:
        qids = [x for x in (row["source_question_ids"] or "").split("|") if x]
        groups[row["candidate_group_id"]] = {
            "group_id": row["candidate_group_id"],
            "qids": qids,
            "content_hash": row["content_hash"],
            "declared_revisions": [x for x in (row["revision_ids"] or "").split("|") if x],
            "declared_docs": [x for x in (row["source_document_ids"] or "").split("|") if x],
            "declared_instances": [x for x in (row["instance_ids"] or "").split("|") if x],
        }
    return groups


groups = read_candidate_groups()
all_qids = sorted({q for g in groups.values() for q in g["qids"]})
membership_counts = Counter(q for g in groups.values() for q in g["qids"])
shared_qids = {q for q, n in membership_counts.items() if n > 1}

# latest revisions and all revisions
cur.execute("""
select r.question_id::text, r.revision_id::text, r.revision_number, r.content_hash,
       r.payload, r.state, r.contract_created_at
from qcore_revisions r
where r.question_id = ANY(%s::uuid[])
order by r.question_id, r.revision_number desc
""", (all_qids,))
rev_rows = cur.fetchall()
by_qid_revs = defaultdict(list)
for qid, rid, num, ch, payload, state, created in rev_rows:
    try:
        content = QuestionContent.model_validate(payload["content"])
        fp = canonical_question_fingerprint(content)
        sh = stem_hash(content)
    except Exception:
        content, fp, sh = None, None, None
    by_qid_revs[qid].append({
        "revision_id": rid, "revision_number": num, "content_hash": ch,
        "content": content, "fingerprint": fp, "stem_hash": sh,
        "answers": json.dumps(payload.get("answers"), ensure_ascii=False, sort_keys=True),
        "explanation": json.dumps(payload.get("explanation_blocks"), ensure_ascii=False, sort_keys=True),
        "created_at": created,
    })

cur.execute("""
select i.question_id::text, i.instance_id::text, i.source_document_id,
       i.payload->>'paper_segment_id', i.section, i.printed_number, i.ordinal
from qcore_question_instances i
where i.question_id = ANY(%s::uuid[])
""", (all_qids,))
by_qid_instances = defaultdict(list)
for qid, iid, doc, seg, section, printed, ordinal in cur.fetchall():
    by_qid_instances[qid].append({
        "instance_id": iid, "source_document_id": doc, "paper_segment_id": seg,
        "section": section, "printed_number": printed, "ordinal": ordinal,
    })

cur.execute("""
select distinct on (question_id) question_id::text, snapshot->>'publication'
from qcore_state_history
where question_id = ANY(%s::uuid[])
order by question_id, position desc
""", (all_qids,))
published = {qid: pub for qid, pub in cur.fetchall()}

# Candidate source refs for evidence.
cur.execute("""
select q.question_id::text, c.payload
from qcore_questions q
join qcore_candidates c
  on q.identity_fingerprint = c.payload->'core'->>'identity_fingerprint'
where q.question_id = ANY(%s::uuid[])
""", (all_qids,))
source_by_qid = {}
for qid, payload in cur.fetchall():
    source_by_qid[qid] = (payload or {}).get("source") or {}


def latest(qid):
    revs = by_qid_revs.get(qid) or []
    return revs[0] if revs else None


def source_evidence(qid):
    s = source_by_qid.get(qid) or {}
    md = ((s.get("source_md_ref") or {}).get("locator_uri") or "")
    manifest = ((s.get("manifest_ref") or {}).get("locator_uri") or "")
    pdf = ((s.get("source_pdf_ref") or {}).get("locator_uri") or "")
    pdf_hash = ((s.get("source_pdf_ref") or {}).get("content_hash") or "")
    md_hash = ((s.get("source_md_ref") or {}).get("content_hash") or "")
    md_path = Path(md) if md else None
    manifest_path = Path(manifest) if manifest else None
    pdf_path = Path(pdf) if pdf else None
    if manifest_path is not None and manifest_path.is_file():
        if md_path is not None and not md_path.is_absolute():
            md_path = manifest_path.parent / md_path
        if pdf_path is not None and not pdf_path.is_absolute():
            pdf_path = manifest_path.parent / pdf_path
    return {
        "source_document_id": s.get("source_document_id") or "",
        "source_grade": s.get("grade") or "",
        "source_subject": s.get("subject") or "",
        "source_md": str(md_path or ""),
        "manifest": str(manifest_path or ""),
        "source_pdf": str(pdf_path or ""),
        "source_pdf_hash": pdf_hash,
        "source_md_hash": md_hash,
        "md_exists": bool(md_path and md_path.is_file()),
        "manifest_exists": bool(manifest_path and manifest_path.is_file()),
        "pdf_exists": bool(pdf_path and pdf_path.is_file()),
    }


def question_data(qid):
    rev = latest(qid)
    s = source_evidence(qid)
    instances = by_qid_instances.get(qid, [])
    return {
        "qid": qid,
        "latest_revision": rev,
        "fingerprint": rev["fingerprint"] if rev else None,
        "stem_hash": rev["stem_hash"] if rev else None,
        "content_hash": rev["content_hash"] if rev else None,
        "published": published.get(qid, "unknown"),
        "instances": instances,
        "source": s,
    }


def asset_refs_for(q):
    rev = q.get("latest_revision")
    if not rev:
        return ""
    return "|".join(sorted(
        a.asset_id + ":" + (a.content_hash or "")
        for a in rev["content"].assets if a.content_hash
    ))


# Group audit + pairwise
group_rows = []
pair_rows = []
same_groups = []
similar_pairs = []
unresolved = []
unrelated = []
for gid, g in sorted(groups.items()):
    members = []
    for qid in g["qids"]:
        if qid not in [m["qid"] for m in members]:
            members.append(question_data(qid))
    qids = [m["qid"] for m in members]
    all_instances = sorted({i["instance_id"] for m in members for i in m["instances"]})
    all_revisions = sorted({r["revision_id"] for q in qids for r in by_qid_revs.get(q, [])})
    group_rows.append({
        "candidate_group_id": gid,
        "declared_content_hash": g["content_hash"],
        "member_count": len(qids),
        "declared_member_count": len(g["qids"]),
        "unique_question_count": len(set(qids)),
        "revision_count": len(all_revisions),
        "instance_count": len(all_instances),
        "source_document_count": len({i["source_document_id"] for m in members for i in m["instances"]}),
        "published_count": sum(1 for m in members if m["published"] == "published"),
        "shared_across_candidate_groups": "|".join(q for q in qids if q in shared_qids),
        "candidate_member_qids": "|".join(qids),
        "group_has_overlap": len(set(qids)) != len(qids),
        "classification": "",
        "notes": "",
    })
    # pairwise combinations
    group_counts = Counter()
    for i in range(len(members)):
        for j in range(i + 1, len(members)):
            a, b = members[i], members[j]
            if not a["latest_revision"] or not b["latest_revision"]:
                cls = "UNRESOLVED"
                dims = []
                reason = "missing latest revision payload"
            elif (
                a["fingerprint"]
                and b["fingerprint"]
                and a["fingerprint"] == b["fingerprint"]
            ):
                source_ready = all(
                    m["source"].get("manifest_exists")
                    and m["source"].get("md_exists")
                    and m["source"].get("pdf_exists")
                    for m in (a, b)
                )
                if source_ready:
                    cls = "SAME_QUESTION"
                    dims = ["EXACT_CANONICAL_CONTENT", "SOURCE_ARTIFACTS_PRESENT"]
                    reason = "identical canonical fingerprint and both source packages present"
                else:
                    cls = "UNRESOLVED"
                    dims = []
                    reason = "identical canonical fingerprint but original source artifacts are missing"
            elif a["stem_hash"] and b["stem_hash"] and a["stem_hash"] == b["stem_hash"]:
                cls = "SIMILAR_QUESTION"
                dims = diff_dimensions(a["latest_revision"]["content"], b["latest_revision"]["content"])
                reason = "same stem; semantic structure differs"
            else:
                cls = "UNRESOLVED"
                dims = []
                reason = "candidate group lacks sufficient content evidence for identity or similarity"
            group_counts[cls] += 1
            row = {
                "candidate_group_id": gid,
                "candidate_group_ids": gid,
                "question_a_id": a["qid"],
                "question_b_id": b["qid"],
                "classification": cls,
                "relation_dimensions": "|".join(dims),
                "same_question_evidence": (
                    "fingerprint=" + (a["fingerprint"] or "")
                    + ";md=" + ("present" if a["source"].get("md_exists") and b["source"].get("md_exists") else "missing")
                    + ";manifest=" + ("present" if a["source"].get("manifest_exists") and b["source"].get("manifest_exists") else "missing")
                    if cls == "SAME_QUESTION" else ""
                ),
                "similarity_evidence": reason,
                "difference_summary": "source/instance differences only" if cls == "SAME_QUESTION" else reason,
                "source_refs": "|".join(sorted({
                    a["source"].get("source_document_id", ""),
                    b["source"].get("source_document_id", ""),
                } - {""})),
                "asset_refs": "|".join(filter(None, [asset_refs_for(a), asset_refs_for(b)])),
                "confidence": "high" if cls == "SAME_QUESTION" else "low",
                "review_status": "OWNER_REVIEW_ONLY",
                "decision_reason": reason,
            }
            pair_rows.append(row)
            if cls == "SAME_QUESTION":
                same_groups.append(gid)
            elif cls == "SIMILAR_QUESTION":
                similar_pairs.append(row)
            elif cls == "UNRESOLVED":
                unresolved.append(row)
            else:
                unrelated.append(row)
    group_row = group_rows[-1]
    if group_counts:
        if len(group_counts) == 1:
            group_row["classification"] = next(iter(group_counts))
        else:
            group_row["classification"] = "MIXED"
        group_row["notes"] = ";".join(f"{k}={v}" for k, v in sorted(group_counts.items()))
    else:
        group_row["classification"] = "UNRESOLVED"
        group_row["notes"] = "group has fewer than two unique members"

# Candidate groups may overlap (126 shared Question appearances); collapse the
# same undirected pair into one audit row while retaining every source group.
deduped_pairs = {}
for row in pair_rows:
    key = tuple(sorted((row["question_a_id"], row["question_b_id"])))
    if key not in deduped_pairs:
        deduped_pairs[key] = dict(row)
        continue
    existing = deduped_pairs[key]
    groups_for_pair = existing["candidate_group_ids"].split("|")
    if row["candidate_group_id"] not in groups_for_pair:
        groups_for_pair.append(row["candidate_group_id"])
    existing["candidate_group_ids"] = "|".join(groups_for_pair)
    if existing["classification"] != row["classification"]:
        existing["classification"] = "UNRESOLVED"
        existing["decision_reason"] = (
            "pair appears under overlapping candidate groups with conflicting "
            "classification; retained as unresolved"
        )
        existing["confidence"] = "low"
pair_rows = list(deduped_pairs.values())
unresolved = [r for r in pair_rows if r["classification"] == "UNRESOLVED"]
similar_pairs = [r for r in pair_rows if r["classification"] == "SIMILAR_QUESTION"]
unrelated = [r for r in pair_rows if r["classification"] == "UNRELATED"]

# Similarity pairs across all candidate members sharing the exact same stem
stem_groups = defaultdict(list)
for qid in all_qids:
    q = question_data(qid)
    if q["stem_hash"] and q["fingerprint"]:
        stem_groups[q["stem_hash"]].append(q)
extra_similar = []
for sh, qs in stem_groups.items():
    qs = sorted(qs, key=lambda x: x["qid"])
    for i in range(len(qs)):
        for j in range(i + 1, len(qs)):
            a, b = qs[i], qs[j]
            if a["fingerprint"] == b["fingerprint"]:
                continue
            dims = diff_dimensions(a["latest_revision"]["content"], b["latest_revision"]["content"])
            row = {
                "question_a_id": a["qid"],
                "question_b_id": b["qid"],
                "relation_type": "SIMILAR_QUESTION",
                "relation_dimensions": "|".join(dims),
                "shared_content": "identical normalized stem",
                "different_content": "|".join(dims),
                "evidence_refs": "|".join(sorted({
                    a["source"].get("source_document_id", ""),
                    b["source"].get("source_document_id", ""),
                } - {""})),
                "asset_refs": "|".join(filter(None, [asset_refs_for(a), asset_refs_for(b)])),
                "teaching_relationship": "candidate for variant/similarity review",
                "recommendation_value": "review_required",
                "confidence": "medium",
                "review_status": "OWNER_REVIEW_ONLY",
            }
            extra_similar.append(row)

# Canonical proposals
canonical_rows = []
same_group_ids = {
    row["candidate_group_id"]
    for row in group_rows
    if row["classification"] == "SAME_QUESTION"
}
for gid, g in sorted(groups.items()):
    if gid not in same_group_ids:
        continue
    members = []
    seen = set()
    for qid in g["qids"]:
        if qid in seen:
            continue
        seen.add(qid)
        members.append(question_data(qid))
    def score(m):
        revs = by_qid_revs.get(m["qid"], [])
        return (
            1 if m["published"] == "published" else 0,
            len(revs),
            revs[0]["revision_number"] if revs else 0,
            m["qid"],
        )
    if not members:
        continue
    canonical = max(members, key=score)
    answers = {m["latest_revision"]["answers"] if m["latest_revision"] else "" for m in members}
    explanations = {m["latest_revision"]["explanation"] if m["latest_revision"] else "" for m in members}
    pub_states = {m["published"] for m in members}
    conflict = (
        len(answers) > 1 or len(explanations) > 1 or len(pub_states) > 1
    )
    canonical_rows.append({
        "candidate_group_id": gid,
        "canonical_question_id": canonical["qid"],
        "member_question_ids": "|".join(m["qid"] for m in members),
        "member_instance_ids": "|".join(sorted({i["instance_id"] for m in members for i in m["instances"]})),
        "member_revision_ids": "|".join(sorted({r["revision_id"] for m in members for r in by_qid_revs.get(m["qid"], [])})),
        "source_count": len({i["source_document_id"] for m in members for i in m["instances"]}),
        "answer_conflict": "YES" if len(answers) > 1 else "NO",
        "explanation_conflict": "YES" if len(explanations) > 1 else "NO",
        "published_state_conflict": "YES" if len(pub_states) > 1 else "NO",
        "merge_risk": "HIGH" if conflict else "MEDIUM",
        "canonical_reason": (
            "published/stable/revision-rich candidate; all compared members have identical "
            "canonical content; Owner review required"
        ),
        "proposed_action": "DO_NOT_MERGE_IN_AUDIT; future Owner-approved canonicalization only",
    })

# Impact rows
impact_rows = []
for gid, g in sorted(groups.items()):
    qids = list(dict.fromkeys(g["qids"]))
    members = [question_data(q) for q in qids]
    impact_rows.append({
        "candidate_group_id": gid,
        "questions": len(qids),
        "instances": sum(len(m["instances"]) for m in members),
        "revisions": sum(len(by_qid_revs.get(q, [])) for q in qids),
        "source_documents": len({i["source_document_id"] for m in members for i in m["instances"]}),
        "published_questions": sum(1 for m in members if m["published"] == "published"),
        "unpublished_questions": sum(1 for m in members if m["published"] != "published"),
        "instances_preserved_if_merged": sum(len(m["instances"]) for m in members),
        "revisions_preserved_if_merged": sum(len(by_qid_revs.get(q, [])) for q in qids),
        "dry_run_result": "NO_WRITE; all instances/revisions remain",
    })

# Evidence index
evidence_rows = []
for qid in all_qids:
    q = question_data(qid)
    s = q["source"]
    for instance in q["instances"] or [{"instance_id": "", "source_document_id": ""}]:
        rev = q["latest_revision"]
        evidence_rows.append({
            "question_id": qid,
            "instance_id": instance.get("instance_id", ""),
            "revision_id": rev["revision_id"] if rev else "",
            "source_document_id": instance.get("source_document_id", "") or s.get("source_document_id", ""),
            "source_file": s.get("source_pdf", ""),
            "source_sha256": s.get("source_pdf_hash", ""),
            "manifest": s.get("manifest", ""),
            "source_md": s.get("source_md", ""),
            "source_md_sha256": s.get("source_md_hash", ""),
            "asset_refs": "|".join(sorted(
                a.asset_id + ":" + (a.content_hash or "")
                for a in (q["latest_revision"]["content"].assets if q["latest_revision"] else [])
                if a.content_hash
            )),
            "md_exists": s.get("md_exists", False),
            "manifest_exists": s.get("manifest_exists", False),
            "pdf_exists": s.get("pdf_exists", False),
            "evidence_note": "candidate source refs; original file existence checked only for supplied locator",
        })

cur.close()
con.close()

# Write outputs
def write_csv(name, rows, fields=None):
    if not rows:
        (OUT / name).write_text("", encoding="utf-8")
        return
    fields = fields or list(rows[0].keys())
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


write_csv("03_CANDIDATE_GROUP_AUDIT.csv", group_rows)
write_csv("04_PAIRWISE_CLASSIFICATION.csv", pair_rows)
write_csv("05_SAME_QUESTION_CANONICAL_PROPOSALS.csv", canonical_rows)
write_csv("06_SIMILAR_QUESTION_RELATIONSHIPS.csv", similar_pairs + extra_similar)
write_csv("07_UNRESOLVED_AND_UNRELATED.csv", unresolved + unrelated)
write_csv("08_REVISION_AND_INSTANCE_IMPACT.csv", impact_rows)
write_csv("13_EVIDENCE_INDEX.csv", evidence_rows)

counts = Counter(r["classification"] for r in pair_rows)
group_sizes = Counter(r["member_count"] for r in group_rows)
group_classes = Counter(r["classification"] for r in group_rows)
summary = {
    "groups": len(groups),
    "group_size_distribution": dict(group_sizes),
    "group_classification": dict(group_classes),
    "unique_questions": len(all_qids),
    "member_rows": sum(len(g["qids"]) for g in groups.values()),
    "cross_group_shared_questions": len(shared_qids),
    "pairwise_rows": len(pair_rows),
    "pairwise_counts": dict(counts),
    "unrelated_pairs": len(unrelated),
    "unresolved_pairs": len(unresolved),
    "similar_relationship_rows": len(extra_similar),
    "similarity_pairs_from_candidate_members": len(similar_pairs),
    "cross_stem_similarity_pairs": len(extra_similar),
    "canonical_proposals": len(canonical_rows),
    "evidence_rows": len(evidence_rows),
}
(OUT / "00_EXECUTIVE_SUMMARY.md").write_text(
    "# QCore Historical Identity / Similarity Reconciliation - Executive Summary\n\n"
    + "\n".join(f"- {k}: {v}" for k, v in summary.items())
    + "\n\n**Read-only audit. No production data was written.**\n",
    encoding="utf-8",
)
(OUT / "01_BASELINE_AND_SCOPE.md").write_text(
    "# Baseline and scope\n\n"
    f"- Candidate groups: {len(groups)}\n"
    f"- Group size distribution: {dict(group_sizes)}\n"
    f"- Candidate member rows: {sum(len(g['qids']) for g in groups.values())}\n"
    f"- Unique candidate questions: {len(all_qids)}\n"
    f"- Questions shared across candidate groups: {len(shared_qids)}\n"
    f"- Pairwise rows: {len(pair_rows)}\n"
    f"- Pairwise classification: {dict(counts)}\n"
    "- Candidate groups are not assumed to be disjoint: 8,301 member rows reduce to "
    "8,175 unique Questions; 126 membership appearances are shared across groups.\n"
    "- Source: production QCore read-only, candidate CSV and existing source packages.\n\n"
    "4,019 is candidate group count, not confirmed same-question count. "
    "SAME_QUESTION requires canonical fingerprint equality and source package presence; "
    "missing source artifacts are UNRESOLVED rather than silently accepted.\n",
    encoding="utf-8",
)
(OUT / "09_DRY_RUN_SUMMARY.md").write_text(
    "# Dry-run summary\n\n"
    "- Dry-run outputs are local CSV/Markdown only; no SQL writes and no writes to the isolated DB.\n"
    "- No Question, Instance, Revision, Candidate or Publication was changed.\n"
    "- Canonical proposals are review-only; no merge executed.\n"
    "- Every Instance and Revision is preserved in impact rows.\n"
    f"- SAME_QUESTION groups with canonical proposals: {len(canonical_rows)}.\n"
    "- Future merge requires separate Owner authorization, backup and rollback.\n",
    encoding="utf-8",
)

print(json.dumps(summary, ensure_ascii=False))
