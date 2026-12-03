"""Refresh manifests/asset_index.json from actual asset manifests and rulebooks.

Run after KR-0.2 / QKM-0.2 are produced. The script never invents status: it
copies validation/acceptance values from each asset manifest and hashes the
files on disk.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_intelligence.assets import (  # noqa: E402
    read_json,
    sha256_file,
    utc_now,
    write_json,
)

KF_MANIFEST = Path(
    r"D:\Project\AITutors\Preprocessing\knowledge_foundation\v0.1_usable\manifest.json"
)
KC = ROOT / "Knowledge Canonical"
KR = ROOT / "Knowledge Relations"
QKM = ROOT / "Question Mapping"
TM = ROOT / "Teaching Materials"


def asset_entry(asset_dir: Path, version: str = "v0.2", manifest_name: str = "manifest.json") -> dict:
    manifest_path = asset_dir / version / manifest_name
    if not manifest_path.is_file():
        return {"status": "pending"}
    manifest = read_json(manifest_path)
    return {
        "asset_version": manifest.get("asset_version"),
        "path": (asset_dir.relative_to(ROOT.parent) / version).as_posix(),
        "manifest_sha256": sha256_file(manifest_path),
        "input_asset_versions": manifest.get("input_asset_versions"),
        "input_hashes": manifest.get("input_hashes"),
        "rulebook_version": manifest.get("rulebook_version"),
        "rulebook_hash": manifest.get("rulebook_hash"),
        "prompt_version": manifest.get("prompt_version"),
        "prompt_hash": manifest.get("prompt_hash"),
        "model_provider": manifest.get("model_provider"),
        "model_name": manifest.get("model_name"),
        "model_version": manifest.get("model_version"),
        "output_hash": manifest.get("output_hash"),
        "validation_status": manifest.get("validation_status"),
        "acceptance_status": manifest.get("acceptance_status"),
        "counts": (manifest.get("counts") or {})
        or {
            key: manifest.get(key)
            for key in (
                "input_rows",
                "raw_rows",
                "result_rows",
                "decisions",
                "accepted_prerequisites",
                "path_eligible",
                "statuses",
                "roles",
                "accepted_questions",
                "mapped_questions",
                "no_match",
                "needs_review",
                "invalid",
                "pages",
                "units",
                "unit_types",
                "assets",
                "bindings",
                "binding_statuses",
            )
            if key in manifest
        },
    }


def main() -> int:
    index = {
        "index_version": "KI-INDEX-0.1",
        "generated_at": utc_now(),
        "assets": {
            "knowledge_foundation": {
                "asset_version": "V0.1-usable",
                "path": "Preprocessing/knowledge_foundation/v0.1_usable",
                "manifest_sha256": sha256_file(KF_MANIFEST),
                "owner": "Preprocessing",
                "acceptance_status": "accepted",
                "preprocessing_commit": "5c3f4d388b01b38b9a06eafef7ae4cde1dd925f0",
            },
            "knowledge_canonical": {
                "asset_version": "KFC-0.1",
                "path": "Knowledge Intelligence/Knowledge Canonical",
                "manifest_sha256": sha256_file(KC / "manifest.json"),
                "input_asset_versions": {"knowledge_foundation": "V0.1-usable"},
                "input_hashes": {"knowledge_foundation_manifest": sha256_file(KF_MANIFEST)},
                "acceptance_status": "accepted",
                "note": "Migrated from Root Knowledge Canonical; history preserved via git mv.",
            },
            "knowledge_relations": asset_entry(KR, "v0.2"),
            "question_mapping": asset_entry(QKM, "v0.2"),
            "teaching_materials": asset_entry(TM, "v0.1"),
        },
        "increments": {
            "knowledge_relations": [asset_entry(KR, "v0.3")],
            "question_mapping": [asset_entry(QKM, "v0.3")],
        },
        "consumer_contract": {
            "version": "KI-CONSUMER-0.1",
            "sha256": sha256_file(ROOT / "contracts" / "consumer_contract.json"),
        },
    }
    write_json(ROOT / "manifests" / "asset_index.json", index)
    print(json.dumps(index["assets"]["knowledge_relations"], ensure_ascii=False)[:400])
    print(json.dumps(index["assets"]["question_mapping"], ensure_ascii=False)[:400])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
