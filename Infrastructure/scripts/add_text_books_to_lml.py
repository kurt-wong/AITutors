# -*- coding: utf-8 -*-
"""Add curated text-layer chemistry/physics/biology books to the LML."""
from __future__ import annotations
import os, re, sys, types
from pathlib import Path

ROOT = Path(r"D:\Project\AITutors")
RET = ROOT / "Knowledge Intelligence" / "Retrieval"
sys.path.insert(0, str(RET))
pkg = types.ModuleType("ki"); pkg.__path__ = [str(RET)]; sys.modules["ki"] = pkg
import ki.material_ingest as mi
from ki import material_library

ENV = ROOT / "Infrastructure" / ".env"
SRC = ROOT / "Knowledge Intelligence" / "tests" / "教辅书"

BOOKS = [
    ("物理", "2027高考物理一题打天下（一题多问合集）教师版.pdf", "2027高考物理一题打天下（一题多问合集）教师版", "workbook", "2027"),
    ("生物", "高中生物会考详细知识点（填空版）.pdf", "高中生物会考详细知识点（填空版）", "knowledge_notes", "会考"),
    ("生物", "高中生物会考详细知识点（答案版）.pdf", "高中生物会考详细知识点（答案版）", "knowledge_notes", "会考"),
    ("生物", "高中生物学考精简版（填空）.pdf", "高中生物学考精简版（填空）", "knowledge_notes", "学考"),
    ("生物", "高中生物学考精简版（背诵）35页.pdf", "高中生物学考精简版（背诵）", "knowledge_notes", "学考"),
]


def load_env():
    vals = {}
    for line in ENV.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1); vals[k.strip()] = v.strip()
    os.environ.setdefault("MINIO_ROOT_USER", vals.get("MINIO_ROOT_USER", ""))
    os.environ.setdefault("MINIO_ROOT_PASSWORD", vals.get("MINIO_ROOT_PASSWORD", ""))
    os.environ.setdefault("MINIO_ENDPOINT", "http://127.0.0.1:59000")
    u = os.environ["QCORE_DATABASE_URL"]
    m = re.match(r"(postgresql(?:\+psycopg2)?://)([^:]+):([^@]+)@([^:/]+):(\d+)/([^?]+)", u)
    os.environ["LEARNING_MATERIAL_DB_URL"] = (
        f"{m.group(1)}{m.group(2)}:{m.group(3)}@{m.group(4)}:{m.group(5)}/qcore_dev_test"
    ).replace("postgresql+psycopg2://", "postgresql://")


def existing_titles():
    with material_library.connect() as con, con.cursor() as cur:
        cur.execute("select title from learning_materials.material")
        return {r[0] for r in cur.fetchall()}


def main():
    load_env()
    have = existing_titles()
    for subject, filename, title, kind, edition in BOOKS:
        pdf = SRC / filename
        if not pdf.exists():
            print({"missing": filename}); continue
        if title in have:
            print({"skip": title, "reason": "title exists"}); continue
        try:
            r = mi.ingest(pdf, title=title, material_type=kind, subject=subject,
                          grade="高中", edition=edition, chapter=subject)
            print({"added": title, "subject": subject, "units": r["units"],
                   "accepted": r.get("accepted", 0), "material": r["material_id"]})
        except Exception as exc:
            print({"failed": title, "error": f"{type(exc).__name__}: {exc}"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
