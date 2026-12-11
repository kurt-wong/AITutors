# -*- coding: utf-8 -*-
"""Backfill canonical_fingerprint for identity groups from their canonical Question."""
from __future__ import annotations
import os, sys, psycopg2
from pathlib import Path
sys.path.insert(0, str(Path(r"D:\Project\AITutors\Question Core")))
from question_core.contracts.v1 import QuestionContent, canonical_question_fingerprint

url = os.environ["QCORE_DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://")
con = psycopg2.connect(url); con.autocommit = False; cur = con.cursor()
cur.execute("select identity_group_id::text, canonical_question_id::text from qcore_question_identity_groups")
groups = cur.fetchall()
qids = sorted({q for _, q in groups})
cur.execute("""
select distinct on (question_id) question_id::text, payload
from qcore_revisions where question_id = ANY(%s::uuid[])
order by question_id, revision_number desc
""", (qids,))
fp = {}
for q, payload in cur.fetchall():
    try:
        fp[q] = canonical_question_fingerprint(QuestionContent.model_validate(payload["content"]))
    except Exception:
        fp[q] = None
updates = [(fp.get(q), g) for g, q in groups if fp.get(q)]
for fingerprint, gid in updates:
    cur.execute("update qcore_question_identity_groups set canonical_fingerprint=%s where identity_group_id=%s", (fingerprint, gid))
con.commit()
print({"groups": len(groups), "fingerprints_written": len(updates), "missing": len(groups) - len(updates)})
cur.close(); con.close()
