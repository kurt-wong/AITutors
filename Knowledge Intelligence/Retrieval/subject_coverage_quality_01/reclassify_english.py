"""Re-assess already-imported English OCR units with the English-aware gate.

Dry-run by default; --apply updates quality_status/reason only (no text/OCR change).
"""
from __future__ import annotations

import json
import os
import re
import sys
import types
import urllib.parse
from collections import Counter
from pathlib import Path

RET = Path(r"D:\Project\AITutors\Knowledge Intelligence\Retrieval")
sys.path.insert(0, str(RET))
pkg = types.ModuleType("ki")
pkg.__path__ = [str(RET)]
sys.modules["ki"] = pkg

import psycopg2  # noqa: E402
import ki.ocr_quality as oq  # noqa: E402

OUT = RET / "subject_coverage_quality_01" / "inventory" / "english_reclassification.json"


def db():
    u = os.environ["QCORE_DATABASE_URL"]
    m = re.match(r"postgresql(?:\+psycopg2)?://([^:]+):([^@]+)@([^:/]+):(\d+)/([^?]+)", u)
    return psycopg2.connect(host=m.group(3), port=int(m.group(4)), user=m.group(1),
                            password=urllib.parse.unquote(m.group(2)), dbname="qcore_dev_test")


def main() -> int:
    apply = "--apply" in sys.argv
    c = db(); cur = c.cursor()
    cur.execute("""
        select u.unit_id,u.material_id,m.title,u.unit_type,u.quality_status,u.quality_reason,u.text
        from learning_materials.material_unit u
        join learning_materials.material m using(material_id)
        where m.subject='英语' and (u.quality_status not in
          ('accepted','ocr_auto_accepted','ocr_human_verified') or u.eligible is not true)""")
    rows = cur.fetchall()
    changed, skipped = [], Counter()
    for uid, mid, title, utype, status, reason, text in rows:
        a = oq.assess(text or "", unit_type=utype or "explanation", language="en")
        if oq.eligible(a.status):
            changed.append({"unit_id": uid, "material_id": mid, "title": title,
                            "old": status, "old_reason": reason,
                            "new": a.status, "new_reason": a.reason,
                            "old_eligible": None})
        else:
            skipped[a.reason] += 1
    summary = {"scanned": len(rows), "would_accept": len(changed),
               "skipped": dict(skipped), "applied": apply,
               "materials": len({x["material_id"] for x in changed})}
    if apply and changed:
        for x in changed:
            cur.execute("""update learning_materials.material_unit
                           set quality_status=%s, quality_reason=%s, eligible=true
                           where unit_id=%s""", (x["new"], x["new_reason"], x["unit_id"]))
        c.commit()
    cur.close(); c.close()
    OUT.write_text(json.dumps({"summary": summary, "changes": changed[:500]},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
