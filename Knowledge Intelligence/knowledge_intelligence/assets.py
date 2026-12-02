"""Shared utilities for Knowledge Intelligence assets."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path | str) -> str:
    return sha256_bytes(Path(path).read_bytes())


def sha256_json(obj) -> str:
    payload = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(payload)


def read_json(path: Path | str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_jsonl(path: Path | str) -> list[dict]:
    rows = []
    with Path(path).open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path | str, rows: list[dict]) -> str:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
        for row in rows
    ).encode("utf-8")
    path.write_bytes(payload)
    return sha256_bytes(payload)


def write_json(path: Path | str, obj) -> str:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    path.write_bytes(payload)
    return sha256_bytes(payload)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def asset_metadata(
    *,
    asset_type: str,
    asset_version: str,
    input_asset_versions: dict,
    input_hashes: dict,
    output_hash: str,
    validation_status: str,
    acceptance_status: str,
    rulebook_version: str | None = None,
    rulebook_hash: str | None = None,
    prompt_version: str | None = None,
    prompt_hash: str | None = None,
    model_provider: str | None = None,
    model_name: str | None = None,
    model_version: str | None = None,
    extra: dict | None = None,
) -> dict:
    payload = {
        "asset_type": asset_type,
        "asset_version": asset_version,
        "input_asset_versions": input_asset_versions,
        "input_hashes": input_hashes,
        "rulebook_version": rulebook_version,
        "rulebook_hash": rulebook_hash,
        "prompt_version": prompt_version,
        "prompt_hash": prompt_hash,
        "model_provider": model_provider,
        "model_name": model_name,
        "model_version": model_version,
        "generated_at": utc_now(),
        "output_hash": output_hash,
        "validation_status": validation_status,
        "acceptance_status": acceptance_status,
    }
    if extra:
        payload.update(extra)
    return payload


def normalize_ws(value: str) -> str:
    import re

    return re.sub(r"\s+", " ", value or "").strip()
