"""Boshlang‘ich sxema (Sprint 1): foydalanuvchilar, janrlar, maqsadlar, tanga ledgeri, audit.

Revision ID: 0001
Revises:
Create Date: 2026-11-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Migratsiya o‘zgarmas bo‘lishi uchun seed ma’lumotlari shu yerda “muzlatilgan”
# (ilova kodidagi `marifa.core.catalog` keyinchalik o‘zgarsa ham bu fayl o‘zgarmaydi).
DEFAULT_CATEGORIES = (
    ("badiiy-adabiyot", "📖", "Badiiy adabiyot", 10),
    ("ozbek-adabiyoti", "🇺🇿", "O‘zbek adabiyoti", 20),
    ("jahon-adabiyoti", "🌍", "Jahon adabiyoti", 30),
    ("psixologiya", "🧠", "Psixologiya", 40),
    ("shaxsiy-rivojlanish", "🌱", "Shaxsiy rivojlanish", 50),
    ("biznes", "💼", "Biznes", 60),
    ("falsafa", "🏛", "Falsafa", 70),
    ("tarix", "📜", "Tarix", 80),
    ("ilm-fan", "🔬", "Ilm-fan", 90),
    ("diniy-marifiy", "🕌", "Diniy-ma’rifiy adabiyot", 100),
    ("bolalar-adabiyoti", "🧸", "Bolalar adabiyoti", 110),
)


def upgrade() -> None:
    op.create_table(
        "account_tombstones",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("telegram_id_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "deleted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_account_tombstones")),
        sa.UniqueConstraint(
            "telegram_id_hash", name=op.f("uq_account_tombstones_telegram_id_hash")
        ),
    )
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("emoji", sa.String(length=16), server_default="", nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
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
        sa.PrimaryKeyConstraint("id", name=op.f("pk_categories")),
        sa.UniqueConstraint("slug", name=op.f("uq_categories_slug")),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("telegram_id", sa.BigInteger(), nullable=False),
        sa.Column("username", sa.String(length=32), nullable=True),
        sa.Column("first_name", sa.String(length=64), nullable=False),
        sa.Column("last_name", sa.String(length=64), nullable=True),
        sa.Column("language_code", sa.String(length=16), nullable=True),
        sa.Column("display_name", sa.String(length=32), nullable=True),
        sa.Column(
            "interests",
            postgresql.ARRAY(sa.String(length=32)),
            server_default=sa.text("'{}'::varchar[]"),
            nullable=False,
        ),
        sa.Column("role", sa.String(length=16), server_default="user", nullable=False),
        sa.Column("is_blocked", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("blocked_reason", sa.Text(), nullable=True),
        sa.Column("coin_balance", sa.Integer(), server_default="0", nullable=False),
        sa.Column("xp", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "is_profile_public", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column(
            "show_in_leaderboard", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("onboarded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.CheckConstraint("coin_balance >= 0", name=op.f("ck_users_coin_balance_non_negative")),
        sa.CheckConstraint("xp >= 0", name=op.f("ck_users_xp_non_negative")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("telegram_id", name=op.f("uq_users_telegram_id")),
    )
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("actor_id", sa.BigInteger(), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=True),
        sa.Column("target_id", sa.String(length=64), nullable=True),
        sa.Column(
            "meta",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["users.id"],
            name=op.f("fk_audit_logs_actor_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_logs")),
    )
    op.create_index(
        "ix_audit_logs_action_created",
        "audit_logs",
        ["action", sa.literal_column("created_at DESC")],
        unique=False,
    )
    op.create_index(op.f("ix_audit_logs_actor_id"), "audit_logs", ["actor_id"], unique=False)
    op.create_table(
        "coin_transactions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("balance_after", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=32), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column(
            "meta",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("actor_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("amount <> 0", name=op.f("ck_coin_transactions_amount_non_zero")),
        sa.CheckConstraint(
            "balance_after >= 0", name=op.f("ck_coin_transactions_balance_after_non_negative")
        ),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["users.id"],
            name=op.f("fk_coin_transactions_actor_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_coin_transactions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_coin_transactions")),
        sa.UniqueConstraint("idempotency_key", name=op.f("uq_coin_transactions_idempotency_key")),
    )
    op.create_index(
        op.f("ix_coin_transactions_actor_id"), "coin_transactions", ["actor_id"], unique=False
    )
    op.create_index(
        "ix_coin_transactions_user_created",
        "coin_transactions",
        ["user_id", sa.literal_column("created_at DESC")],
        unique=False,
    )
    op.create_table(
        "reading_goals",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("period", sa.String(length=16), nullable=False),
        sa.Column("unit", sa.String(length=16), nullable=False),
        sa.Column("target", sa.Integer(), nullable=False),
        sa.Column("preset_code", sa.String(length=32), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("target > 0", name=op.f("ck_reading_goals_target_positive")),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_reading_goals_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reading_goals")),
    )
    op.create_index(op.f("ix_reading_goals_user_id"), "reading_goals", ["user_id"], unique=False)
    op.create_index(
        "uq_reading_goals_active_user_period_unit",
        "reading_goals",
        ["user_id", "period", "unit"],
        unique=True,
        postgresql_where=sa.text("is_active"),
    )
    op.create_table(
        "user_favorite_categories",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["categories.id"],
            name=op.f("fk_user_favorite_categories_category_id_categories"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_favorite_categories_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "category_id", name=op.f("pk_user_favorite_categories")),
    )
    op.create_index(
        op.f("ix_user_favorite_categories_category_id"),
        "user_favorite_categories",
        ["category_id"],
        unique=False,
    )

    # Boshlang‘ich janrlar (keyinchalik admin paneldan boshqariladi).
    categories = sa.table(
        "categories",
        sa.column("slug", sa.String),
        sa.column("emoji", sa.String),
        sa.column("name", sa.String),
        sa.column("sort_order", sa.Integer),
    )
    op.bulk_insert(
        categories,
        [
            {"slug": slug, "emoji": emoji, "name": name, "sort_order": order}
            for slug, emoji, name, order in DEFAULT_CATEGORIES
        ],
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_user_favorite_categories_category_id"), table_name="user_favorite_categories"
    )
    op.drop_table("user_favorite_categories")
    op.drop_index(
        "uq_reading_goals_active_user_period_unit",
        table_name="reading_goals",
        postgresql_where=sa.text("is_active"),
    )
    op.drop_index(op.f("ix_reading_goals_user_id"), table_name="reading_goals")
    op.drop_table("reading_goals")
    op.drop_index("ix_coin_transactions_user_created", table_name="coin_transactions")
    op.drop_index(op.f("ix_coin_transactions_actor_id"), table_name="coin_transactions")
    op.drop_table("coin_transactions")
    op.drop_index(op.f("ix_audit_logs_actor_id"), table_name="audit_logs")
    op.drop_index("ix_audit_logs_action_created", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_table("users")
    op.drop_table("categories")
    op.drop_table("account_tombstones")
