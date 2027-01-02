"""Tables ledger owns. Definitions match the hand-written migration ``0002_r2``."""

import sqlalchemy as sa

metadata = sa.MetaData()

categories = sa.Table(
    "categories",
    metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("user_id", sa.String(36), nullable=False),
    sa.Column("kind", sa.String(16), nullable=False),
    sa.Column("name", sa.String(20), nullable=False),
    sa.Column("position", sa.Integer, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
)

subscriptions = sa.Table(
    "subscriptions",
    metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("user_id", sa.String(36), nullable=False),
    sa.Column("category_id", sa.String(36), nullable=False),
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
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
)

transactions = sa.Table(
    "transactions",
    metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("user_id", sa.String(36), nullable=False),
    sa.Column("category_id", sa.String(36), nullable=False),
    sa.Column("kind", sa.String(16), nullable=False),
    sa.Column("amount", sa.BigInteger, nullable=False),
    sa.Column("date", sa.Date, nullable=False),
    sa.Column("memo", sa.Text, nullable=True),
    sa.Column("subscription_id", sa.String(36), nullable=True),
    sa.Column("due_date", sa.Date, nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
)
