# -*- coding: utf-8 -*-
"""Read-only recovery/lineage audit for unresolved historical candidates."""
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
FIRST = ROOT / "docs" / "reports" / "qcore_historical_identity_similarity_reconciliation_01"
OUT = ROOT / "docs" / "reports" / "qcore_historical_unresolved_evidence_recovery_01"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "Question Core"))
from question_core.contracts.v1 import QuestionContent, canonical_question_fingerprint

url = os.environ["QCORE_DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://")
con = psycopg2.connect(url)
con.set_session(readonly=True)
cur = con.cursor()


def read(name):
    with (FIRST / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_stem(content):
    from question_core.contracts.v1 import TextBlock, MathBlock, ChemicalBlock
    values = []
    for body in content.bodies:
        for b in body.stem_blocks:
            if isinstance(b, TextBlock):
                values.append(re.sub(r"\s+", " ", b.text).strip())
            elif isinstance(b, MathBlock):
                values.append("math:" + b.latex.strip())
            elif isinstance(b, ChemicalBlock):
                values.append("chem:" + b.formula.strip())
    return "\n".join(values)


def content_parts(content):
    from question_core.contracts.v1 import (
        ImageBlock, TextBlock, MathBlock, ChemicalBlock,
    )
    assets = {a.asset_id: a for a in content.assets}
    bodies = []
    for body in content.bodies:
        stems, options = [], []
        for b in body.stem_blocks:
            if isinstance(b, TextBlock):
                stems.append(re.sub(r"\s+", " ", b.text).strip())
            elif isinstance(b, MathBlock):
                stems.append("math:" + b.latex.strip())
            elif isinstance(b, ChemicalBlock):
                stems.append("chem:" + b.formula.strip())
        for o in body.options:
            vals = []
            for b in o.blocks:
                if isinstance(b, TextBlock):
                    vals.append(re.sub(r"\s+", " ", b.text).strip())
                elif isinstance(b, MathBlock):
                    vals.append("math:" + b.latex.strip())
                elif isinstance(b, ImageBlock):
                    a = assets.get(b.asset_id)
                    vals.append("image:" + (a.content_hash or "" if a else ""))
            options.append((o.label, vals))
        bodies.append({"stem": stems, "options": options})
    return {"bodies": bodies, "assets": sorted(
        (a.asset_role, a.content_hash) for a in content.assets if a.content_hash
    )}


def dims(a, b):
    pa, pb = content_parts(a), content_parts(b)
    out = []
    if pa["bodies"] != pb["bodies"]:
        for x, y in zip(pa["bodies"], pb["bodies"]):
            if x.get("options") != y.get("options"):
                out.append("OPTION_VARIANT")
            if len(x.get("stem", [])) != len(y.get("stem", [])):
                out.append("STEM_VARIANT")
    if pa["assets"] != pb["assets"]:
        out.append("FIGURE_VARIANT")
    if any("math:" in s for body in pa["bodies"] for s in body["stem"]) or any(
        "math:" in s for body in pb["bodies"] for s in body["stem"]
    ):
        if pa["bodies"] != pb["bodies"]:
            out.append("FORMULA_VARIANT")
    return sorted(set(out))


# First-round unresolved scope
evidence = read("13_EVIDENCE_INDEX.csv")
missing = [r for r in evidence if r["manifest_exists"] == "False" or r["pdf_exists"] == "False"]
evidence_by_qid = defaultdict(list)
for r in evidence:
    evidence_by_qid[r["question_id"]].append(r)
first_pairs_file = read("04_PAIRWISE_CLASSIFICATION.csv")
unresolved_pair_qids = {
    q
    for r in first_pairs_file
    if r["classification"] == "UNRESOLVED"
    for q in (r["question_a_id"], r["question_b_id"])
}
# Collapse by Question, retaining all instances.
by_qid = defaultdict(list)
for r in missing:
    by_qid[r["question_id"]].append(r)
all_qids = sorted(by_qid)
latest_qids = sorted(set(all_qids) | unresolved_pair_qids)
print("scope qids", len(all_qids), "reclass qids", len(latest_qids), "source docs", len({r["source_document_id"] for r in missing}))

# Build a read-only package index by source document directory.
source_docs = {r["source_document_id"] for r in missing if r["source_document_id"]}
roots = [ROOT / "Question Core" / "runs", ROOT / "Preprocessing" / "runs", ROOT / "DeepTutor" / "runs", ROOT / "ARCHIVE"]
prune = {".git", "node_modules", ".venv", "__pycache__", ".pytest_cache", "site-packages", "cache"}
dirs_by_doc = defaultdict(list)
for root in roots:
    if not root.is_dir():
        continue
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in prune]
        name = Path(dp).name
        if name in source_docs:
            dirs_by_doc[name].append(Path(dp))

# Original inputs are commonly stored outside the generated package. The
# manifest source.path is authoritative for the original filename; only the
# original root is searched, never rewritten.
SOURCE_ROOTS = [
    ROOT / "Preprocessing" / "original",
    ROOT / "Preprocessing" / "maintainess",
    ROOT / "Preprocessing",
    ROOT / "Question Core" / "runs",
    ROOT / "ARCHIVE",
]


def locate_original(relative_path: str) -> Path | None:
    if not relative_path:
        return None
    rel = Path(relative_path)
    for root in SOURCE_ROOTS:
        p = root / rel
        if p.is_file():
            return p
    if rel.is_absolute() and rel.is_file():
        return rel
    return ORIGINAL_BY_NAME.get(rel.name)


# Build a basename index for historical original inputs. This is read-only and
# needed because manifest source.path is relative to an original-material root
# that varies by grade/year.
ORIGINAL_BY_NAME = {}
for root in (ROOT / "Preprocessing" / "original", ROOT / "Preprocessing" / "maintainess", ROOT / "ARCHIVE"):
    if not root.is_dir():
        continue
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in prune]
        for fn in fns:
            ORIGINAL_BY_NAME.setdefault(fn, Path(dp) / fn)


preferred = {}
for doc, dirs in dirs_by_doc.items():
    scored = []
    for d in dirs:
        has_manifest = (d / "manifest.json").is_file()
        has_pdf = (d / "source.pdf").is_file()
        has_md = (d / "source.md").is_file()
        has_docx = any((d / n).is_file() for n in ("source.docx", "source.doc"))
        score = (has_manifest + has_pdf + has_md + has_docx, "prod_packages_v2" in str(d))
        scored.append((score, d))
    scored.sort(reverse=True, key=lambda x: x[0])
    preferred[doc] = scored[0][1] if scored else None

# DB data for scope
cur.execute("""
select r.question_id::text, r.revision_id::text, r.revision_number, r.content_hash, r.payload
from qcore_revisions r
where r.question_id = ANY(%s::uuid[])
order by r.question_id, r.revision_number desc
""", (latest_qids,))
latest = {}
for qid, rid, num, ch, payload in cur.fetchall():
    if qid in latest:
        continue
    try:
        content = QuestionContent.model_validate(payload["content"])
        latest[qid] = {
            "revision_id": rid,
            "content_hash": ch,
            "content": content,
            "fingerprint": canonical_question_fingerprint(content),
            "stem": norm_stem(content),
            "answers": json.dumps(payload.get("answers"), ensure_ascii=False, sort_keys=True),
            "explanation": json.dumps(payload.get("explanation_blocks"), ensure_ascii=False, sort_keys=True),
        }
    except Exception:
        latest[qid] = None

# Source/instance metadata from DB (actual, not only first-round index).
cur.execute("""
select i.question_id::text, i.instance_id::text, i.source_document_id,
       i.payload->>'paper_segment_id', i.ordinal, i.section
from qcore_question_instances i
where i.question_id = ANY(%s::uuid[])
""", (all_qids,))
instances = defaultdict(list)
for qid, iid, doc, seg, ordinal, section in cur.fetchall():
    instances[qid].append({
        "instance_id": iid, "source_document_id": doc, "segment": seg,
        "ordinal": ordinal, "section": section,
    })

cur.execute("""
select distinct on (question_id) question_id::text, snapshot->>'publication'
from qcore_state_history
where question_id = ANY(%s::uuid[])
order by question_id, position desc
""", (all_qids,))
published = dict(cur.fetchall())

# Original-file and manifest recovery rows
recovery_rows = []
manifest_rows = []
trace_rows = []
for qid in all_qids:
    doc = (by_qid[qid][0]["source_document_id"] or
           (instances[qid][0]["source_document_id"] if instances[qid] else ""))
    d = preferred.get(doc)
    manifest = d / "manifest.json" if d else None
    pdf = d / "source.pdf" if d else None
    md = d / "source.md" if d else None
    docx = next((d / n for n in ("source.docx", "source.doc") if d and (d / n).is_file()), None)
    manifest_sha = sha256(manifest) if manifest and manifest.is_file() else ""
    manifest_valid = False
    manifest_version = ""
    manifest_data = {}
    if manifest and manifest.is_file():
        try:
            manifest_data = json.loads(manifest.read_text(encoding="utf-8"))
            manifest_valid = isinstance(manifest_data, dict) and bool(
                manifest_data.get("units") is not None
                or manifest_data.get("identity_version")
            )
            manifest_version = str(
                manifest_data.get("model")
                or manifest_data.get("identity_version")
                or manifest_data.get("schema")
                or ""
            )
        except Exception:
            manifest_valid = False
    source_path = str(((manifest_data.get("source") or {}).get("path")) or "")
    expected_sha = str(((manifest_data.get("source") or {}).get("sha256")) or "")
    located = locate_original(source_path) if source_path else None
    original = pdf if (pdf and pdf.is_file()) else (docx if docx else located)
    original_found = bool(original and original.is_file())
    original_sha = sha256(original) if original_found else ""
    hash_status = "UNVERIFIED"
    if expected_sha and original_sha:
        hash_status = "MATCH" if expected_sha.lower() == original_sha.lower() else "MISMATCH"
    manifest_found = bool(manifest and manifest.is_file())
    if original_found and manifest_found:
        recover = (
            "ORIGINAL_AND_MANIFEST_FOUND"
            if hash_status != "MISMATCH"
            else "SOURCE_HASH_MISMATCH"
        )
    elif original_found:
        recover = "ORIGINAL_FOUND_MANIFEST_MISSING"
    elif manifest_found:
        recover = "MANIFEST_FOUND_ORIGINAL_MISSING"
    else:
        recover = "NO_SOURCE_ARTIFACT_FOUND"
    recovery_rows.append({
        "question_id": qid,
        "instance_ids": "|".join(i["instance_id"] for i in instances[qid]),
        "source_document_id": doc,
        "source_directory": str(d or ""),
        "manifest_source_path": source_path,
        "original_path": str(original or ""),
        "original_type": (
            "PDF" if original and original.suffix.lower() == ".pdf"
            else ("DOCX" if original and original.suffix.lower() == ".docx"
                  else ("DOC" if original and original.suffix.lower() == ".doc"
                        else (original.suffix.lstrip(".").upper() if original else "")))
        ),
        "original_found": original_found,
        "original_sha256": original_sha,
        "expected_original_sha256": expected_sha,
        "source_hash_status": hash_status,
        "manifest_path": str(manifest or ""),
        "manifest_found": manifest_found,
        "manifest_valid": manifest_valid,
        "manifest_version": manifest_version,
        "manifest_sha256": manifest_sha,
        "source_md": str(md or ""),
        "recovery_status": recover,
        "priority": (
            "P0_PUBLISHED_MISSING_MANIFEST"
            if published.get(qid) == "published" and not manifest_found
            else (
                "P1_PUBLISHED_MISSING_ORIGINAL"
                if published.get(qid) == "published" and not original_found
                else (
                    "P2_PUBLISHED_RECOVERED"
                    if published.get(qid) == "published"
                    else "P3_NONPUBLISHED_RECOVERED"
                )
            )
        ),
    })
    first_ref = by_qid[qid][0].get("manifest", "")
    if manifest_found:
        audit_error = bool(first_ref and first_ref != str(manifest)) or not bool(first_ref)
        manifest_rows.append({
            "question_id": qid,
            "instance_ids": "|".join(i["instance_id"] for i in instances[qid]),
            "source_document_id": doc,
            "published": published.get(qid, "unknown"),
            "manifest_classification": "MANIFEST_FOUND",
            "audit_index_error": "AUDIT_INDEX_ERROR" if audit_error else "NO",
            "first_round_manifest_ref": first_ref,
            "actual_manifest_path": str(manifest),
            "diff": "first-round ref empty or different from actual recovered path" if audit_error else "same",
            "manifest_sha256": manifest_sha,
            "manifest_valid": manifest_valid,
            "source_directory": str(d or ""),
            "priority": "P0_PUBLISHED_MISSING_MANIFEST" if published.get(qid) == "published" else "P1",
        })
    else:
        cat = "LEGACY_PIPELINE_NO_MANIFEST" if d else "MANIFEST_NOT_FOUND"
        manifest_rows.append({
            "question_id": qid,
            "instance_ids": "|".join(i["instance_id"] for i in instances[qid]),
            "source_document_id": doc,
            "published": published.get(qid, "unknown"),
            "manifest_classification": cat,
            "audit_index_error": "NO",
            "first_round_manifest_ref": first_ref,
            "actual_manifest_path": "",
            "diff": "not found",
            "manifest_sha256": "",
            "manifest_valid": False,
            "source_directory": str(d or ""),
            "priority": "P1",
        })
    trace_rows.append({
        "question_id": qid, "source_document_id": doc,
        "instance_ids": "|".join(i["instance_id"] for i in instances[qid]),
        "revision_id": latest[qid]["revision_id"] if latest.get(qid) else "",
        "published": published.get(qid, "unknown"),
        "source_directory": str(d or ""),
        "original_recovery_status": recover,
        "manifest_recovery_status": "MANIFEST_FOUND" if manifest_found else "MANIFEST_NOT_FOUND",
    })

recovered_qids = {r["question_id"] for r in recovery_rows if r["recovery_status"] == "ORIGINAL_AND_MANIFEST_FOUND"}
source_ready_qids = recovered_qids | {
    r["question_id"]
    for r in evidence
    if r["manifest_exists"] == "True" and r["pdf_exists"] == "True"
}
print("recovered both", len(recovered_qids), "of", len(all_qids))

# Reclassify first-round unresolved pairs
first_pairs = first_pairs_file
target_pairs = [r for r in first_pairs if r["classification"] == "UNRESOLVED"]
reclass = []
for row in target_pairs:
    a, b = row["question_a_id"], row["question_b_id"]
    qa, qb = latest.get(a), latest.get(b)
    if not qa or not qb:
        cls, dimset, reason = "UNRESOLVED", [], "latest revision missing"
    elif qa["fingerprint"] and qa["fingerprint"] == qb["fingerprint"]:
        if a in source_ready_qids and b in source_ready_qids:
            cls, dimset, reason = "SAME_QUESTION", ["EXACT_CANONICAL_CONTENT", "RECOVERED_SOURCE_AND_MANIFEST"], "fingerprint equal after source recovery"
        else:
            cls, dimset, reason = "UNRESOLVED", [], "fingerprint equal but source recovery incomplete"
    elif qa["stem"] and qa["stem"] == qb["stem"]:
        cls, dimset, reason = "SIMILAR_QUESTION", dims(qa["content"], qb["content"]), "same stem after source recovery; content differs"
    else:
        cls, dimset, reason = "UNRESOLVED", [], "no reliable identity or similarity evidence after recovery"
    reclass.append({
        "candidate_group_ids": row.get("candidate_group_ids", row.get("candidate_group_id", "")),
        "question_a_id": a, "question_b_id": b,
        "first_round_classification": "UNRESOLVED",
        "classification": cls, "relation_dimensions": "|".join(dimset),
        "change": (
            "UPGRADED_TO_SAME" if cls == "SAME_QUESTION"
            else ("UPGRADED_TO_SIMILAR" if cls == "SIMILAR_QUESTION" else "RETAINED_UNRESOLVED")
        ),
        "evidence_summary": reason,
        "evidence_recovered": "YES" if a in source_ready_qids and b in source_ready_qids else "NO",
        "source_a": (evidence_by_qid[a][0]["source_document_id"] if evidence_by_qid.get(a) else ""),
        "source_b": (evidence_by_qid[b][0]["source_document_id"] if evidence_by_qid.get(b) else ""),
        "review_status": "OWNER_REVIEW_ONLY",
    })

# Revised group classifications based on member pair states.
first_groups = read("03_CANDIDATE_GROUP_AUDIT.csv")
unresolved_groups = [r for r in first_groups if r["classification"] != "SAME_QUESTION"]
pair_by_key = {}
for r in first_pairs:
    pair_by_key[tuple(sorted((r["question_a_id"], r["question_b_id"])))] = r
revised_groups = []
for g in unresolved_groups:
    qids = [q for q in g["candidate_member_qids"].split("|") if q]
    states = []
    for i in range(len(qids)):
        for j in range(i + 1, len(qids)):
            key = tuple(sorted((qids[i], qids[j])))
            old = pair_by_key.get(key)
            if old is None:
                states.append("UNRESOLVED")
            elif old["classification"] != "UNRESOLVED":
                states.append(old["classification"])
            else:
                n = next((r for r in reclass if tuple(sorted((r["question_a_id"], r["question_b_id"]))) == key), None)
                states.append(n["classification"] if n else "UNRESOLVED")
    if states and all(x == "SAME_QUESTION" for x in states):
        cls = "SAME_QUESTION"
    elif states and all(x == "SIMILAR_QUESTION" for x in states):
        cls = "SIMILAR_QUESTION"
    elif any(x in ("SAME_QUESTION", "SIMILAR_QUESTION") for x in states):
        cls = "MIXED"
    else:
        cls = "UNRESOLVED"
    revised_groups.append({
        "candidate_group_id": g["candidate_group_id"],
        "member_count": g["member_count"],
        "previous_classification": g["classification"],
        "revised_classification": cls,
        "pair_states": "|".join(states),
        "pair_count": len(states),
        "canonical_question_id": (
            max(qids, key=lambda q: (
                1 if published.get(q) == "published" else 0,
                latest.get(q, {}).get("revision_id", "") if latest.get(q) else "",
                q,
            ))
            if cls == "SAME_QUESTION" and qids else ""
        ),
        "canonical_reason": "published/revision-stable deterministic candidate; Owner review required",
        "proposed_action": "DO_NOT_MERGE_IN_AUDIT; future Owner-approved canonicalization only",
    })

unresolved_reasons = []
for r in reclass:
    if r["classification"] != "SAME_QUESTION":
        unresolved_reasons.append({
            "candidate_group_ids": r["candidate_group_ids"],
            "question_a_id": r["question_a_id"],
            "question_b_id": r["question_b_id"],
            "previous_classification": r["first_round_classification"],
            "revised_classification": r["classification"],
            "reason": r["evidence_summary"],
            "source_a": r["source_a"],
            "source_b": r["source_b"],
        })
for g in revised_groups:
    if g["revised_classification"] == "UNRESOLVED":
        unresolved_reasons.append({
            "candidate_group_ids": g["candidate_group_id"],
            "question_a_id": "",
            "question_b_id": "",
            "previous_classification": g["previous_classification"],
            "revised_classification": "UNRESOLVED",
            "reason": "one or more member pairs remain unresolved",
            "source_a": "",
            "source_b": "",
        })

cur.close()
con.close()

# Write
def write(name, rows):
    if not rows:
        (OUT / name).write_text("", encoding="utf-8")
        return
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


write("02_SOURCE_PDF_AND_ORIGINAL_FILE_RECOVERY.csv", recovery_rows)
write("03_MANIFEST_LINEAGE_AUDIT.csv", manifest_rows)
write("04_QUESTION_INSTANCE_SOURCE_TRACE.csv", trace_rows)
write("06_RECLASSIFIED_PAIRWISE_RESULTS.csv", reclass)
write("07_REVISED_GROUP_CLASSIFICATION.csv", revised_groups)
write("09_UNRESOLVED_REASONS.csv", unresolved_reasons)

# Summary
rec = Counter(r["recovery_status"] for r in recovery_rows)
man = Counter(r["manifest_classification"] for r in manifest_rows)
recls = Counter(r["classification"] for r in reclass)
revg = Counter(r["revised_classification"] for r in revised_groups)
unique_docs = len({r["source_document_id"] for r in recovery_rows if r["source_document_id"]})
unique_original = len({r["original_path"] for r in recovery_rows if r["original_found"]})
unique_manifest = len({r["manifest_path"] for r in recovery_rows if r["manifest_found"]})
summary = {
    "missing_question_records": len(recovery_rows),
    "unique_source_documents": unique_docs,
    "unique_original_files_found": unique_original,
    "unique_manifests_found": unique_manifest,
    "recovery_status": dict(rec),
    "original_type": dict(Counter(r["original_type"] for r in recovery_rows)),
    "source_hash_status": dict(Counter(r["source_hash_status"] for r in recovery_rows)),
    "source_hash_mismatch": sum(1 for r in recovery_rows if r["source_hash_status"] == "MISMATCH"),
    "priority": dict(Counter(r["priority"] for r in recovery_rows)),
    "manifest_classification": dict(man),
    "manifest_audit_index_error": dict(Counter(r["audit_index_error"] for r in manifest_rows)),
    "manifest_valid": dict(Counter(r["manifest_valid"] for r in manifest_rows)),
    "first_round_same_groups": sum(1 for r in first_groups if r["classification"] == "SAME_QUESTION"),
    "revised_same_groups": sum(1 for r in revised_groups if r["revised_classification"] == "SAME_QUESTION"),
    "final_same_groups": sum(1 for r in first_groups if r["classification"] == "SAME_QUESTION") + sum(1 for r in revised_groups if r["revised_classification"] == "SAME_QUESTION"),
    "remaining_unresolved_groups": sum(1 for r in revised_groups if r["revised_classification"] != "SAME_QUESTION"),
    "reclassified_pairs": dict(recls),
    "reclassification_change": dict(Counter(r["change"] for r in reclass)),
    "revised_groups": dict(revg),
    "unresolved_reason_rows": len(unresolved_reasons),
}
(OUT / "05_EVIDENCE_RECOVERY_SUMMARY.md").write_text(
    "# Evidence Recovery Summary\n\n"
    + "\n".join(f"- {k}: {v}" for k, v in summary.items())
    + "\n\nAll production queries were SELECT-only; recovery writes are local CSV/Markdown only.\n",
    encoding="utf-8",
)
(OUT / "00_EXECUTIVE_SUMMARY.md").write_text(
    "# Historical Unresolved Evidence Recovery — Executive Summary\n\n"
    + "\n".join(f"- {k}: {v}" for k, v in summary.items())
    + "\n\nMIMO final review: PENDING\n",
    encoding="utf-8",
)
(OUT / "01_BASELINE_AND_SCOPE.md").write_text(
    "# Baseline and scope\n\n"
    f"- First-round unresolved groups: 982 + 1 MIXED\n"
    f"- First-round unresolved pairs: 933\n"
    f"- Missing-evidence Questions audited: {len(recovery_rows)}\n"
    f"- Unique source documents: {unique_docs}\n"
    f"- Unique source manifests recovered: {unique_manifest}\n"
    f"- Unique original files recovered: {unique_original}\n"
    "- Production QCore: read-only; no writes, no migration, no restart.\n",
    encoding="utf-8",
)
print(json.dumps(summary, ensure_ascii=False))
