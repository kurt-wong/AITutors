"""Conservative archive of transient artifacts (hash-verified move to ARCHIVE)."""
from __future__ import annotations

import hashlib
import json
import shutil
import time
from pathlib import Path

ROOT = Path(r"D:\Project\AITutors")
ARCH = ROOT / "ARCHIVE" / "2026-12-06-learning-material-closeout"
TARGETS = [
    ("root", ROOT / "Knowledge Intelligence" / "runs" / "_docx_convert"),
]
DT = ROOT / "DeepTutor"
for name in ["_bio_edge", "_close_tmp2", "_gf_tmp", "_lml_tmp", "_p5_edge", "_p5_edge2",
             "_p5_pytest_tmp", "_p7_c1_edge", "_p7_c1_edge2", "_p7_c1_edge3",
             "_p7_close_tmp", "_p7_closure_edge", "_p7_closure_edge2", "_p7_edge",
             "_p7_final_tmp", "_p7_tmp", "_p7_tmp2", "_p7_tmp3", "_p7_tmp4", "_p7_tmp5",
             "_p7_tmp6", "_p7_tmp7", "_pytest_p1", "_scq_edge", "_scq_edge2", "_scq_tmp2"]:
    TARGETS.append(("deeptutor", DT / "runs" / name))
TARGETS.append(("deeptutor", DT / "web" / ".next"))


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    ARCH.mkdir(parents=True, exist_ok=True)
    manifest = {"archived_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "items": [],
                "total_files": 0, "total_bytes": 0}
    for repo, src in TARGETS:
        if not src.exists():
            continue
        rel = src.relative_to(ROOT)
        dst = ARCH / repo / rel
        files = [p for p in src.rglob("*") if p.is_file()]
        rec = {"repo": repo, "source": str(src), "dest": str(dst),
               "files": len(files), "bytes": sum(p.stat().st_size for p in files),
               "sha256": {}}
        for p in files:
            rec["sha256"][str(p.relative_to(src))] = sha(p)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        ok = dst.exists() and all((dst / k).exists() and sha(dst / k) == v
                                  for k, v in rec["sha256"].items())
        rec["verified"] = ok
        manifest["items"].append(rec)
        manifest["total_files"] += rec["files"]
        manifest["total_bytes"] += rec["bytes"]
    (ARCH / "ARCHIVE_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = ["# ARCHIVE Manifest — 2026-12-06 learning-material closeout", "",
             f"- items: {len(manifest['items'])}; files: {manifest['total_files']}; "
             f"bytes: {manifest['total_bytes']}", ""]
    for it in manifest["items"]:
        lines.append(f"- {it['repo']}: {it['source']} → {it['dest']} "
                     f"({it['files']} files, verified={it['verified']})")
    (ARCH / "ARCHIVE_MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"items": len(manifest["items"]), "files": manifest["total_files"],
                      "bytes": manifest["total_bytes"],
                      "all_verified": all(i["verified"] for i in manifest["items"])},
                     ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
