"""P6 Gold Evidence set (synthetic-but-traceable, 82 queries).

Positive queries are generated from a deterministic sample of eligible units:
the unit title becomes the question topic and that unit is the gold evidence.
Negative queries are hand-written questions whose answer is absent from the
trusted library (one per subject, including P5 politics A3).

Every record carries material/unit/page so it can be traced to the PDF.
Annotation method is recorded per case: SYNTHETIC_FROM_UNIT / NEGATIVE_DESIGNED.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORPUS = json.loads((HERE / "corpus.json").read_text(encoding="utf-8"))
OUT = HERE / "gold.json"

TARGET = {"语文": 12, "数学": 12, "物理": 12, "化学": 12, "生物": 12,
          "政治": 6, "历史": 6, "地理": 6, "英语": 4}

NEGATIVE = {
    "政治": ["我国人民代表大会制度的基本内容是什么？", "我国的国家机构有哪些？"],
    "历史": ["三星堆文明属于哪个朝代？"],
    "地理": ["什么是拉尼娜现象？"],
    "语文": ["《红楼梦》后四十回的作者是谁？"],
    "数学": ["什么是泰勒展开？"],
    "物理": ["什么是量子纠缠？"],
    "化学": ["什么是配位场理论？"],
    "生物": ["什么是CRISPR-Cas9基因编辑？"],
    "英语": ["什么是限制性定语从句？"],
}

TEMPLATES = ["什么是{t}？", "{t}是什么？", "请解释{t}。", "{t}有哪些内容？", "{t}怎么理解？"]


def clean_title(t: str) -> str:
    t = re.sub(r"^#+\s*", "", t or "").strip()
    t = re.sub(r"^\d+[\.、]\s*", "", t)
    return t


def pick_units(subject: str, n_pos: int) -> list[dict]:
    us = [u for u in CORPUS if u["subject"] == subject]
    us = [u for u in us if 150 <= len(u["text"]) <= 1800]
    us = [u for u in us if 4 <= len(clean_title(u["title"])) <= 22]
    us.sort(key=lambda u: u["unit_id"])
    if not us:
        return []
    step = max(1, len(us) // max(1, n_pos))
    picked, seen = [], set()
    i = 0
    while len(picked) < n_pos and i < len(us):
        u = us[i]
        key = clean_title(u["title"])
        if key and key not in seen:
            seen.add(key)
            picked.append(u)
        i += step
        if i >= len(us) and len(picked) < n_pos:
            step = 1
            i = 0
            us = [x for x in us if clean_title(x["title"]) not in seen]
            if not us:
                break
    return picked


def main() -> int:
    rows = []
    qid = 0
    for subject, total in TARGET.items():
        negs = NEGATIVE.get(subject, [])
        n_pos = max(0, total - len(negs))
        picked = pick_units(subject, n_pos)
        for idx, u in enumerate(picked):
            qid += 1
            topic = clean_title(u["title"])
            rows.append({
                "query_id": f"Q{qid:03d}",
                "subject": subject,
                "query_text": TEMPLATES[idx % len(TEMPLATES)].format(t=topic),
                "question_type": ["definition", "explanation", "summary"][idx % 3],
                "gold_unit_ids": [u["unit_id"]],
                "gold_material_ids": [u["material_id"]],
                "gold_pages": [u["pdf_page"]],
                "gold_evidence_level": "E3",
                "answerable_status": "ANSWERABLE",
                "annotation": "SYNTHETIC_FROM_UNIT",
                "human_review": "NEEDS_HUMAN_REVIEW",
                "note": f"topic from unit title; text len {len(u['text'])}",
            })
        for q in negs:
            qid += 1
            rows.append({
                "query_id": f"Q{qid:03d}",
                "subject": subject,
                "query_text": q,
                "question_type": "no_evidence_probe",
                "gold_unit_ids": [],
                "gold_material_ids": [],
                "gold_pages": [],
                "gold_evidence_level": "NO_EVIDENCE",
                "answerable_status": "NOT_ANSWERABLE",
                "annotation": "NEGATIVE_DESIGNED",
                "human_review": "NEEDS_HUMAN_REVIEW",
                "note": "trusted library is expected to lack this content",
            })
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    by_subj: dict[str, int] = {}
    for r in rows:
        by_subj[r["subject"]] = by_subj.get(r["subject"], 0) + 1
    print(json.dumps({"queries": len(rows), "by_subject": by_subj,
                      "negative": sum(1 for r in rows if r["gold_evidence_level"] == "NO_EVIDENCE")},
                     ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

