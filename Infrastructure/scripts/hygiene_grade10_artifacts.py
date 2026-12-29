# -*- coding: utf-8 -*-
"""Remove duplicate binary derivatives from historical grade10 run trees.

Canonical source PDFs live in prod_packages_v2; historical arch_* trees retain
their manifests/markdown/json evidence. A source PDF is removed only when the
canonical package contains byte-identical source.pdf. OCR page images under the
historical trees are derivatives of those PDFs and are removed.
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(r"D:\Project\AITutors\Question Core\runs\grade10_exam_import_01")
CANON = ROOT / "prod_packages_v2"
ARCH = [ROOT / "arch_d_batch", ROOT / "arch_d_persist", ROOT / "arch_nc_probe"]
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".wmf", ".emf"}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    apply = "--apply" in sys.argv
    stats = {"pdf_duplicate": 0, "pdf_unique": 0, "images": 0,
             "pdf_bytes": 0, "image_bytes": 0, "errors": []}
    for tree in ARCH:
        if not tree.exists():
            continue
        for exam in sorted(tree.iterdir()):
            if not exam.is_dir():
                continue
            src = exam / "source.pdf"
            if src.is_file():
                canon = CANON / exam.name / "source.pdf"
                try:
                    identical = canon.is_file() and src.stat().st_size == canon.stat().st_size and sha(src) == sha(canon)
                except Exception as exc:  # noqa: BLE001
                    stats["errors"].append(f"{src}: {exc}")
                    identical = False
                if identical:
                    stats["pdf_duplicate"] += 1
                    stats["pdf_bytes"] += src.stat().st_size
                    if apply:
                        src.unlink()
                else:
                    stats["pdf_unique"] += 1
            for p in exam.rglob("*"):
                if p.is_file() and p.suffix.lower() in IMAGE_EXT:
                    stats["images"] += 1
                    stats["image_bytes"] += p.stat().st_size
                    if apply:
                        p.unlink()
    print(json.dumps({**stats, "apply": apply,
                      "pdf_duplicate_gb": round(stats["pdf_bytes"] / 1024**3, 2),
                      "image_gb": round(stats["image_bytes"] / 1024**3, 2)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
