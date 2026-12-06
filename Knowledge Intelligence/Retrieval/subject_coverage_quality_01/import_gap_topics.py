"""Import the 5 remaining gap topics from the newly added DOCX materials.

Physics: 振动与波 / 光学 / 热学;  Biology: 进化 / 生物技术.
"""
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
CONV = Path(r"D:\Project\AITutors\Knowledge Intelligence\runs\_docx_convert\gaps")
OUT = BASE / "inventory" / "gap_topic_import.json"
ENV = Path(r"D:\Project\AITutors\Infrastructure\.env")

sys.path.insert(0, str(BASE))
import docx_to_pdf as d2p  # noqa: E402

PATTERNS = [
    # physics: 振动与波
    "新高考高中物理题型训练（人教版选修一）专题2.1 简谐运动*（教师版）.docx",
    "新高考高中物理题型训练（人教版选修一）专题2.2 单摆测重力加速度、受迫振动、共振*（教师版）.docx",
    "新高考高中物理题型训练（人教版选修一）专题3.1 机械波的形成与传播*（教师版）.docx",
    "新高考高中物理题型训练（人教版选修一）专题3.2 机械波的干涉*（教师版）.docx",
    "新高考高中物理题型训练（人教版选修一）专题3.3 机械波的反射、折射、衍射和多普勒效应*（教师版）.docx",
    # physics: 光学
    "新高考高中物理题型训练（人教版选修一）专题4.1 光的折射*（教师版）.docx",
    "新高考高中物理题型训练（人教版选修一）专题4.2 全反射*（教师版）.docx",
    "新高考高中物理题型训练（人教版选修一）专题4.3 光的干涉*（教师版）.docx",
    "新高考高中物理题型训练（人教版选修一）专题4.5 光的衍射*（教师版）.docx",
    "新高考高中物理题型训练（人教版选修一）专题4.6 光的偏振 激光*（教师版）.docx",
    # physics: 热学
    "新高考高中物理题型训练（人教版选修三）专题3.1 功、热和内能的改变*（解析版）.docx",
    "新高考高中物理题型训练（人教版选修三）专题3.2 热力学第一定律*（解析版）.docx",
    "新高考高中物理题型训练（人教版选修三）专题3.3 能量守恒定律*（解析版）.docx",
    "新高考高中物理题型训练（人教版选修三）专题3.4 热力学第二定律*（解析版）.docx",
    "新高考高中物理题型训练（人教版选修三）专题1.1 分子动理论的基本内容*（解析版）.docx",
    # biology: 进化 / 生物技术
    "专题06 生物的变异和进化（解析版）.docx",
    "专题10 生物技术工程（解析版）.docx",
    "专题09 生物和环境（解析版）.docx",
]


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
    os.environ.setdefault("LEARNING_MATERIAL_DB_URL",
                          f"{m.group(1)}{m.group(2)}:{m.group(3)}@{m.group(4)}:{m.group(5)}/qcore_dev_test")


def main() -> int:
    load_env()
    import ki.material_ingest as mi
    from ki import material_library
    have = set()
    try:
        with material_library.connect() as c:
            with c.cursor() as cur:
                cur.execute("select title from learning_materials.material")
                have = {x[0] for x in cur.fetchall()}
    except Exception:
        pass
    CONV.mkdir(parents=True, exist_ok=True)
    files: list[Path] = []
    for pat in PATTERNS:
        files += sorted(SRC.glob(pat))
    seen, rows = set(), []
    for f in files:
        if f in seen:
            continue
        seen.add(f)
        subject = "物理" if "物理" in f.name else "生物"
        title = re.sub(r"【[^】]*】", "", f.stem)
        if title in have:
            continue
        try:
            lines = d2p.blocks_of(f)
            pdf = CONV / (re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]", "_", f.stem)[:60] + ".pdf")
            d2p.render_pdf(lines, pdf)
            res = mi.ingest(pdf, title=title, material_type="solution_book",
                            subject=subject, grade="高中", edition="题型训练",
                            chapter="专题", dry_run=False)
            rows.append({"file": str(f), "title": title, "subject": subject,
                         "material_id": res["material_id"], "units": res["units"],
                         "accepted": res.get("accepted", 0)})
            print(json.dumps({"t": title[:30], "units": res["units"],
                              "acc": res.get("accepted", 0)}, ensure_ascii=True))
        except Exception as exc:  # noqa: BLE001
            rows.append({"file": str(f), "title": title, "subject": subject,
                         "error": str(exc)[:160]})
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"files": len(rows),
                      "ok": sum(1 for r in rows if r.get("material_id")),
                      "errors": sum(1 for r in rows if r.get("error"))}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
