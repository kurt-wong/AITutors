# -*- coding: utf-8 -*-
"""Build a minimal, evidence-bearing Question -> Knowledge mapping.

Reads current QCore published revisions and v0.1_usable knowledge nodes.
The output is a derived mapping artifact (not a rewrite of either source).
Low-confidence/no-match rows are preserved as explicit status, never invented.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import sqlalchemy as sa

VERSION = "km-v1-lexical-20261130"
KF = Path(r"D:\Project\AITutors\Preprocessing\knowledge_foundation\v0.1_usable")
SUBJECTS = {
    "math": ("数学", "mathematics"),
    "physics": ("物理", "physics"),
    "chemistry": ("化学", "chemistry"),
    "biology": ("生物", "biology"),
    "english": ("英语", "english"),
    "chinese": ("语文", "chinese"),
    "history": ("历史", "history"),
    "geography": ("地理", "geography"),
    "politics": ("思想政治", "politics"),
}
GENERIC = {"化学", "物理", "数学", "生物", "英语", "语文", "历史", "地理", "政治", "思想", "方法", "概念"}


def text_of(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        return "\n".join(text_of(v) for v in value)
    if isinstance(value, dict):
        for key in ("text", "value_text", "answer_display", "stem", "title", "question"):
            if value.get(key) is not None:
                return text_of(value[key])
        parts: list[str] = []
        for key in (
            "content",
            "answer_value",
            "statements",
            "bodies",
            "stem_blocks",
            "materials",
            "blocks",
            "options",
            "cells",
        ):
            if value.get(key) is not None:
                parts.append(text_of(value[key]))
        return "\n".join(p for p in parts if p)
    return ""


def norm(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)
    s = re.sub(r"\s+", "", s)
    return s.lower()


def load_nodes():
    out = {}
    for key, (subject, folder) in SUBJECTS.items():
        path = KF / "knowledge_nodes" / f"{folder}.jsonl"
        rows = []
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            n = json.loads(line)
            names = [n.get("canonical_name", "")] + list(n.get("aliases") or [])
            names = [x.strip() for x in names if isinstance(x, str) and len(x.strip()) >= 2]
            if not names:
                continue
            rows.append({
                "node_id": n["node_id"],
                "subject": subject,
                "structure_id": n.get("structure_id"),
                "canonical_name": n.get("canonical_name", ""),
                "names": names,
                "description": n.get("description", ""),
            })
        out[subject] = rows
    return out


def subject_of(source: str) -> str | None:
    for subject in ("数学", "物理", "化学", "生物", "英语", "语文", "历史", "地理", "思想政治"):
        if subject in (source or ""):
            return subject
    return None


def map_question(text: str, nodes: list[dict]):
    t = norm(text)
    scored = []
    for n in nodes:
        best = 0
        matched = ""
        for name in n["names"]:
            key = norm(name)
            if not key or key in GENERIC or len(key) < 2:
                continue
            pos = t.find(key)
            if pos < 0:
                continue
            weight = 6 if name == n["canonical_name"] else 3
            score = weight + min(len(key), 10) / 4
            if score > best:
                best = score
                matched = name
        if best:
            scored.append((best, n, matched))
    scored.sort(key=lambda x: (-x[0], x[2]))
    chosen, seen = [], set()
    for score, n, matched in scored:
        if n["node_id"] in seen:
            continue
        seen.add(n["node_id"])
        chosen.append((score, n, matched))
        if len(chosen) >= 3:
            break
    rows = []
    for i, (score, n, matched) in enumerate(chosen):
        role = "primary" if i == 0 else ("secondary" if i == 1 else "supporting")
        confidence = round(min(0.9, 0.4 + score / 25), 3)
        pos = -1
        if matched:
            pattern = r"\s*".join(re.escape(ch) for ch in matched)
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                pos = m.start()
        evidence = ""
        if pos >= 0:
            evidence = text[max(0, pos - 40): pos + len(matched) + 60]
        rows.append({
            "node_id": n["node_id"],
            "structure_id": n["structure_id"],
            "canonical_name": n["canonical_name"],
            "role": role,
            "confidence": confidence,
            "evidence_quote": evidence[:300],
            "mapping_version": VERSION,
            "mapping_method": "lexical_name_or_alias",
        })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(r"D:\Project\AITutors\Question Core\data\knowledge_map\question_knowledge_v1.jsonl")))
    args = ap.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    nodes = load_nodes()
    engine = sa.create_engine(os.environ["QCORE_DATABASE_URL"])
    with engine.connect() as c:
        rows = c.execute(sa.text("""
            with latest as (
              select question_id, snapshot, row_number() over (partition by question_id order by position desc) rn
              from qcore_state_history
            )
            select l.question_id, (l.snapshot->>'revision_id') rid, r.payload, i.source_document_id
            from latest l
            join qcore_revisions r on r.revision_id=(l.snapshot->>'revision_id')::uuid
            left join lateral (
              select source_document_id from qcore_question_instances
              where question_id=l.question_id order by ordinal, instance_id limit 1
            ) i on true
            where l.rn=1 and l.snapshot->>'publication'='published'
            order by l.question_id
        """)).fetchall()
    stats = Counter()
    with out.open("w", encoding="utf-8") as f:
        for qid, rid, payload, source in rows:
            subject = subject_of(source)
            body_text = text_of(payload.get("content")) + "\n" + text_of(payload.get("answers")) + "\n" + text_of(payload.get("explanation_blocks"))
            mappings = map_question(body_text, nodes.get(subject, []))
            record = {
                "question_id": str(qid),
                "revision_id": str(rid),
                "subject": subject,
                "source_document_id": source,
                "status": "mapped" if mappings else "no_match",
                "mappings": mappings,
                "mapping_version": VERSION,
                "generated_at": datetime.now(timezone.utc).isoformat(),
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            stats[record["status"]] += 1
            stats["rows"] += len(mappings)
            if mappings:
                stats[mappings[0]["role"]] += 1
    print(json.dumps({"out": str(out), "questions": len(rows), "status": stats, "nodes": {k: len(v) for k, v in nodes.items()}}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
