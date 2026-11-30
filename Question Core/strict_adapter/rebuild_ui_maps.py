# -*- coding: utf-8 -*-
"""Rebuild DeepTutor qid/asset maps from the current QCore production snapshot."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

import requests
import sqlalchemy as sa

OUT = Path(r"D:\Project\AITutors\DeepTutor\web\lib\qcore-adapter")
ASSET_BASE = "http://127.0.0.1:8812"
SUBJECTS = ("数学", "物理", "化学", "生物", "英语", "语文", "历史", "地理", "思想政治")


def subject_of(source: str) -> str | None:
    for subject in SUBJECTS:
        if subject in (source or ""):
            return subject
    return None


def main() -> int:
    engine = sa.create_engine(os.environ["QCORE_DATABASE_URL"])
    with engine.connect() as c:
        rows = c.execute(sa.text("""
            with latest as (
              select question_id, snapshot, row_number() over (partition by question_id order by position desc) rn
              from qcore_state_history
            )
            select l.question_id, (l.snapshot->>'revision_id') rid,
                   i.source_document_id, i.printed_number
            from latest l
            left join lateral (
              select source_document_id, printed_number
              from qcore_question_instances where question_id=l.question_id
              order by ordinal, instance_id limit 1
            ) i on true
            where l.rn=1 and l.snapshot->>'publication'='published'
            order by l.question_id
        """)).fetchall()
        assets = c.execute(sa.text("""
            with latest as (
              select question_id, snapshot, row_number() over (partition by question_id order by position desc) rn
              from qcore_state_history
            )
            select distinct a.asset_id, a.storage_path, a.content_hash, i.source_document_id
            from qcore_asset_refs a
            join latest l on l.rn=1 and l.snapshot->>'publication'='published'
            left join lateral (
              select source_document_id from qcore_question_instances
              where question_id=l.question_id order by ordinal, instance_id limit 1
            ) i on true
            where a.revision_id = (l.snapshot->>'revision_id')::uuid
        """)).fetchall()

    qid = {}
    for qid_value, rid, source, printed in rows:
        qid[str(qid_value)] = {
            "source_document_id": source or "",
            "subject": subject_of(source or "") or "",
            "printed_number": printed,
            "revision_id": str(rid),
            "published": True,
        }
    (OUT / "qid-map-current.json").write_text(
        json.dumps({"generated_from": "qcore_six_subject_accept_01", "entries": qid}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )

    amap = {}
    checked = 0
    for asset_id, storage_path, content_hash, source in assets:
        subject = subject_of(source or "")
        name = Path(str(storage_path or "")).name
        if not subject or not name:
            continue
        url_path = f"{subject}/imgs/{name}"
        checked += 1
        try:
            r = requests.get(f"{ASSET_BASE}/{url_path}", timeout=5)
            if r.status_code != 200 or not r.content:
                continue
        except requests.RequestException:
            continue
        amap[str(asset_id)] = {"url_path": url_path, "content_hash": content_hash}
    (OUT / "asset-map-current.json").write_text(
        json.dumps({"generated_from": "qcore_six_subject_accept_01", "entries": amap}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    print(json.dumps({
        "qid_entries": len(qid),
        "assets_considered": checked,
        "assets_verified": len(amap),
        "qid_out": str(OUT / "qid-map-current.json"),
        "asset_out": str(OUT / "asset-map-current.json"),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
