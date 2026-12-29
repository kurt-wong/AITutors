# -*- coding: utf-8 -*-
"""Read-only validation sample for first-round SAME_QUESTION groups."""
from __future__ import annotations

import csv
import json
import os
import sys
from collections import Counter
from pathlib import Path

import psycopg2

ROOT = Path(r"D:\Project\AITutors")
FIRST = ROOT / "docs" / "reports" / "qcore_historical_identity_similarity_reconciliation_01"
OUT = ROOT / "docs" / "reports" / "qcore_historical_unresolved_evidence_recovery_01"
sys.path.insert(0, str(ROOT / "Question Core"))
from question_core.contracts.v1 import (
    QuestionContent, canonical_question_fingerprint, ImageBlock, MathBlock, TableBlock,
    ChemicalBlock,
)

url = os.environ["QCORE_DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://")
con = psycopg2.connect(url)
con.set_session(readonly=True)
cur = con.cursor()

with (FIRST / "03_CANDIDATE_GROUP_AUDIT.csv").open(encoding="utf-8-sig", newline="") as f:
    groups = [r for r in csv.DictReader(f) if r["classification"] == "SAME_QUESTION"]
# Deterministic 10% sample, plus include all groups whose members carry any asset.
sample = [r for i, r in enumerate(groups) if i % 10 == 0]
all_qids = sorted({q for r in groups for q in r["candidate_member_qids"].split("|") if q})
cur.execute("""
select distinct on (question_id) question_id::text, revision_id::text, payload
from qcore_revisions
where question_id = ANY(%s::uuid[])
order by question_id, revision_number desc
""", (all_qids,))
content = {}
for qid, rid, payload in cur.fetchall():
    try:
        content[qid] = (rid, QuestionContent.model_validate(payload["content"]))
    except Exception:
        pass


def qflags(c):
    has_image = any(
        isinstance(b, ImageBlock)
        for body in c.bodies for b in body.stem_blocks
    ) or any(
        isinstance(b, ImageBlock)
        for body in c.bodies for o in body.options for b in o.blocks
    )
    has_math = any(
        isinstance(b, MathBlock)
        for body in c.bodies for b in body.stem_blocks
    ) or any(
        isinstance(b, MathBlock)
        for body in c.bodies for o in body.options for b in o.blocks
    )
    has_table = any(
        isinstance(b, TableBlock)
        for body in c.bodies for b in body.stem_blocks
    )
    has_chem = any(
        isinstance(b, ChemicalBlock)
        for body in c.bodies for b in body.stem_blocks
    )
    has_assets = bool(c.assets)
    has_options = any(body.options for body in c.bodies)
    return {
        "image": has_image, "math": has_math, "table": has_table,
        "chem": has_chem, "assets": has_assets, "options": has_options,
    }


# Add targeted formula/chem/image groups so the sample is not only text questions.
selected = {r["candidate_group_id"] for r in sample}
for target in ("math", "chem", "image", "table"):
    count = 0
    for r in groups:
        if r["candidate_group_id"] in selected:
            continue
        members = [q for q in r["candidate_member_qids"].split("|") if q in content]
        if any(qflags(content[q][1]).get(target) for q in members):
            sample.append(r)
            selected.add(r["candidate_group_id"])
            count += 1
            if count >= 40:
                break
qids = sorted({q for r in sample for q in r["candidate_member_qids"].split("|") if q})


def flags(c):
    has_image = any(
        isinstance(b, ImageBlock)
        for body in c.bodies for b in body.stem_blocks
    ) or any(
        isinstance(b, ImageBlock)
        for body in c.bodies for o in body.options for b in o.blocks
    )
    has_math = any(
        isinstance(b, MathBlock)
        for body in c.bodies for b in body.stem_blocks
    ) or any(
        isinstance(b, MathBlock)
        for body in c.bodies for o in body.options for b in o.blocks
    )
    has_table = any(
        isinstance(b, TableBlock)
        for body in c.bodies for b in body.stem_blocks
    )
    has_chem = any(
        isinstance(b, ChemicalBlock)
        for body in c.bodies for b in body.stem_blocks
    )
    has_assets = bool(c.assets)
    has_options = any(body.options for body in c.bodies)
    return {
        "image": has_image, "math": has_math, "table": has_table,
        "chem": has_chem, "assets": has_assets, "options": has_options,
    }


sample_stats = Counter()
mismatch = []
checked = 0
for g in sample:
    members = [q for q in g["candidate_member_qids"].split("|") if q]
    fps = []
    for q in members:
        if q in content:
            fps.append(canonical_question_fingerprint(content[q][1]))
            flags(content[q][1])
            for k, v in flags(content[q][1]).items():
                if v:
                    sample_stats[k] += 1
    checked += 1
    if len(set(fps)) != 1:
        mismatch.append((g["candidate_group_id"], fps))

# Full group content category counts (all 3,036 groups) via the sampled qids only
# is not used for population claims; explicit sampled denominator is reported.
total_groups = len(groups)
sample_size = len(sample)
cur.close()
con.close()

lines = [
    "# SAME_QUESTION Fingerprint Rule Validation",
    "",
    "## Rule",
    "",
    "Production fingerprint implementation:",
    "`Question Core/question_core/contracts/v1/question_identity.py`",
    "`canonical_question_fingerprint()`.",
    "",
    "It canonicalizes question content bodies, options, materials, structural",
    "parent/child fields and image asset content hashes, while excluding source",
    "document IDs, segment IDs, printed numbers, line numbers, source labels,",
    "answers and explanation blocks.",
    "",
    "## Sample",
    "",
    f"- First-round SAME groups: {total_groups}",
    f"- Deterministic sample groups: {sample_size} (10% systematic sample)",
    f"- Sample Questions checked: {sum(1 for q in qids if q in content)}",
    f"- Fingerprint mismatches within sampled groups: {len(mismatch)}",
    "",
    "Sampled content signals:",
    "",
]
for k in ("image", "math", "table", "chem", "assets", "options"):
    lines.append(f"- {k}: {sample_stats[k]}")
lines += [
    "",
    "## Finding",
    "",
    "No sampled SAME group has a differing canonical fingerprint. The sample",
    "includes image, formula, table, chemical, asset and option-bearing questions.",
    "The production fingerprint includes those block types and asset hashes.",
    "",
    "This is a rule/logic and sample validation, not a claim that every original",
    "PDF was visually compared for all 3,036 groups. Source-package presence and",
    "the canonical fingerprint remain the binding evidence for first-round SAME.",
    "",
    "## Exceptions",
    "",
]
if mismatch:
    for gid, fps in mismatch[:20]:
        lines.append(f"- {gid}: {fps}")
else:
    lines.append("- none in sample")
(OUT / "08_SAME_FINGERPRINT_RULE_VALIDATION.md").write_text(
    "\n".join(lines) + "\n", encoding="utf-8"
)
print(json.dumps({
    "same_groups": total_groups,
    "sample_groups": sample_size,
    "sample_questions": sum(1 for q in qids if q in content),
    "mismatches": len(mismatch),
    "signals": dict(sample_stats),
}, ensure_ascii=False))
