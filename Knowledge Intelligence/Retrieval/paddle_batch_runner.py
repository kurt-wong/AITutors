"""Generic PaddleOCR-VL 1.6 batch runner.

Run with the isolated Paddle environment, not the application venv:

  <paddle-python> paddle_batch_runner.py --input-dir <png dir> --out-dir <run dir> --device gpu

The runner is intentionally fail-closed: any model/download/inference error exits
non-zero and leaves no successful manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import time
from pathlib import Path

ENGINE = "PaddleOCR-VL"
PIPELINE_VERSION = "v1.6"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-dir", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--device", default="gpu")
    ap.add_argument("--pipeline-version", default=PIPELINE_VERSION)
    args = ap.parse_args()

    from paddleocr import PaddleOCRVL

    out = args.out_dir
    pages_dir = out / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    images = sorted(args.input_dir.glob("p*.png"))
    if not images:
        raise SystemExit("no input pages")
    started = time.time()
    pipeline = PaddleOCRVL(pipeline_version=args.pipeline_version, device=args.device)
    manifest = {
        "engine": ENGINE,
        "pipeline_version": args.pipeline_version,
        "device": args.device,
        "input_dir": str(args.input_dir),
        "model_dir": "runs/paddlex_cache/official_models/PaddleOCR-VL-1.6",
        "layout_model_dir": "runs/paddlex_cache/official_models/PP-DocLayoutV3",
        "pages": [],
    }
    for img in images:
        page = int(img.stem[1:])
        shutil.copy2(img, pages_dir / img.name)
        t = time.time()
        results = list(pipeline.predict(str(img)))
        row = {"page": page, "image": img.name,
               "image_sha256": hashlib.sha256(img.read_bytes()).hexdigest(),
               "seconds": round(time.time() - t, 1)}
        for res in results:
            res.save_to_json(str(pages_dir / f"p{page:03d}.json"))
            res.save_to_markdown(str(pages_dir / f"p{page:03d}.md"))
            row["markdown_chars"] = len(str(getattr(res, "markdown", "")))
        manifest["pages"].append(row)
        (out / "pipeline_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        print(page, row["seconds"], flush=True)
    manifest["total_seconds"] = round(time.time() - started, 1)
    (out / "pipeline_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
