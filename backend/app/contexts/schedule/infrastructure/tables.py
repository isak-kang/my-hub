"""Tables schedule owns. Definitions match the hand-written migration ``0001_r1``."""

import sqlalchemy as sa

metadata = sa.MetaData()

events = sa.Table(
    "events",
    metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("user_id", sa.String(36), nullable=False),
    sa.Column("title", sa.String(100), nullable=False),
    sa.Column("date", sa.Date, nullable=False),
    sa.Column("all_day", sa.Boolean, nullable=False),
    sa.Column("start_time", sa.String(5), nullable=True),
    sa.Column("end_time", sa.String(5), nullable=True),
    sa.Column("memo", sa.Text, nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
)

todos = sa.Table(
    "todos",
    metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("user_id", sa.String(36), nullable=False),
    sa.Column("title", sa.String(100), nullable=False),
    sa.Column("due_date", sa.Date, nullable=True),
    sa.Column("memo", sa.Text, nullable=True),
    sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
)
