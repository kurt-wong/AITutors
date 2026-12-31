#!/usr/bin/env python3
"""Controlled full generation CLI for QCore Source Document projection.

Reads QCore tables and source files read-only; writes only the configured projection directory.
No database writes, no automatic scheduler, no production service changes.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine

_QCORE_ROOT = Path(__file__).resolve().parents[1]
if str(_QCORE_ROOT) not in sys.path:
    sys.path.insert(0, str(_QCORE_ROOT))
from strict_adapter.source_document_projection import (  # noqa: E402
    DEFAULT_VALID_FOR_SECONDS,
    ProjectionStore,
    generate_projection,
    projection_root_from_env,
)


def _default_source_roots() -> list[str]:
    raw = os.environ.get("QCORE_SOURCE_DOCUMENT_ROOTS", "").strip()
    if raw:
        return [p for p in raw.split(os.pathsep) if p.strip()]
    qcore_root = Path(__file__).resolve().parents[1]
    roots = [str(qcore_root / "runs")]
    return roots


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Generate QCore Source Document projection (full snapshot)")
    ap.add_argument("--projection-root", default="", help="QCore-owned projection root (env fallback)")
    ap.add_argument("--source-root", action="append", default=[], help="source.md root; repeatable")
    ap.add_argument("--valid-for-seconds", type=int, default=DEFAULT_VALID_FOR_SECONDS)
    ap.add_argument("--lock-timeout", type=float, default=0.0)
    ap.add_argument("--now", default="", help="UTC ISO timestamp for deterministic generation")
    ap.add_argument("--rollback-to", default="", help="atomically repoint current to an existing version")
    ap.add_argument("--list-versions", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.projection_root) if args.projection_root else projection_root_from_env()
    store = ProjectionStore(root)
    if args.list_versions:
        print(json.dumps({
            "root": str(root),
            "current": store.current_pointer(),
            "versions": sorted(p.name for p in store.versions.iterdir() if p.is_dir())
            if store.versions.exists() else [],
        }, ensure_ascii=False, indent=2))
        return 0
    if args.rollback_to:
        store.acquire_lock(timeout=args.lock_timeout)
        try:
            pointer = store.rollback(args.rollback_to)
        finally:
            store.release_lock()
        print(json.dumps({"rollback": pointer}, ensure_ascii=False, indent=2))
        return 0
    db_url = os.environ.get("QCORE_DATABASE_URL", "").strip()
    if not db_url:
        ap.error("QCORE_DATABASE_URL is required (read-only generation source)")
    now = datetime.fromisoformat(args.now.replace("Z", "+00:00")) if args.now else None
    if now is not None and now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    roots = args.source_root or _default_source_roots()
    engine = create_engine(db_url)
    manifest = generate_projection(
        engine, store, roots, now=now, valid_for_seconds=args.valid_for_seconds,
        lock_timeout=args.lock_timeout,
    )
    print(json.dumps({
        "projection_root": str(root),
        "projection_version": manifest["projection_version"],
        "record_count": manifest["record_count"],
        "source_document_count": manifest["source_document_count"],
        "generation_status": manifest["generation_status"],
        "published_state_watermark": manifest["published_state_watermark"],
        "warnings": manifest["warnings"],
        "valid_until": manifest["valid_until"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
