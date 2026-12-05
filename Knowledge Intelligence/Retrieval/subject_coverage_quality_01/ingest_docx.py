"""Ingest the docx-derived text PDFs into the Learning Material Library.

Uses the existing pdf_text path (no OCR), records source docx hash separately.
"""
from __future__ import annotations

import json
import os
import re
import sys
import types
import urllib.parse
from pathlib import Path

RET = Path(r"D:\Project\AITutors\Knowledge Intelligence\Retrieval")
sys.path.insert(0, str(RET))
pkg = types.ModuleType("ki")
pkg.__path__ = [str(RET)]
sys.modules["ki"] = pkg

BASE = RET / "subject_coverage_quality_01"
SRC_MAP = BASE / "inventory" / "docx_source_map.json"
RESULT = BASE / "inventory" / "docx_ingest_results.json"
ENV = Path(r"D:\Project\AITutors\Infrastructure\.env")


def load_env() -> None:
    vals = {}
    for line in ENV.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip()
    os.environ.setdefault("MINIO_ROOT_USER", vals.get("MINIO_ROOT_USER", ""))
    os.environ.setdefault("MINIO_ROOT_PASSWORD", vals.get("MINIO_ROOT_PASSWORD", ""))
    os.environ.setdefault("MINIO_ENDPOINT", "http://127.0.0.1:59000")
    u = os.environ["QCORE_DATABASE_URL"]
    m = re.match(r"(postgresql(?:\+psycopg2)?://)([^:]+):([^@]+)@([^:/]+):(\d+)/([^?]+)", u)
    assert m, "unexpected QCORE_DATABASE_URL"
    dev_url = f"{m.group(1)}{m.group(2)}:{m.group(3)}@{m.group(4)}:{m.group(5)}/qcore_dev_test"
    os.environ.setdefault("LEARNING_MATERIAL_DB_URL", dev_url)


def main() -> int:
    load_env()
    import ki.material_ingest as mi
    from ki import material_library
    dry = "--apply" not in sys.argv
    rows = json.loads(SRC_MAP.read_text(encoding="utf-8")) if SRC_MAP.exists() else []
    if not rows:
        print("no source map; run docx_to_pdf.py first")
        return 1
    have = set()
    try:
        with material_library.connect() as c:
            with c.cursor() as cur:
                cur.execute("select title from learning_materials.material")
                have = {x[0] for x in cur.fetchall()}
    except Exception:
        pass
    out = []
    for r in rows:
        if r["title"] in have:
            print(json.dumps({"title": r["title"], "skipped": "already_imported"}, ensure_ascii=True))
            continue
        res = mi.ingest(Path(r["pdf"]), title=r["title"],
                        material_type="knowledge_notes", subject="语文",
                        grade="高中", edition="必背", chapter="文言文",
                        dry_run=dry)
        rec = {**r, "material_id": res["material_id"], "units": res["units"],
               "chunks": res.get("chunks") or 0,
               "trusted": res.get("accepted") or 0,
               "ocr_engine": res.get("ocr_engine"), "applied": not dry}
        out.append(rec)
        print(json.dumps({"title": r["title"], "units": res["units"],
                          "trusted": res.get("accepted") or 0, "applied": not dry},
                         ensure_ascii=True))
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
