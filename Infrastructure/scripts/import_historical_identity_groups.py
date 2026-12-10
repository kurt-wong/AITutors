# -*- coding: utf-8 -*-
"""Import audited historical identity groups into the formal QCore relation model.

Idempotent: unique constraints + ON CONFLICT DO NOTHING. The script does not
update Question, Revision or Instance rows.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
import uuid
from pathlib import Path

import psycopg2
import psycopg2.extras

ROOT = Path(r"D:\Project\AITutors")
OUT = ROOT / "docs" / "reports" / "qcore_question_relation_model_and_historical_identity_integration_01"
VERSION = "historical-same-v1"
NAMESPACE = uuid.UUID("f3f5d1a4-6f0e-4e4e-9d1b-6c0a4c2e8a11")


def read(name):
    with (OUT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def gid(group_key: str) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, "group:" + group_key)


def row_id(kind: str, value: str) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, kind + ":" + value)


groups = read("04_FINAL_IDENTITY_GROUPS.csv")
members = read("05_IDENTITY_GROUP_MEMBERS.csv")
same = read("06_SAME_RELATION_EVIDENCE.csv")
similar = read("07_SIMILAR_RELATIONS.csv")

url = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("QCORE_DATABASE_URL", "")).replace(
    "postgresql+psycopg2://", "postgresql://"
)
if not url:
    raise SystemExit("database URL required")
con = psycopg2.connect(url)
psycopg2.extras.register_uuid()
con.autocommit = False
cur = con.cursor()
try:
    qids = {r["canonical_question_id"] for r in groups}
    qids |= {r["question_id"] for r in members}
    qids |= {r["question_a_id"] for r in same} | {r["question_b_id"] for r in same}
    cur.execute("select question_id::text from qcore_questions where question_id = ANY(%s::uuid[])", (sorted(qids),))
    existing_qids = {r[0] for r in cur.fetchall()}
    missing = sorted(qids - existing_qids)
    if missing:
        raise RuntimeError(f"missing Questions: {missing[:5]} count={len(missing)}")

    for g in groups:
        canonical = g["canonical_question_id"]
        cur.execute(
            """insert into qcore_question_identity_groups
               (identity_group_id, group_key, canonical_question_id,
                canonical_fingerprint, normalization_version, status)
               values (%s,%s,%s,%s,%s,%s)
               on conflict (group_key) do nothing""",
            (
                gid(g["identity_group_id"]), g["identity_group_id"], canonical,
                None, VERSION, "ACTIVE_REVIEW",
            ),
        )

    for m in members:
        cur.execute(
            """insert into qcore_question_identity_group_members
               (member_id, identity_group_id, question_id, is_canonical,
                membership_source, evidence_ref, normalization_version, status)
               values (%s,%s,%s,%s,%s,%s,%s,%s)
               on conflict (normalization_version, question_id) do nothing""",
            (
                row_id("member", m["identity_group_id"] + ":" + m["question_id"]),
                gid(m["identity_group_id"]), m["question_id"],
                m["is_canonical"] == "YES", m["membership_source"],
                m["evidence_ref"], VERSION, "ACTIVE_REVIEW",
            ),
        )

    for s in same:
        cur.execute(
            """insert into qcore_question_identity_same_evidence
               (evidence_id, identity_group_id, question_a_id, question_b_id,
                evidence_refs, evidence_status, normalization_version)
               values (%s,%s,%s,%s,%s,%s,%s)
               on conflict (question_a_id, question_b_id, normalization_version)
               do nothing""",
            (
                row_id("same", s["pair_id"]), gid(s["identity_group_id"]),
                s["question_a_id"], s["question_b_id"],
                json.dumps({
                    "pair_id": s["pair_id"],
                    "candidate_group_ids": s["candidate_group_ids"],
                    "evidence_sources": s["evidence_sources"],
                    "fingerprint_evidence": s["fingerprint_evidence"],
                }, ensure_ascii=False),
                "VERIFIED_AUDIT_INPUT", VERSION,
            ),
        )

    for r in similar:
        cur.execute(
            """insert into qcore_question_relations
               (relation_id, question_a_id, question_b_id, relation_type,
                relation_dimensions, evidence_refs, confidence, source, created_by,
                status, normalization_version)
               values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               on conflict (question_a_id, question_b_id, relation_type, normalization_version)
               do nothing""",
            (
                row_id("relation", r["relation_id"]), r["question_a_id"], r["question_b_id"],
                r["relation_type"], json.dumps([r["relation_dimensions"]], ensure_ascii=False),
                json.dumps({"evidence_summary": r["evidence_summary"]}, ensure_ascii=False),
                r["confidence"], "historical_audit", "dsh", "ACTIVE_REVIEW", VERSION,
            ),
        )

    con.commit()
    cur.execute("select count(*) from qcore_question_identity_groups")
    group_count = cur.fetchone()[0]
    cur.execute("select count(*) from qcore_question_identity_group_members")
    member_count = cur.fetchone()[0]
    cur.execute("select count(*) from qcore_question_identity_same_evidence")
    same_count = cur.fetchone()[0]
    cur.execute("select count(*) from qcore_question_relations")
    relation_count = cur.fetchone()[0]
    result = {
        "groups": group_count, "members": member_count,
        "same_evidence": same_count, "similar_relations": relation_count,
        "input_sha256": {
            name: hashlib.sha256((OUT / name).read_bytes()).hexdigest()
            for name in ("04_FINAL_IDENTITY_GROUPS.csv", "05_IDENTITY_GROUP_MEMBERS.csv",
                         "06_SAME_RELATION_EVIDENCE.csv", "07_SIMILAR_RELATIONS.csv")
        },
    }
    print(json.dumps(result, ensure_ascii=False))
except Exception:
    con.rollback()
    raise
finally:
    cur.close()
    con.close()
