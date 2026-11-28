"""Ommaviy xabarlar navbati (Sprint 8).

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-28 17:57:39.555312+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "broadcasts",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("author_id", sa.BigInteger(), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("cursor_user_id", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("total", sa.Integer(), server_default="0", nullable=False),
        sa.Column("sent", sa.Integer(), server_default="0", nullable=False),
        sa.Column("failed", sa.Integer(), server_default="0", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'sending', 'done', 'cancelled')",
            name=op.f("ck_broadcasts_status_allowed"),
        ),
        sa.CheckConstraint(
            "length(text) BETWEEN 1 AND 4096", name=op.f("ck_broadcasts_text_length")
        ),
        sa.CheckConstraint(
            "sent >= 0 AND failed >= 0 AND total >= 0",
            name=op.f("ck_broadcasts_counters_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["author_id"],
            ["users.id"],
            name=op.f("fk_broadcasts_author_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_broadcasts")),
    )
    op.create_index(
        "ix_broadcasts_active",
        "broadcasts",
        ["id"],
        unique=False,
        postgresql_where=sa.text("status IN ('pending', 'sending')"),
    )


def downgrade() -> None:
    op.drop_index(
        "ix_broadcasts_active",
        table_name="broadcasts",
        postgresql_where=sa.text("status IN ('pending', 'sending')"),
    )
    op.drop_table("broadcasts")
