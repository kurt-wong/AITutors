"""Ingest the Chu grammar PDF series (English) via the pdf_text path."""
from __future__ import annotations

import json
import os
import re
import sys
import types
from pathlib import Path

RET = Path(r"D:\Project\AITutors\Knowledge Intelligence\Retrieval")
sys.path.insert(0, str(RET))
pkg = types.ModuleType("ki")
pkg.__path__ = [str(RET)]
sys.modules["ki"] = pkg

BASE = RET / "subject_coverage_quality_01"
SRC = Path(r"D:\Project\AITutors\Knowledge Intelligence\tests\教辅书")
RESULT = BASE / "inventory" / "chu_grammar_ingest_results.json"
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
    os.environ.setdefault(
        "LEARNING_MATERIAL_DB_URL",
        f"{m.group(1)}{m.group(2)}:{m.group(3)}@{m.group(4)}:{m.group(5)}/qcore_dev_test")


def main() -> int:
    load_env()
    import ki.material_ingest as mi
    from ki import material_library
    dry = "--apply" not in sys.argv
    files = sorted(SRC.glob("*褚*.pdf"))
    have = set()
    try:
        with material_library.connect() as c:
            with c.cursor() as cur:
                cur.execute("select title from learning_materials.material")
                have = {x[0] for x in cur.fetchall()}
    except Exception:
        pass
    out = []
    for f in files:
        title = f.stem
        if title in have:
            print(json.dumps({"title": title, "skipped": "already_imported"}, ensure_ascii=True))
            continue
        res = mi.ingest(f, title=title, material_type="grammar_notes",
                        subject="英语", grade="高中", edition="褚老师语法系列",
                        chapter="英语语法", dry_run=dry)
        rec = {"file": str(f), "title": title, "material_id": res["material_id"],
               "units": res["units"], "trusted": res.get("accepted", res.get("trusted", 0)),
               "applied": not dry}
        out.append(rec)
        print(json.dumps({"title": title, "units": res["units"],
                          "trusted": res.get("accepted", res.get("trusted", 0))}, ensure_ascii=True))
    if out:
        RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
