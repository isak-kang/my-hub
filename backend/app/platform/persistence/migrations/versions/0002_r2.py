"""R2 tables: categories, subscriptions, transactions (ledger). See docs/backend/erd.md.

Revision ID: 0002_r2
Revises: 0001_r1
Create Date: 2027-01-03
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_r2"
down_revision = "0001_r1"
branch_labels = None
depends_on = None

UTC_TIMESTAMP = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("name", sa.String(20), nullable=False),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("created_at", UTC_TIMESTAMP, nullable=False),
        sa.Column("updated_at", UTC_TIMESTAMP, nullable=False),
        sa.CheckConstraint("kind IN ('expense', 'income')", name="ck_categories_kind"),
        sa.UniqueConstraint("user_id", "kind", "name", name="uq_categories_user_id_kind_name"),
    )
    op.create_table(
        "subscriptions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_id", sa.String(36), sa.ForeignKey("categories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("amount", sa.BigInteger, nullable=False),
        sa.Column("cycle", sa.String(16), nullable=False),
        sa.Column("billing_month", sa.Integer, nullable=True),
        sa.Column("billing_day", sa.Integer, nullable=False),
        sa.Column("next_due_date", sa.Date, nullable=True),
        sa.Column("last_recorded_on", sa.Date, nullable=True),
        sa.Column("last_recorded_cycle", sa.String(16), nullable=True),
        sa.Column("is_paused", sa.Boolean, nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("created_at", UTC_TIMESTAMP, nullable=False),
        sa.Column("updated_at", UTC_TIMESTAMP, nullable=False),
        sa.Column("deleted_at", UTC_TIMESTAMP, nullable=True),
        sa.CheckConstraint("amount >= 1", name="ck_subscriptions_amount"),
        sa.CheckConstraint("cycle IN ('monthly', 'yearly')", name="ck_subscriptions_cycle"),
        sa.CheckConstraint("last_recorded_cycle IN ('monthly', 'yearly')", name="ck_subscriptions_last_recorded_cycle"),
        sa.CheckConstraint("is_paused = (next_due_date IS NULL)", name="ck_subscriptions_paused"),
    )
    op.create_index("ix_subscriptions_user_id", "subscriptions", ["user_id"])
    op.create_index("ix_subscriptions_next_due_date", "subscriptions", ["next_due_date"])
    op.create_table(
        "transactions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_id", sa.String(36), sa.ForeignKey("categories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("amount", sa.BigInteger, nullable=False),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("memo", sa.Text, nullable=True),
        sa.Column("subscription_id", sa.String(36), sa.ForeignKey("subscriptions.id"), nullable=True),
        sa.Column("due_date", sa.Date, nullable=True),
        sa.Column("created_at", UTC_TIMESTAMP, nullable=False),
        sa.Column("updated_at", UTC_TIMESTAMP, nullable=False),
        sa.Column("deleted_at", UTC_TIMESTAMP, nullable=True),
        sa.CheckConstraint("kind IN ('expense', 'income')", name="ck_transactions_kind"),
        sa.CheckConstraint("amount >= 1", name="ck_transactions_amount"),
        # One row per occurrence, even after the user deletes it (FR-SUB-04).
        sa.UniqueConstraint("subscription_id", "due_date", name="uq_transactions_subscription_id_due_date"),
    )
    op.create_index("ix_transactions_user_id_date", "transactions", ["user_id", "date"])


def downgrade() -> None:
    op.drop_table("transactions")
    op.drop_table("subscriptions")
    op.drop_table("categories")
