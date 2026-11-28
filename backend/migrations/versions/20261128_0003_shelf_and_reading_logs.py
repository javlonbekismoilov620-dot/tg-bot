"""Shaxsiy javon va o‘qish jurnali (Sprint 3).

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-28 12:46:20.897904+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "reading_logs",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("book_id", sa.Integer(), nullable=True),
        sa.Column("logged_on", sa.Date(), nullable=False),
        sa.Column("pages", sa.Integer(), server_default="0", nullable=False),
        sa.Column("minutes", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("minutes BETWEEN 0 AND 600", name=op.f("ck_reading_logs_minutes_range")),
        sa.CheckConstraint("pages > 0 OR minutes > 0", name=op.f("ck_reading_logs_not_empty")),
        sa.CheckConstraint("pages BETWEEN 0 AND 1000", name=op.f("ck_reading_logs_pages_range")),
        sa.ForeignKeyConstraint(
            ["book_id"],
            ["books.id"],
            name=op.f("fk_reading_logs_book_id_books"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_reading_logs_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reading_logs")),
    )
    op.create_index(op.f("ix_reading_logs_book_id"), "reading_logs", ["book_id"], unique=False)
    op.create_index("ix_reading_logs_day", "reading_logs", ["logged_on"], unique=False)
    op.create_index(
        "ix_reading_logs_user_day", "reading_logs", ["user_id", "logged_on"], unique=False
    )
    op.create_table(
        "shelf_entries",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("book_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("is_favorite", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("current_page", sa.Integer(), server_default="0", nullable=False),
        sa.Column("rating", sa.SmallInteger(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('want', 'reading', 'finished', 'later')",
            name=op.f("ck_shelf_entries_status_allowed"),
        ),
        sa.CheckConstraint(
            "current_page >= 0", name=op.f("ck_shelf_entries_current_page_non_negative")
        ),
        sa.CheckConstraint(
            "rating IS NULL OR rating BETWEEN 1 AND 5", name=op.f("ck_shelf_entries_rating_range")
        ),
        sa.ForeignKeyConstraint(
            ["book_id"],
            ["books.id"],
            name=op.f("fk_shelf_entries_book_id_books"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_shelf_entries_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_shelf_entries")),
        sa.UniqueConstraint("user_id", "book_id", name=op.f("uq_shelf_entries_user_id_book_id")),
    )
    op.create_index(
        "ix_shelf_entries_book_status", "shelf_entries", ["book_id", "status"], unique=False
    )
    op.create_index(
        "ix_shelf_entries_user_status",
        "shelf_entries",
        ["user_id", "status", sa.literal_column("updated_at DESC")],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_shelf_entries_user_status", table_name="shelf_entries")
    op.drop_index("ix_shelf_entries_book_status", table_name="shelf_entries")
    op.drop_table("shelf_entries")
    op.drop_index("ix_reading_logs_user_day", table_name="reading_logs")
    op.drop_index("ix_reading_logs_day", table_name="reading_logs")
    op.drop_index(op.f("ix_reading_logs_book_id"), table_name="reading_logs")
    op.drop_table("reading_logs")
