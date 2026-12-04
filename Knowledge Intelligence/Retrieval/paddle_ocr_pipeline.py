"""Diagnostic-only local PaddleOCR-VL pipeline contract.

Production scanned ingestion uses the existing Preprocessing AIStudio OCR API
(``paddle_ocr_api.py``). This module is retained for local diagnostics and must
never be selected by the production ingestion path: ``material_ingest`` requires
``transport='aistudio_api'`` unless the explicit diagnostic flag is used.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

ENGINE = "PaddleOCR-VL"
PIPELINE_VERSION = "v1.6"
DEFAULT_CACHE = "runs/paddlex_cache"


class PipelineError(RuntimeError):
    pass


def check_environment(paddle_python: str | Path) -> dict:
    """Verify the isolated Paddle environment can construct the pipeline."""
    exe = Path(paddle_python)
    if not exe.is_file():
        raise PipelineError(f"Paddle Python not found: {exe}")
    code = (
        "from paddleocr import PaddleOCRVL; import paddle, paddleocr; "
        "print(paddle.__version__, paddleocr.__version__)"
    )
    proc = subprocess.run([str(exe), "-c", code], capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise PipelineError(f"PaddleOCR-VL environment check failed: {proc.stderr[-1000:]}")
    return {"python": str(exe), "versions": proc.stdout.strip()}


def run_pipeline(images_dir: Path, out_dir: Path, *, paddle_python: str | Path,
                 device: str = "gpu", timeout: int = 3600) -> dict:
    """Run the full PaddleOCR-VL 1.6 layout+VLM pipeline.

    There is deliberately no exception handler that falls back to Windows OCR.
    """
    check_environment(paddle_python)
    runner = Path(__file__).resolve().parent / "paddle_batch_runner.py"
    if not runner.is_file():
        raise PipelineError(f"runner missing: {runner}")
    out_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.setdefault("PADDLE_PDX_CACHE_HOME", str(Path(DEFAULT_CACHE).resolve()))
    env.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
    env.setdefault("NO_PROXY", "*")
    cmd = [str(paddle_python), str(runner), "--input-dir", str(images_dir),
           "--out-dir", str(out_dir), "--device", device]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
    if proc.returncode != 0:
        raise PipelineError(f"PaddleOCR-VL run failed: {proc.stderr[-2000:]}")
    return validate_run(out_dir)


def validate_run(run_dir: Path) -> dict:
    """Validate a run manifest and its page artifacts; raise on any gap."""
    manifest_path = run_dir / "pipeline_manifest.json"
    if not manifest_path.is_file():
        raise PipelineError(f"missing pipeline manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("engine") != ENGINE:
        raise PipelineError(f"wrong OCR engine: {manifest.get('engine')!r}")
    if manifest.get("pipeline_version") != PIPELINE_VERSION:
        raise PipelineError(f"wrong pipeline version: {manifest.get('pipeline_version')!r}")
    pages = manifest.get("pages") or []
    if not pages:
        raise PipelineError("run has no pages")
    for row in pages:
        page = int(row["page"])
        for suffix in ("json", "md"):
            artifact = run_dir / "pages" / f"p{page:03d}.{suffix}"
            if not artifact.is_file():
                raise PipelineError(f"missing page artifact: {artifact}")
        image = run_dir / "pages" / row["image"]
        if image.is_file() and row.get("image_sha256"):
            actual = hashlib.sha256(image.read_bytes()).hexdigest()
            if actual != row["image_sha256"]:
                raise PipelineError(f"image hash mismatch: {row['image']}")
    return {"engine": ENGINE, "pipeline_version": PIPELINE_VERSION,
            "pages": len(pages), "total_seconds": manifest.get("total_seconds")}
