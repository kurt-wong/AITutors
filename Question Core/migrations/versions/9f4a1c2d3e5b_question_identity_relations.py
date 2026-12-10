"""Formal logical Question identity groups and similarity relations.

Revision ID: 9f4a1c2d3e5b
Revises: 8d3e5f6a7b21

Adds only new relation tables; it does not rewrite Question, Revision or
Instance rows and does not physically merge Questions.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "9f4a1c2d3e5b"
down_revision: Union[str, None] = "8d3e5f6a7b21"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "qcore_question_identity_groups",
        sa.Column("identity_group_id", sa.Uuid(), nullable=False),
        sa.Column("group_key", sa.Text(), nullable=False),
        sa.Column("canonical_question_id", sa.Uuid(), nullable=False),
        sa.Column("canonical_fingerprint", sa.Text(), nullable=True),
        sa.Column("normalization_version", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column(
            "row_created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["canonical_question_id"],
            ["qcore_questions.question_id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("identity_group_id"),
        sa.UniqueConstraint("group_key", name="uq_identity_group_key"),
    )
    op.create_index(
        "ix_identity_group_canonical",
        "qcore_question_identity_groups",
        ["canonical_question_id"],
    )

    op.create_table(
        "qcore_question_identity_group_members",
        sa.Column("member_id", sa.Uuid(), nullable=False),
        sa.Column("identity_group_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=False),
        sa.Column("is_canonical", sa.Boolean(), nullable=False),
        sa.Column("membership_source", sa.Text(), nullable=False),
        sa.Column("evidence_ref", sa.Text(), nullable=True),
        sa.Column("normalization_version", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column(
            "row_created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["identity_group_id"],
            ["qcore_question_identity_groups.identity_group_id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["qcore_questions.question_id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("member_id"),
        sa.UniqueConstraint(
            "normalization_version",
            "question_id",
            name="uq_identity_member_question_version",
        ),
        sa.UniqueConstraint(
            "identity_group_id",
            "question_id",
            name="uq_identity_member_group_question",
        ),
    )
    op.create_index(
        "ix_identity_member_question",
        "qcore_question_identity_group_members",
        ["question_id"],
    )

    op.create_table(
        "qcore_question_identity_same_evidence",
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.Column("identity_group_id", sa.Uuid(), nullable=False),
        sa.Column("question_a_id", sa.Uuid(), nullable=False),
        sa.Column("question_b_id", sa.Uuid(), nullable=False),
        sa.Column(
            "evidence_refs",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("evidence_status", sa.Text(), nullable=False),
        sa.Column("normalization_version", sa.Text(), nullable=False),
        sa.Column(
            "row_created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "question_a_id < question_b_id",
            name="ck_same_evidence_canonical_order",
        ),
        sa.ForeignKeyConstraint(
            ["identity_group_id"],
            ["qcore_question_identity_groups.identity_group_id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["question_a_id"],
            ["qcore_questions.question_id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["question_b_id"],
            ["qcore_questions.question_id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("evidence_id"),
        sa.UniqueConstraint(
            "question_a_id",
            "question_b_id",
            "normalization_version",
            name="uq_same_evidence_pair_version",
        ),
    )
    op.create_index(
        "ix_same_evidence_group",
        "qcore_question_identity_same_evidence",
        ["identity_group_id"],
    )

    op.create_table(
        "qcore_question_relations",
        sa.Column("relation_id", sa.Uuid(), nullable=False),
        sa.Column("question_a_id", sa.Uuid(), nullable=False),
        sa.Column("question_b_id", sa.Uuid(), nullable=False),
        sa.Column("relation_type", sa.Text(), nullable=False),
        sa.Column(
            "relation_dimensions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "evidence_refs",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("confidence", sa.Text(), nullable=True),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("normalization_version", sa.Text(), nullable=False),
        sa.Column(
            "row_created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "row_updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "question_a_id < question_b_id",
            name="ck_question_relation_canonical_order",
        ),
        sa.ForeignKeyConstraint(
            ["question_a_id"],
            ["qcore_questions.question_id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["question_b_id"],
            ["qcore_questions.question_id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("relation_id"),
        sa.UniqueConstraint(
            "question_a_id",
            "question_b_id",
            "relation_type",
            "normalization_version",
            name="uq_question_relation_pair_version",
        ),
    )
    op.create_index("ix_question_relation_a", "qcore_question_relations", ["question_a_id"])
    op.create_index("ix_question_relation_b", "qcore_question_relations", ["question_b_id"])


def downgrade() -> None:
    op.drop_index("ix_question_relation_b", table_name="qcore_question_relations")
    op.drop_index("ix_question_relation_a", table_name="qcore_question_relations")
    op.drop_table("qcore_question_relations")
    op.drop_index(
        "ix_same_evidence_group",
        table_name="qcore_question_identity_same_evidence",
    )
    op.drop_table("qcore_question_identity_same_evidence")
    op.drop_index("ix_identity_member_question", table_name="qcore_question_identity_group_members")
    op.drop_table("qcore_question_identity_group_members")
    op.drop_index("ix_identity_group_canonical", table_name="qcore_question_identity_groups")
    op.drop_table("qcore_question_identity_groups")
