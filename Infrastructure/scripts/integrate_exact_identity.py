# -*- coding: utf-8 -*-
"""Idempotent production integration of exact identity groups/members."""
from __future__ import annotations
import csv, hashlib, json, os, sys, uuid
from pathlib import Path
import psycopg2, psycopg2.extras

ROOT = Path(r"D:\Project\AITutors")
OUT = ROOT / "docs" / "reports" / "qcore_exact_question_identity_reconciliation_01"
NS = uuid.UUID("f3f5d1a4-6f0e-4e4e-9d1b-6c0a4c2e8a11")
VERSION = "exact-historical-v1"

def read(name):
    with (OUT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def gid(key):
    return uuid.uuid5(NS, "exact-group:" + key)

groups = read("exact_identity_groups.csv")
members = read("exact_identity_group_members.csv")
url = (sys.argv[1] if len(sys.argv) > 1 else os.environ["QCORE_DATABASE_URL"]).replace("postgresql+psycopg2://", "postgresql://")
con = psycopg2.connect(url); psycopg2.extras.register_uuid(); con.autocommit = False
cur = con.cursor()
try:
    cur.execute("select question_id::text from qcore_questions where question_id = ANY(%s::uuid[])", (list({m["question_id"] for m in members}),))
    existing = {r[0] for r in cur.fetchall()}
    missing = {m["question_id"] for m in members} - existing
    if missing:
        raise RuntimeError(f"missing Questions: {sorted(missing)[:5]} count={len(missing)}")
    cur.execute("select group_key, identity_group_id from qcore_question_identity_groups")
    existing_group_ids = {r[0]: r[1] for r in cur.fetchall()}
    group_id_by_key = {}
    for g in groups:
        key = g["exact_identity_group_id"]
        identity_id = existing_group_ids.get(key) or gid(key)
        group_id_by_key[key] = identity_id
        cur.execute("""insert into qcore_question_identity_groups
          (identity_group_id, group_key, canonical_question_id, canonical_fingerprint,
           normalization_version, status)
          values (%s,%s,%s,%s,%s,%s)
          on conflict (group_key) do nothing""",
          (identity_id, key, g["canonical_question_id"], None, VERSION, "ACTIVE_REVIEW"))
    for m in members:
        key = m["exact_identity_group_id"]
        group_id = group_id_by_key[key]
        cur.execute("""insert into qcore_question_identity_group_members
          (member_id, identity_group_id, question_id, is_canonical,
           membership_source, evidence_ref, normalization_version, status)
          values (%s,%s,%s,%s,%s,%s,%s,%s)
          on conflict do nothing""",
          (uuid.uuid5(NS, "exact-member:" + key + ":" + m["question_id"]),
           group_id, m["question_id"],
           m["is_canonical"] == "YES", "exact_identity_reconciliation_01",
           "exact_identity_group_members.csv", VERSION, "ACTIVE_REVIEW"))
    con.commit()
    cur.execute("select count(*) from qcore_question_identity_groups")
    group_count = cur.fetchone()[0]
    cur.execute("select count(*) from qcore_question_identity_group_members")
    member_count = cur.fetchone()[0]
    print(json.dumps({"groups": group_count, "members": member_count, "input_sha256": {n: hashlib.sha256((OUT / n).read_bytes()).hexdigest() for n in ("exact_identity_groups.csv","exact_identity_group_members.csv")}}, ensure_ascii=False))
except Exception:
    con.rollback(); raise
finally:
    cur.close(); con.close()
