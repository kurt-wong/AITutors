"""Cross-page question/answer relations for real teaching materials.

Relations are inferred from explicit structure only:
  material + chapter + example/question number + page order.

They never merge units.  A relation points from the question unit to the answer
unit and keeps both original PDF pages.  Ambiguous/missing numbers are stored as
needs_review and are not used as trusted joint evidence.
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import material_library

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = material_library.SCHEMA

EXNUM = re.compile(r"例\s*(\d+)")
ANSWER = re.compile(r"^\s*(答案|【答案】|〖答案〗)")
EXPLAIN = re.compile(r"^\s*(解析|【解析】|〖解析〗)")
SUBQ = re.compile(r"[(（]\s*([1-9])\s*[)）]")


@dataclass
class Relation:
    material_id: str
    question_unit_id: str
    answer_unit_id: str
    question_number: str | None
    question_type: str
    chapter: str | None
    section: str | None
    question_page: int | None
    answer_page: int | None
    relation_type: str
    relation_status: str
    confidence: float
    relation_source: str
    metadata: dict[str, Any]


def ensure_schema() -> None:
    material_library.ensure_schema()
    with material_library.connect() as c:
        with c.cursor() as cur:
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {SCHEMA}.material_unit_relation (
                  relation_id TEXT PRIMARY KEY,
                  material_id TEXT NOT NULL REFERENCES {SCHEMA}.material(material_id) ON DELETE CASCADE,
                  question_unit_id TEXT NOT NULL,
                  answer_unit_id TEXT NOT NULL,
                  question_number TEXT,
                  question_type TEXT NOT NULL DEFAULT 'example',
                  chapter TEXT,
                  section TEXT,
                  question_page INTEGER,
                  answer_page INTEGER,
                  relation_type TEXT NOT NULL,
                  relation_status TEXT NOT NULL,
                  confidence DOUBLE PRECISION NOT NULL DEFAULT 0.5,
                  relation_source TEXT NOT NULL,
                  metadata JSONB NOT NULL DEFAULT '{{}}'::jsonb,
                  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            cur.execute(f"""
                CREATE UNIQUE INDEX IF NOT EXISTS ux_material_unit_relation
                ON {SCHEMA}.material_unit_relation
                  (material_id, question_unit_id, answer_unit_id, relation_type)
            """)
        c.commit()


def _answer_positions(lines: list[str]) -> list[int]:
    return [i for i, line in enumerate(lines) if ANSWER.match(line)]


def build_relations() -> list[Relation]:
    ensure_schema()
    units = list(material_library.iter_units())
    by_material: dict[str, list[dict[str, Any]]] = {}
    for u in units:
        if (u.get("text_origin") or "").startswith("ocr"):
            continue
        by_material.setdefault(u["material_id"], []).append(u)

    rels: list[Relation] = []
    for mid, us in by_material.items():
        us.sort(key=lambda x: (x.get("pdf_page_start") or 0, x["unit_id"]))
        for idx, u in enumerate(us):
            text = u.get("text") or ""
            lines = text.splitlines()
            matches = list(EXNUM.finditer(text))
            if not matches:
                # P1-style example with no number: record a weak, non-trusted link.
                if "例" in text and (u.get("unit_type") == "example"):
                    target = None
                    for v in us[idx + 1: idx + 4]:
                        if ANSWER.search(v.get("text") or ""):
                            target = v
                            break
                    if target and target.get("pdf_page_start") != u.get("pdf_page_start"):
                        rels.append(Relation(
                            mid, u["unit_id"], target["unit_id"], None, "example",
                            u.get("chapter"), u.get("section"),
                            u.get("pdf_page_start"), target.get("pdf_page_start"),
                            "question_answer", "needs_review", 0.3,
                            "example_scan_no_number",
                            {"reason": "question number missing; adjacency only"},
                        ))
                continue
            for m in matches:
                number = m.group(1)
                # Answer must appear after this example within the same unit.
                after = text[m.end():]
                after_lines = after.splitlines()
                if any(ANSWER.match(x) for x in after_lines):
                    continue  # same-page answer; not a cross-page relation
                chapter = u.get("chapter")
                section = u.get("section")
                candidates: list[dict[str, Any]] = []
                for v in us[idx + 1:]:
                    vpage = v.get("pdf_page_start") or 0
                    if vpage - (u.get("pdf_page_start") or 0) > 3:
                        break
                    if chapter and v.get("chapter") and v["chapter"] != chapter:
                        continue
                    vtext = v.get("text") or ""
                    # Only an answer marker after the *next* example counts for
                    # this question; markers before another example are earlier
                    # questions' answers.
                    next_example = EXNUM.search(vtext)
                    limit = next_example.start() if next_example else len(vtext)
                    if any(ANSWER.match(x) for x in vtext[:limit].splitlines()):
                        candidates.append(v)
                        break
                if len(candidates) == 1:
                    v = candidates[0]
                    rels.append(Relation(
                        mid, u["unit_id"], v["unit_id"], number, "example",
                        chapter, section, u.get("pdf_page_start"), v.get("pdf_page_start"),
                        "question_answer", "accepted", 0.7, "example_number_page_scan",
                        {"question_number": number,
                         "sub_questions": sorted(set(SUBQ.findall(text))),
                         "answer_marker": "答案"},
                    ))
                elif len(candidates) > 1:
                    v = candidates[0]
                    rels.append(Relation(
                        mid, u["unit_id"], v["unit_id"], number, "example",
                        chapter, section, u.get("pdf_page_start"), v.get("pdf_page_start"),
                        "question_answer", "needs_review", 0.4, "example_ambiguous",
                        {"candidates": [x["unit_id"] for x in candidates]},
                    ))
    return rels


def persist(rels: list[Relation]) -> dict[str, int]:
    ensure_schema()
    counts = {"accepted": 0, "needs_review": 0}
    with material_library.connect() as c:
        with c.cursor() as cur:
            for r in rels:
                rid = f"mur-{r.material_id}-{r.question_unit_id}-{r.answer_unit_id}"[:180]
                cur.execute(f"""
                    INSERT INTO {SCHEMA}.material_unit_relation
                      (relation_id,material_id,question_unit_id,answer_unit_id,
                       question_number,question_type,chapter,section,question_page,
                       answer_page,relation_type,relation_status,confidence,
                       relation_source,metadata)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (relation_id) DO UPDATE SET
                      question_number=EXCLUDED.question_number,
                      relation_status=EXCLUDED.relation_status,
                      confidence=EXCLUDED.confidence,
                      metadata=EXCLUDED.metadata,
                      created_at=NOW()
                """, (
                    rid, r.material_id, r.question_unit_id, r.answer_unit_id,
                    r.question_number, r.question_type, r.chapter, r.section,
                    r.question_page, r.answer_page, r.relation_type,
                    r.relation_status, r.confidence, r.relation_source,
                    json.dumps(r.metadata, ensure_ascii=False),
                ))
                counts[r.relation_status] = counts.get(r.relation_status, 0) + 1
        c.commit()
    return counts


def relation_map() -> dict[str, list[dict[str, Any]]]:
    ensure_schema()
    out: dict[str, list[dict[str, Any]]] = {}
    with material_library.connect() as c:
        with c.cursor() as cur:
            cur.execute(f"""
                select question_unit_id,answer_unit_id,question_number,question_page,
                       answer_page,relation_type,relation_status,confidence
                from {SCHEMA}.material_unit_relation
                where relation_status='accepted'
            """)
            for row in cur.fetchall():
                out.setdefault(row[0], []).append({
                    "unit_id": row[1], "question_number": row[2],
                    "question_page": row[3], "answer_page": row[4],
                    "relation_type": row[5], "confidence": row[6],
                })
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    rels = build_relations()
    counts = {"accepted": sum(1 for r in rels if r.relation_status == "accepted"),
              "needs_review": sum(1 for r in rels if r.relation_status != "accepted")}
    if not args.dry_run:
        counts = persist(rels)
    dst = ROOT / "Knowledge Intelligence" / "Retrieval" / "p3_relations.json"
    dst.write_text(json.dumps([
        {**r.__dict__} for r in rels
    ], ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"relations": len(rels), "counts": counts, "out": str(dst)}, ensure_ascii=False))
    for r in rels:
        print(r.material_id[:18], r.question_unit_id, r.question_number,
              r.question_page, "->", r.answer_unit_id, r.answer_page, r.relation_status)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
