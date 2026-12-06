"""PaddleOCR-VL 1.6 cloud API adapter (the Preprocessing pipeline convention).

The project already uses the AIStudio OCR job API in
`Preprocessing/ocr_service/batch_convert_pdf.py` and
`Preprocessing/knowledge_foundation/_ocr_work/ocr_parts.py`. This adapter reuses
that contract; it is the supported scanned-document path instead of a local
PaddlePaddle deployment.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

JOB_URL = "https://paddleocr.aistudio-app.com/api/v2/ocr/jobs"
MODEL = "PaddleOCR-VL-1.6"


def load_token() -> str:
    token = os.environ.get("OCR_API_TOKEN", "").strip()
    if token:
        return token
    path = Path.home() / ".aitutors" / "ocr_token"
    if path.is_file():
        return path.read_text(encoding="utf-8-sig").strip()
    archive = Path(r"D:\Project\AITutors\ARCHIVE\Aitutors-preprocessing\data\.ocr_config")
    if archive.is_file():
        for line in archive.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.strip().startswith("token="):
                return line.split("=", 1)[1].strip()
    raise RuntimeError("OCR_API_TOKEN is not configured")


def parse_part_pages(part_md: Path) -> dict[int, str]:
    text = part_md.read_text(encoding="utf-8")
    parts = re.split(r"<!-- page (\d+) -->", text)
    return {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}


def raw_to_ocr_json(raw_path: Path, out_json: Path, expected_pages: int | None = None) -> dict:
    """Convert one AIStudio jobs JSONL result into the ingest OCR shape."""
    results = []
    for line in raw_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        for res in obj.get("result", {}).get("layoutParsingResults", []):
            results.append(res)
    if expected_pages is not None and len(results) != expected_pages:
        raise RuntimeError(f"OCR API page count {len(results)} != expected {expected_pages}")
    rows = []
    for idx, res in enumerate(results, 1):
        md = (res.get("markdown") or {}).get("text") or ""
        pruned = res.get("prunedResult") or {}
        lines = []
        for para in re.split(r"\n\s*\n", md):
            text = para.strip()
            if not text or text.startswith("<div") or text.startswith("<img"):
                continue
            lines.append({"text": text, "bbox": [0, 0, pruned.get("width") or 0,
                                                 pruned.get("height") or 0],
                          "cx": 0, "cy": 0})
        rows.append({"page": idx, "width": pruned.get("width"),
                     "height": pruned.get("height"), "lines": lines})
    artifact = {
        "engine": "PaddleOCR-VL",
        "pipeline_version": "v1.6",
        "transport": "aistudio_api",
        "model": MODEL,
        "source_raw": str(raw_path),
        "sha256": hashlib.sha256(
            json.dumps(rows, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "pages": rows,
    }
    out_json.write_text(json.dumps(artifact, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"pages": len(rows), "lines": sum(len(p["lines"]) for p in rows),
            "sha256": artifact["sha256"], "path": str(out_json)}


def submit_pdf(pdf: Path, out_dir: Path, *, token: str | None = None,
               timeout_polls: int = 240) -> dict:
    """Submit one PDF to the existing AIStudio OCR job API and save raw JSONL.

    This mirrors Preprocessing/_ocr_work/ocr_parts.py: submit -> poll -> download
    result JSON. It is the supported production transport; no local model is used.
    """
    import requests
    import time

    token = token or load_token()
    headers = {"Authorization": f"bearer {token}"}
    session = requests.Session()
    # Never inherit the Windows/desktop HTTP proxy implicitly: the local
    # proxy at 127.0.0.1 breaks the TLS handshake to the OCR API.  An explicit
    # OCR_HTTP_PROXY still wins.
    session.trust_env = False
    session.verify = os.environ.get("OCR_CA_BUNDLE", True)
    proxy = os.environ.get("OCR_HTTP_PROXY", "").strip()
    if proxy:
        session.proxies = {"http": proxy, "https": proxy}
    out_dir.mkdir(parents=True, exist_ok=True)
    with pdf.open("rb") as f:
        resp = session.post(
            JOB_URL, headers=headers,
            data={"model": MODEL,
                  "optionalPayload": json.dumps({
                      "useDocOrientationClassify": False,
                      "useDocUnwarping": False,
                      "useChartRecognition": False,
                  })},
            files={"file": f}, timeout=600,
        )
    if resp.status_code != 200:
        raise RuntimeError(f"OCR API submit HTTP {resp.status_code}: {resp.text[:300]}")
    job_id = resp.json()["data"]["jobId"]
    json_url = ""
    for _ in range(timeout_polls):
        q = session.get(f"{JOB_URL}/{job_id}", headers=headers, timeout=60)
        if q.status_code != 200:
            raise RuntimeError(f"OCR API poll HTTP {q.status_code}")
        data = q.json()["data"]
        if data.get("state") == "done":
            json_url = data.get("resultUrl", {}).get("jsonUrl", "")
            break
        if data.get("state") == "failed":
            raise RuntimeError("OCR API state=failed")
        time.sleep(5)
    if not json_url:
        raise RuntimeError("OCR API did not return a result URL")
    dl = session.get(json_url, timeout=300)
    if dl.status_code != 200:
        raise RuntimeError(f"OCR API download HTTP {dl.status_code}")
    raw = out_dir / f"{pdf.stem}-{job_id}.jsonl"
    raw.write_bytes(dl.content)
    return {"job_id": job_id, "raw_path": str(raw), "bytes": len(dl.content)}

def build_ocr_json(part_md: Path, out_json: Path, page_start: int, page_end: int) -> dict:
    pages = parse_part_pages(part_md)
    rows = []
    for page in range(page_start, page_end + 1):
        text = pages.get(page, "")
        lines = []
        for raw in re.split(r"\n\s*\n", text):
            chunk = raw.strip()
            if not chunk or chunk.startswith("<div") or chunk.startswith("<img"):
                continue
            lines.append({"text": chunk, "bbox": [0, 0, 1190, 1682],
                          "cx": 595, "cy": 841})
        rows.append({"page": page, "width": 1190, "height": 1682, "lines": lines})
    artifact = {
        "engine": "PaddleOCR-VL",
        "pipeline_version": "v1.6",
        "transport": "aistudio_api",
        "model": MODEL,
        "source_part": str(part_md),
        "sha256": hashlib.sha256(
            json.dumps(rows, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "pages": rows,
    }
    out_json.write_text(json.dumps(artifact, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"pages": len(rows), "lines": sum(len(p["lines"]) for p in rows),
            "sha256": artifact["sha256"], "path": str(out_json)}
