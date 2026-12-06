"""Admit clean knowledge-list prose/bullet units in the two 知识清单 books.

Only these two materials; criteria are conservative (no PUA/garble/formula
misread, CJK >= 0.45, >= 40 chars, symbol+digit density <= 0.30).
Dry-run by default; --apply updates status/eligible.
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

OUT = RET / "subject_coverage_quality_01" / "inventory" / "knowledge_list_admission.json"
TARGETS = ("%知识清单 物理 新教材版全国通用%", "%知识清单 政治 新教材版全国通用%")


def db():
    u = os.environ["QCORE_DATABASE_URL"]
    m = re.match(r"postgresql(?:\+psycopg2)?://([^:]+):([^@]+)@([^:/]+):(\d+)/([^?]+)", u)
    return psycopg2.connect(host=m.group(3), port=int(m.group(4)), user=m.group(1),
                            password=urllib.parse.unquote(m.group(2)), dbname="qcore_dev_test")


def clean(text: str) -> tuple[bool, str]:
    n = len(text or "")
    if n < 40:
        return False, "too_short"
    if oq._PUA.search(text or ""):
        return False, "pua"
    if any(ch in oq._GARBLE_CHARS for ch in text):
        return False, "garble"
    if oq._FORMULA_MISREAD.search(text or ""):
        return False, "formula_misread"
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    if cjk / max(1, n) < 0.45:
        return False, "low_cjk"
    symbols = sum(1 for ch in text if ch in oq._FORMULA_SYMBOLS or ch.isdigit())
    if symbols / max(1, n) > 0.30:
        return False, "symbol_dense"
    return True, "knowledge_list_prose_ok"


def main() -> int:
    apply = "--apply" in sys.argv
    c = db(); cur = c.cursor()
    mids = []
    for pat in TARGETS:
        cur.execute("select material_id,title from learning_materials.material where title like %s", (pat,))
        mids += cur.fetchall()
    changes, skipped = [], Counter()
    for mid, title in mids:
        cur.execute("""select unit_id,quality_status,quality_reason,text
                       from learning_materials.material_unit
                       where material_id=%s and quality_status not in
                         ('accepted','ocr_auto_accepted','ocr_human_verified')""", (mid,))
        for uid, status, reason, text in cur.fetchall():
            ok, why = clean(text or "")
            if ok:
                changes.append({"unit_id": uid, "material_id": mid, "title": title,
                                "old": status, "old_reason": reason, "new_reason": why})
            else:
                skipped[why] += 1
    summary = {"materials": [m[1] for m in mids], "scanned": sum(1 for _ in changes) + sum(skipped.values()),
               "would_accept": len(changes), "skipped": dict(skipped), "applied": apply}
    if apply and changes:
        for x in changes:
            cur.execute("""update learning_materials.material_unit
                           set quality_status='ocr_auto_accepted', quality_reason=%s, eligible=true
                           where unit_id=%s""", (x["new_reason"], x["unit_id"]))
        c.commit()
    cur.close(); c.close()
    OUT.write_text(json.dumps({"summary": summary, "changes": changes[:800]},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
