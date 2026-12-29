# -*- coding: utf-8 -*-
"""Approximate text blocking over all Questions (read-only, audit-only)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import psycopg2

ROOT = Path(r"D:\Project\AITutors")
OUT = ROOT / "docs" / "reports" / "qcore_full_historical_identity_recognition_completion_01"
sys.path.insert(0, str(ROOT / "Question Core"))
from question_core.contracts.v1 import QuestionContent, TextBlock, MathBlock, ChemicalBlock

url = os.environ["QCORE_DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://")
con = psycopg2.connect(url)
con.set_session(readonly=True)
cur = con.cursor()
cur.execute("""
select q.question_id::text, r.payload
from qcore_questions q
join lateral (
  select * from qcore_revisions r where r.question_id=q.question_id
  order by revision_number desc limit 1
) r on true
""")
sigs = {}
texts = {}
seen = 0
for qid, payload in cur:
    try:
        ct = QuestionContent.model_validate(payload["content"])
        parts = []
        for body in ct.bodies:
            for b in body.stem_blocks:
                if isinstance(b, TextBlock):
                    parts.append(b.text or "")
                elif isinstance(b, MathBlock):
                    parts.append(b.latex or "")
                elif isinstance(b, ChemicalBlock):
                    parts.append(b.formula or "")
            for o in body.options:
                for b in o.blocks:
                    if isinstance(b, TextBlock):
                        parts.append(b.text or "")
        text = re.sub(r"\s+", "", "".join(parts))
        texts[qid] = text
        shingles = {text[i:i + 4] for i in range(max(0, len(text) - 3))}
        vals = sorted((hash(s) & ((1 << 64) - 1)) for s in shingles)
        # bottom-16 sketch; a stable within-run approximate signature
        sigs[qid] = tuple(vals[:16])
    except Exception:
        sigs[qid] = ()
cur.close()
con.close()

# LSH 4 bands x 4 values; candidates sharing a band.
buckets = defaultdict(list)
for q, sig in sigs.items():
    if len(sig) < 16:
        continue
    for band in range(4):
        key = (band,) + sig[band * 4:band * 4 + 4]
        buckets[key].append(q)
pairs = set()
for qs in buckets.values():
    if len(qs) < 2:
        continue
    for i in range(len(qs)):
        for j in range(i + 1, len(qs)):
            pairs.add(tuple(sorted((qs[i], qs[j]))))
rows = []
for a, b in sorted(pairs):
    ta, tb = texts.get(a, ""), texts.get(b, "")
    ga = {ta[i:i + 3] for i in range(max(0, len(ta) - 2))}
    gb = {tb[i:i + 3] for i in range(max(0, len(tb) - 2))}
    union = len(ga | gb) or 1
    score = len(ga & gb) / union
    if score < 0.90:
        continue
    rows.append({
        "question_a_id": a, "question_b_id": b,
        "method": "approx_char3_jaccard",
        "text_jaccard": round(score, 4),
        "evidence": "approximate character 3-gram Jaccard after sketch blocking; audit-only",
        "review_status": "AUDIT_ONLY",
    })
with (OUT / "identity_approx_text_candidates.jsonl").open("w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(json.dumps({"questions": len(sigs), "candidate_pairs": len(rows), "texts": len(texts)}))

