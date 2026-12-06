"""Import the Chinese priority package (文言/语用 TEXT PDFs + DOCX)."""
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
OUT = BASE / "inventory" / "chinese_priority_import.json"
ENV = Path(r"D:\Project\AITutors\Infrastructure\.env")
SRC = Path(r"D:\Project\AITutors\Knowledge Intelligence\tests\教辅书")
CONV = Path(r"D:\Project\AITutors\Knowledge Intelligence\runs\_docx_convert\chinese")

sys.path.insert(0, str(BASE))
import docx_to_pdf as d2p  # noqa: E402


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


def clean_title(name: str) -> str:
    t = re.sub(r"【[^】]*】", "", name)
    t = re.sub(r"\(\d+\)$", "", t).strip()
    return t or name


def main() -> int:
    load_env()
    import ki.material_ingest as mi
    from ki import material_library
    rows = json.loads((BASE / "inventory" / "full_auxiliary_catalog.json").read_text(encoding="utf-8"))
    have = set()
    try:
        with material_library.connect() as c:
            with c.cursor() as cur:
                cur.execute("select title from learning_materials.material")
                have = {x[0] for x in cur.fetchall()}
    except Exception:
        pass
    todo = [r for r in rows if r["subject"] == "语文" and not r.get("imported")]
    conv_rows = []
    for r in todo:
        p = Path(r["path"])
        title = clean_title(r["name"])
        if title in have:
            continue
        if r["ext"] == ".docx":
            CONV.mkdir(parents=True, exist_ok=True)
            try:
                lines = d2p.blocks_of(p)
                pdf = CONV / (re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]", "_", p.stem)[:40] + ".pdf")
                d2p.render_pdf(lines, pdf)
            except Exception as exc:  # noqa: BLE001
                conv_rows.append({"file": str(p), "title": title, "error": str(exc)[:120]})
                continue
            pdf_path, mtype = pdf, "knowledge_notes"
        elif r["ext"] == ".pdf" and r.get("text_layer") == "TEXT":
            pdf_path = p
            mtype = "exam_paper" if ("必刷题" in p.name or "练习" in p.name or "试卷" in p.name) else "knowledge_notes"
        else:
            continue
        try:
            res = mi.ingest(pdf_path, title=title, material_type=mtype, subject="语文",
                            grade="高中", edition="教辅书", chapter="语文",
                            dry_run=False)
            conv_rows.append({"file": str(p), "title": title, "material_id": res["material_id"],
                              "units": res["units"], "accepted": res.get("accepted", 0),
                              "applied": True})
            print(json.dumps({"title": title[:24], "units": res["units"],
                              "accepted": res.get("accepted", 0)}, ensure_ascii=True))
        except Exception as exc:  # noqa: BLE001
            conv_rows.append({"file": str(p), "title": title, "error": str(exc)[:160]})
    OUT.write_text(json.dumps(conv_rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"imported": sum(1 for x in conv_rows if x.get("applied")),
                      "errors": sum(1 for x in conv_rows if x.get("error"))}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
