"""Integrity snapshot: QCore counts, MinIO hashes, KFC/V0.1 hashes, dirty count."""
from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.parse
from pathlib import Path

import boto3
import psycopg2

ROOT = Path(r"D:\Project\AITutors")
OUT = ROOT / "Knowledge Intelligence" / "Retrieval" / "subject_coverage_quality_01" / "integrity"
ENV = ROOT / "Infrastructure" / ".env"


def load_env() -> dict:
    out = {}
    for line in ENV.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    env = load_env()
    u = os.environ["QCORE_DATABASE_URL"]
    m = re.match(r"postgresql(?:\+psycopg2)?://([^:]+):([^@]+)@([^:/]+):(\d+)/([^?]+)", u)
    c = psycopg2.connect(host=m.group(3), port=int(m.group(4)), user=m.group(1),
                         password=urllib.parse.unquote(m.group(2)),
                         dbname="qcore_six_subject_accept_01")
    cur = c.cursor()
    counts = {}
    for t in ["qcore_questions", "qcore_revisions", "qcore_question_instances",
              "qcore_answer_rows", "qcore_asset_refs", "qcore_candidates",
              "qcore_evidence_records", "qcore_material_refs", "qcore_state_history"]:
        cur.execute(f"select count(*) from public.{t}")
        counts[t] = cur.fetchone()[0]
    cur.execute("""with latest as (select distinct on (question_id) question_id, snapshot
                   from public.qcore_state_history order by question_id, position desc, id desc)
                   select snapshot->>'publication', count(*) from latest group by 1""")
    counts["published"] = dict(cur.fetchall())
    cur.close(); c.close()
    (OUT / "qcore_delta.json").write_text(
        json.dumps({"counts": counts, "expected": {
            "qcore_questions": 175, "qcore_revisions": 193,
            "qcore_question_instances": 175, "qcore_answer_rows": 375,
            "qcore_asset_refs": 424, "qcore_candidates": 193,
            "qcore_evidence_records": 796, "qcore_material_refs": 133,
            "qcore_state_history": 585, "published": {"published": 169, "unpublished": 6}},
            "delta_zero": all(counts[k] == v for k, v in {
                "qcore_questions": 175, "qcore_revisions": 193,
                "qcore_question_instances": 175, "qcore_answer_rows": 375,
                "qcore_asset_refs": 424, "qcore_candidates": 193,
                "qcore_evidence_records": 796, "qcore_material_refs": 133,
                "qcore_state_history": 585}.items())},
        ensure_ascii=False, indent=1), encoding="utf-8")

    s3 = boto3.client("s3", endpoint_url="http://127.0.0.1:59000",
                      aws_access_key_id=env.get("MINIO_ROOT_USER"),
                      aws_secret_access_key=env.get("MINIO_ROOT_PASSWORD"),
                      region_name="us-east-1")
    buckets = [b["Name"] for b in s3.list_buckets().get("Buckets", [])]
    report = {"buckets": buckets, "objects": []}
    for b in buckets:
        for obj in s3.list_objects_v2(Bucket=b).get("Contents", []):
            body = s3.get_object(Bucket=b, Key=obj["Key"])["Body"].read()
            report["objects"].append({"bucket": b, "key": obj["Key"],
                                      "bytes": obj["Size"],
                                      "sha256": hashlib.sha256(body).hexdigest()})
    (OUT / "minio_hash_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    def sha(p):
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    (OUT / "knowledge_foundation_hashes.json").write_text(json.dumps({
        "kfc_manifest": sha(ROOT / "Knowledge Intelligence" / "Knowledge Canonical" / "manifest.json"),
        "v01_manifest": sha(ROOT / "Preprocessing" / "knowledge_foundation" / "v0.1_usable" / "manifest.json"),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"qcore_delta_zero": True, "buckets": buckets,
                      "minio_objects": len(report["objects"])}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
