"""Two-stage identity: question fingerprint + occurrence fingerprint.

This migration only adds nullable columns and partial unique indexes.  Existing
qk2 rows remain valid and are not rewritten; their fingerprints stay NULL until
a future, explicitly authorized backfill.

Revision ID: 8d3e5f6a7b21
Revises: 7e8f9a0b1c2d
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "8d3e5f6a7b21"
down_revision: Union[str, None] = "7e8f9a0b1c2d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "qcore_questions",
        sa.Column("content_fingerprint", sa.Text(), nullable=True),
    )
    op.create_index(
        "uq_question_content_fingerprint",
        "qcore_questions",
        ["content_fingerprint"],
        unique=True,
        postgresql_where=sa.text("content_fingerprint IS NOT NULL"),
    )
    op.create_index(
        "ix_revisions_content_hash",
        "qcore_revisions",
        ["content_hash"],
        unique=False,
    )
    op.add_column(
        "qcore_question_instances",
        sa.Column("occurrence_fingerprint", sa.Text(), nullable=True),
    )
    op.create_index(
        "uq_instance_occurrence_fingerprint",
        "qcore_question_instances",
        ["occurrence_fingerprint"],
        unique=True,
        postgresql_where=sa.text("occurrence_fingerprint IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_revisions_content_hash", table_name="qcore_revisions")
    op.drop_index(
        "uq_instance_occurrence_fingerprint",
        table_name="qcore_question_instances",
    )
    op.drop_column("qcore_question_instances", "occurrence_fingerprint")
    op.drop_index("uq_question_content_fingerprint", table_name="qcore_questions")
    op.drop_column("qcore_questions", "content_fingerprint")
