"""Gamifikatsiya (Sprint 4): XP, marralar, yutuqlar, vazifalar, do‘kon, eslatmalar.

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-28 13:01:06.432039+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "daily_task_completions",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("task_code", sa.String(length=32), nullable=False),
        sa.Column(
            "completed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_daily_task_completions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "user_id", "day", "task_code", name=op.f("pk_daily_task_completions")
        ),
    )
    op.create_table(
        "purchases",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("item_code", sa.String(length=32), nullable=False),
        sa.Column("price", sa.Integer(), nullable=False),
        sa.Column(
            "purchased_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_purchases_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("user_id", "item_code", name=op.f("pk_purchases")),
    )
    op.create_table(
        "user_achievements",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column(
            "unlocked_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_achievements_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "code", name=op.f("pk_user_achievements")),
    )
    op.create_table(
        "xp_events",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=32), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("amount > 0", name=op.f("ck_xp_events_amount_positive")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_xp_events_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_xp_events")),
        sa.UniqueConstraint("idempotency_key", name=op.f("uq_xp_events_idempotency_key")),
    )
    op.create_index(
        "ix_xp_events_user_created", "xp_events", ["user_id", "created_at"], unique=False
    )
    op.create_table(
        "goal_completions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("goal_id", sa.BigInteger(), nullable=True),
        sa.Column("period", sa.String(length=16), nullable=False),
        sa.Column("unit", sa.String(length=16), nullable=False),
        sa.Column("target", sa.Integer(), nullable=False),
        sa.Column("period_key", sa.String(length=16), nullable=False),
        sa.Column(
            "completed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["goal_id"],
            ["reading_goals.id"],
            name=op.f("fk_goal_completions_goal_id_reading_goals"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_goal_completions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_goal_completions")),
        sa.UniqueConstraint(
            "user_id",
            "period",
            "unit",
            "period_key",
            name=op.f("uq_goal_completions_user_id_period_unit_period_key"),
        ),
    )
    op.create_index(
        op.f("ix_goal_completions_goal_id"), "goal_completions", ["goal_id"], unique=False
    )
    op.add_column(
        "shelf_entries",
        sa.Column("verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column("users", sa.Column("reminder_time", sa.Time(), nullable=True))
    op.add_column("users", sa.Column("last_reminder_on", sa.Date(), nullable=True))
    op.add_column("users", sa.Column("bot_blocked_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("profile_frame", sa.String(length=32), nullable=True))
    op.add_column("users", sa.Column("profile_badge", sa.String(length=32), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "profile_badge")
    op.drop_column("users", "profile_frame")
    op.drop_column("users", "bot_blocked_at")
    op.drop_column("users", "last_reminder_on")
    op.drop_column("users", "reminder_time")
    op.drop_column("shelf_entries", "verified")
    op.drop_index(op.f("ix_goal_completions_goal_id"), table_name="goal_completions")
    op.drop_table("goal_completions")
    op.drop_index("ix_xp_events_user_created", table_name="xp_events")
    op.drop_table("xp_events")
    op.drop_table("user_achievements")
    op.drop_table("purchases")
    op.drop_table("daily_task_completions")
