"""Convert PaddleOCR-VL batch artifacts into the OCR JSON shape used by ingest.

The adapter is deliberately read-only: it writes a new JSON artifact and never
touches the P3 Windows OCR artifacts or the database.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ENGINE = "PaddleOCR-VL"
VERSION = "v1.6"


def convert(run_dir: Path, out_json: Path) -> dict:
    pages = []
    for path in sorted(run_dir.glob("pages/p*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        blocks = payload.get("parsing_res_list") or []
        lines = []
        for block in blocks:
            text = (block.get("block_content") or "").strip()
            if not text:
                continue
            bbox = block.get("block_bbox") or [0, 0, 0, 0]
            x0, y0, x1, y1 = [float(v) for v in bbox[:4]]
            lines.append({
                "text": text,
                "bbox": [x0, y0, x1, y1],
                "cx": (x0 + x1) / 2,
                "cy": (y0 + y1) / 2,
                "label": block.get("block_label"),
                "order": block.get("block_order"),
            })
        page = int(path.stem[1:])
        pages.append({
            "page": page,
            "width": payload.get("width"),
            "height": payload.get("height"),
            "lines": lines,
        })
    artifact = {
        "engine": ENGINE,
        "pipeline_version": VERSION,
        "run_dir": str(run_dir),
        "sha256": hashlib.sha256(
            json.dumps(pages, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "pages": pages,
    }
    out_json.write_text(json.dumps(artifact, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"pages": len(pages), "lines": sum(len(p["lines"]) for p in pages),
            "sha256": artifact["sha256"], "path": str(out_json)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    print(json.dumps(convert(args.run_dir, args.out), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
