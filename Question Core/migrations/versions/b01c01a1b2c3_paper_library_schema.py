"""Paper Library schema: explicit provisioned storage and version marker.

Revision ID: b01c01a1b2c3
Revises: 9f4a1c2d3e5b

The Paper Library schema used to be created lazily by the API handler.  It is
now a first-class Alembic migration.  The SQL is intentionally idempotent so
an installation that already has the two tables from the old lazy bootstrap
keeps its data and simply gains the version marker.
"""
from typing import Sequence, Union

from alembic import op


revision: str = "b01c01a1b2c3"
down_revision: Union[str, None] = "9f4a1c2d3e5b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "aitutors_library"


def upgrade() -> None:
    # Serialize concurrent Alembic runs that may both be attempting the Paper
    # Library migration.  The explicit provisioning command uses a separate
    # session lock around the whole upgrade.
    op.execute("SELECT pg_advisory_xact_lock(7019001)")
    op.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {SCHEMA}.paper (
            id UUID PRIMARY KEY,
            title TEXT NOT NULL,
            subject TEXT NOT NULL DEFAULT '',
            exam_type TEXT NOT NULL DEFAULT '',
            year INTEGER,
            region TEXT NOT NULL DEFAULT '',
            paper_variant TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT '',
            visibility TEXT NOT NULL DEFAULT 'private',
            sha256 TEXT NOT NULL UNIQUE,
            object_key TEXT NOT NULL,
            page_count INTEGER,
            version INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """
    )
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {SCHEMA}.paper_question_link (
            id UUID PRIMARY KEY,
            paper_id UUID NOT NULL REFERENCES {SCHEMA}.paper(id) ON DELETE CASCADE,
            question_id TEXT NOT NULL,
            revision_id TEXT NOT NULL DEFAULT '',
            page INTEGER,
            region JSONB,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """
    )
    op.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {SCHEMA}.schema_metadata (
            version INTEGER PRIMARY KEY,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """
    )
    op.execute(
        f"""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM {SCHEMA}.schema_metadata WHERE version <> 1
            ) THEN
                RAISE EXCEPTION 'Paper Library schema version is incompatible';
            END IF;
        END
        $$;
        """
    )
    op.execute(
        f"INSERT INTO {SCHEMA}.schema_metadata (version) VALUES (1) "
        "ON CONFLICT (version) DO NOTHING"
    )


def downgrade() -> None:
    # Deliberately non-destructive: the two data tables may contain live
    # metadata and are not dropped by a rollback.  Removing the version marker
    # makes the API fail closed until the explicit migration is re-applied.
    op.execute(f"DROP TABLE IF EXISTS {SCHEMA}.schema_metadata")
