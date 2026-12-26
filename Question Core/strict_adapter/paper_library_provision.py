# -*- coding: utf-8 -*-
"""Explicit Paper Library schema provisioning / status command.

Run from the Question Core project root:

    QCORE_DATABASE_URL=postgresql://... python -m strict_adapter.paper_library_provision
    QCORE_DATABASE_URL=postgresql://... python -m strict_adapter.paper_library_provision --check

Provisioning uses the existing Alembic migration track (``upgrade head``).
It is idempotent and serialized by a PostgreSQL session advisory lock, so
concurrent deployment steps cannot create competing schema versions.  API
request handlers never call this module's DDL; they only run the read-only
readiness check.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
import psycopg2

from strict_adapter.paper_library_schema import (
    PaperLibrarySchemaNotProvisioned,
    PaperLibrarySchemaVersionMismatch,
    assert_schema_ready,
)

_PROVISION_LOCK_KEY = 7019000


def _project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _alembic_config() -> Config:
    ini = _project_root() / "alembic.ini"
    if not ini.is_file():
        raise RuntimeError(f"alembic.ini not found at {ini}")
    return Config(str(ini))


def _dsn() -> str:
    raw = os.environ.get("QCORE_DATABASE_URL", "").strip()
    if not raw:
        raise RuntimeError("QCORE_DATABASE_URL is required")
    return raw.replace("postgresql+psycopg2://", "postgresql://", 1)


def _connect() -> psycopg2.extensions.connection:
    return psycopg2.connect(_dsn())


def check() -> int:
    """Return 0 only when the Paper Library schema version is ready."""
    try:
        assert_schema_ready(_connect)
    except PaperLibrarySchemaNotProvisioned:
        print("Paper Library schema: NOT_PROVISIONED")
        return 1
    except PaperLibrarySchemaVersionMismatch:
        print("Paper Library schema: VERSION_MISMATCH")
        return 1
    except Exception as exc:  # noqa: BLE001 - command reports failure clearly
        print(f"Paper Library schema: ERROR ({type(exc).__name__})")
        return 1
    print("Paper Library schema: READY")
    return 0


def provision() -> int:
    """Apply the Alembic migration track under a session advisory lock."""
    config = _alembic_config()
    lock_conn = _connect()
    try:
        # The lock is held for the whole Alembic upgrade, not just the DDL in
        # one migration.  Concurrent operators therefore see the first
        # upgrade's version table before they start.
        lock_conn.autocommit = True
        with lock_conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_lock(%s)", (_PROVISION_LOCK_KEY,))
        try:
            command.upgrade(config, "head")
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                f"Alembic upgrade head failed: {type(exc).__name__}: "
                f"{str(exc).splitlines()[0][:300] if str(exc) else ''}"
            ) from exc
        # Verify the explicit, API-visible version marker.
        try:
            assert_schema_ready(_connect)
        except PaperLibrarySchemaNotProvisioned:
            # Alembic can be at head while the Paper Library schema itself is
            # absent (for example after a restore that omitted this schema).
            # Re-run only the Paper Library revision through the normal
            # migration track; existing tables are preserved by IF NOT EXISTS.
            command.stamp(config, "9f4a1c2d3e5b")
            command.upgrade(config, "head")
            assert_schema_ready(_connect)
        print("Paper Library schema provisioned (Alembic head, version 1).")
        return 0
    finally:
        try:
            with lock_conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_unlock(%s)", (_PROVISION_LOCK_KEY,))
        finally:
            lock_conn.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Provision or check the QCore Paper Library schema"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="read-only readiness check; never runs DDL",
    )
    args = parser.parse_args(argv)
    try:
        return check() if args.check else provision()
    except Exception as exc:  # noqa: BLE001
        message = str(exc).splitlines()[0][:500] if str(exc) else ""
        message = re.sub(r"postgresql(?:\+\w+)?://\S+", "postgresql://[REDACTED]", message)
        print(
            f"Paper Library provisioning failed: {type(exc).__name__}"
            + (f": {message}" if message else ""),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
