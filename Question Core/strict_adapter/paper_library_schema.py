# -*- coding: utf-8 -*-
"""Schema lifecycle helpers for the QCore Paper Library.

The Paper Library schema is owned by the QCore Alembic migration track.  Request
handlers only *check* that the schema is provisioned; they never create or
alter database objects.  DDL runs through the explicit provisioning command
``python -m strict_adapter.paper_library_provision`` or the normal Alembic
deployment step.
"""
from __future__ import annotations

from typing import Callable

import psycopg2

SCHEMA = "aitutors_library"
SCHEMA_METADATA_TABLE = f"{SCHEMA}.schema_metadata"
#: Bump this together with a Paper Library Alembic migration.
PAPER_LIBRARY_SCHEMA_VERSION = 1


class PaperLibrarySchemaNotProvisioned(RuntimeError):
    """The Paper Library schema or its version row is absent."""


class PaperLibrarySchemaVersionMismatch(RuntimeError):
    """The provisioned Paper Library schema is not the expected version."""


def assert_schema_ready(connect: Callable[[], object]) -> None:
    """Read-only schema readiness check.

    ``assert_schema_ready`` is deliberately separate from provisioning.  It
    only selects the version row; callers must provision the schema first with
    the explicit command.  A missing schema/table or missing version row is a
    distinct, fail-closed error rather than an empty business result.
    """
    try:
        with connect() as conn:  # type: ignore[operator]
            with conn.cursor() as cur:  # type: ignore[attr-defined]
                cur.execute(
                    f"SELECT version FROM {SCHEMA_METADATA_TABLE} "
                    "ORDER BY version DESC LIMIT 1"
                )
                row = cur.fetchone()
    except (psycopg2.errors.InvalidSchemaName, psycopg2.errors.UndefinedTable):
        raise PaperLibrarySchemaNotProvisioned(
            "Paper Library schema is not provisioned"
        ) from None

    if row is None:
        raise PaperLibrarySchemaNotProvisioned(
            "Paper Library schema is not provisioned"
        )
    try:
        version = int(row[0])
    except (TypeError, ValueError):
        raise PaperLibrarySchemaVersionMismatch(
            "Paper Library schema version is not readable"
        ) from None
    if version != PAPER_LIBRARY_SCHEMA_VERSION:
        raise PaperLibrarySchemaVersionMismatch(
            "Paper Library schema version is not compatible"
        )


__all__ = [
    "SCHEMA",
    "SCHEMA_METADATA_TABLE",
    "PAPER_LIBRARY_SCHEMA_VERSION",
    "PaperLibrarySchemaNotProvisioned",
    "PaperLibrarySchemaVersionMismatch",
    "assert_schema_ready",
]
