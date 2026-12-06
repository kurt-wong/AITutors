"""OCR one gap-filling 通关宝典 PDF and ingest it (PaddleOCR-VL 1.6)."""
from __future__ import annotations

import json
import os
import sys
import types
from pathlib import Path

RET = Path(r"D:\Project\AITutors\Knowledge Intelligence\Retrieval")
sys.path.insert(0, str(RET))
pkg = types.ModuleType("ki")
pkg.__path__ = [str(RET)]
sys.modules["ki"] = pkg

import ki.paddle_ocr_api as api  # noqa: E402
import ki.material_ingest as mi  # noqa: E402

ENV = Path(r"D:\Project\AITutors\Infrastructure\.env")
SRC = Path(r"D:\Project\AITutors\Knowledge Intelligence\tests\教辅书")
RUNS = Path(r"D:\Project\AITutors\Knowledge Intelligence\runs\_ocr_gap")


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
    import re
    m = re.match(r"(postgresql(?:\+psycopg2)?://)([^:]+):([^@]+)@([^:/]+):(\d+)/([^?]+)", u)
    os.environ.setdefault("LEARNING_MATERIAL_DB_URL",
                          f"{m.group(1)}{m.group(2)}:{m.group(3)}@{m.group(4)}:{m.group(5)}/qcore_dev_test")
    if not os.environ.get("OCR_API_TOKEN"):
        tok = __import__("subprocess").run(
            ["powershell", "-NoProfile", "-Command",
             "[Environment]::GetEnvironmentVariable('OCR_API_TOKEN','User')"],
            capture_output=True, text=True).stdout.strip()
        if tok:
            os.environ["OCR_API_TOKEN"] = tok


def main() -> int:
    load_env()
    subject = sys.argv[1]
    pdf = Path(sys.argv[2])
    title = sys.argv[3]
    outdir = RUNS / subject
    res = api.submit_pdf(pdf, outdir)
    raw = Path(res["raw_path"])
    import pymupdf
    pages = pymupdf.open(pdf).page_count
    ocr_json = outdir / f"{raw.stem}-ocr.json"
    meta = api.raw_to_ocr_json(raw, ocr_json, expected_pages=pages)
    r = mi.ingest(pdf, title=title, material_type="knowledge_notes", subject=subject,
                  grade="高中", edition="通关宝典", chapter=subject, use_ocr=True,
                  ocr_json=ocr_json, ocr_run_id=res["job_id"],
                  ocr_run_meta={"engine": "PaddleOCR-VL", "version": "v1.6",
                                "transport": "aistudio_api"})
    print(json.dumps({"job": res["job_id"], "pages": pages, "units": r["units"],
                      "accepted": r.get("accepted", 0), "material": r["material_id"]},
                     ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
