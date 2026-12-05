"""P6 experiment corpus: eligible teaching-material units only (read-only DB)."""
from __future__ import annotations

import json
import os
import re
import urllib.parse
from pathlib import Path

import psycopg2

OUT = Path(__file__).resolve().parent / "corpus.json"


def main() -> int:
    u = os.environ["QCORE_DATABASE_URL"]
    m = re.match(r"postgresql(?:\+psycopg2)?://([^:]+):([^@]+)@([^:/]+):(\d+)/([^?]+)", u)
    user, pw, host, port = m.group(1), urllib.parse.unquote(m.group(2)), m.group(3), int(m.group(4))
    c = psycopg2.connect(host=host, port=port, user=user, password=pw, dbname="qcore_dev_test")
    cur = c.cursor()
    cur.execute("""
        select u.unit_id, u.material_id, m.subject, m.title, m.material_type,
               u.pdf_page_start, u.pdf_page_end, u.title, u.unit_type, u.text
        from learning_materials.material_unit u
        join learning_materials.material m using (material_id)
        where u.eligible and m.subject is not null
        order by m.subject, u.unit_id
    """)
    units = []
    for r in cur.fetchall():
        units.append({
            "unit_id": r[0], "material_id": r[1], "subject": r[2], "material_title": r[3],
            "material_type": r[4], "pdf_page": r[5], "pdf_page_end": r[6],
            "title": r[7], "unit_type": r[8], "text": r[9] or "",
        })
    cur.close(); c.close()
    OUT.write_text(json.dumps(units, ensure_ascii=False), encoding="utf-8")

    lens = sorted(len(x["text"]) for x in units)
    n = len(lens)
    p = lambda q: lens[min(n - 1, int(q * n))]
    by_subj: dict[str, int] = {}
    for x in units:
        by_subj[x["subject"]] = by_subj.get(x["subject"], 0) + 1
    stats = {
        "units": n,
        "avg_len": round(sum(lens) / n, 1),
        "p50": p(0.50), "p90": p(0.90), "max": lens[-1],
        "empty_or_short_20": sum(1 for L in lens if L < 20),
        "over_6000": sum(1 for L in lens if L > 6000),
        "by_subject": by_subj,
    }
    (OUT.parent / "corpus_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
