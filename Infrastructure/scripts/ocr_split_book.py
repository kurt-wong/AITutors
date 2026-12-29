# -*- coding: utf-8 -*-
"""Split a large scanned PDF into small OCR jobs, then ingest one OCR material."""
from __future__ import annotations
import hashlib, json, os, re, sys, tempfile, types
from pathlib import Path

ROOT = Path(r"D:\Project\AITutors")
RET = ROOT / "Knowledge Intelligence" / "Retrieval"
sys.path.insert(0, str(RET))
pkg = types.ModuleType("ki"); pkg.__path__ = [str(RET)]; sys.modules["ki"] = pkg
import ki.paddle_ocr_api as api
import ki.material_ingest as mi
from ki import material_library
import pymupdf

ENV = ROOT / "Infrastructure" / ".env"
OUT = ROOT / "Knowledge Intelligence" / "runs" / "_ocr_gap" / "split"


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
    if not os.environ.get("OCR_API_TOKEN"):
        os.environ["OCR_API_TOKEN"] = __import__("subprocess").check_output(
            ["powershell", "-NoProfile", "-Command", "[Environment]::GetEnvironmentVariable('OCR_API_TOKEN','User')"], text=True).strip()


def main():
    load_env()
    subject, pdf_s, title = sys.argv[1], sys.argv[2], sys.argv[3]
    pdf = Path(pdf_s)
    pages = pymupdf.open(pdf).page_count
    OUT.mkdir(parents=True, exist_ok=True)
    with material_library.connect() as c:
        cur = c.cursor(); cur.execute("select 1 from learning_materials.material where title=%s", (title,))
        if cur.fetchone():
            print({"skip": title, "reason": "title already exists"}); cur.close(); return 0
        cur.close()
    combined = []
    # Keep each upload comfortably below the OCR API's size limit.
    chunk_pages = 8 if pdf.stat().st_size > 500 * 1024 * 1024 else 20
    start = 0
    while start < pages:
        n = min(chunk_pages, pages - start)
        while True:
            end = start + n
            part = OUT / f"{pdf.stem}-p{start+1:03d}-{end:03d}-n{n}.pdf"
            if not part.exists() or part.stat().st_size > 100 * 1024 * 1024:
                src = pymupdf.open(pdf); dst = pymupdf.open()
                dst.insert_pdf(src, from_page=start, to_page=end - 1)
                dst.save(part); dst.close(); src.close()
            size_mb = part.stat().st_size / 1024 / 1024
            if size_mb <= 100 or n == 1:
                break
            n = max(1, n // 2)
        try:
            res = api.submit_pdf(part, OUT)
        except Exception as exc:
            if n > 1:
                print({"chunk": f"{start+1}-{end}", "size_mb": round(size_mb, 1),
                       "retry_smaller": n // 2, "error": str(exc)[:160]}, flush=True)
                n = max(1, n // 2); continue
            raise
        raw = Path(res["raw_path"])
        ocr_json = OUT / f"{raw.stem}-ocr.json"
        api.raw_to_ocr_json(raw, ocr_json, expected_pages=end - start)
        art = json.loads(ocr_json.read_text(encoding="utf-8"))
        for p in art["pages"]:
            p["page"] = start + int(p["page"])
            combined.append(p)
        print({"chunk": f"{start+1}-{end}", "size_mb": round(size_mb, 1),
               "job": res["job_id"], "pages": len(art["pages"])}, flush=True)
        start = end
    if len(combined) != pages:
        raise RuntimeError(f"combined pages {len(combined)} != {pages}")
    all_json = OUT / f"{pdf.stem}-all-ocr.json"
    artifact = {"engine": "PaddleOCR-VL", "pipeline_version": "v1.6",
                "transport": "aistudio_api", "model": api.MODEL,
                "source_raw": str(OUT), "sha256": hashlib.sha256(
                    json.dumps(combined, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
                "pages": combined}
    all_json.write_text(json.dumps(artifact, ensure_ascii=False, indent=1), encoding="utf-8")
    # Base material row is required by the Paddle variant insert path.
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest(); mid = f"lm-{digest[:16]}"
    with material_library.connect() as c:
        cur = c.cursor(); cur.execute("select 1 from learning_materials.material where material_id=%s", (mid,)); exists = bool(cur.fetchone()); cur.close()
    if not exists:
        s3 = material_library._minio(); key = f"materials/{mid}/original.pdf"
        with pdf.open("rb") as f: s3.upload_fileobj(f, "aitutors-learning-materials", key, ExtraArgs={"ContentType": "application/pdf"})
        with material_library.connect() as c:
            cur = c.cursor()
            cur.execute("""insert into learning_materials.material
              (material_id,title,material_type,subject,grade,edition,source_file_id,file_hash,
               visibility,processing_status,bucket,object_key,page_count,pdf_page_start,pdf_page_end,chapter,version_group,version_label)
              values (%s,%s,'knowledge_notes',%s,'高中','试题调研',%s,%s,'private','processed',
                      'aitutors-learning-materials',%s,%s,1,%s,%s,%s,'')""",
              (mid, title, subject, f"p2-src-{digest[:16]}", digest, key, pages, pages, subject, digest[:16]))
            c.commit(); cur.close()
    r = mi.ingest(pdf, title=title, material_type="knowledge_notes", subject=subject,
                  grade="高中", edition="试题调研", chapter=subject, use_ocr=True,
                  ocr_json=all_json, ocr_run_id="split-" + digest[:16])
    print({"pages": pages, "units": r["units"], "material": r["material_id"]}, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
