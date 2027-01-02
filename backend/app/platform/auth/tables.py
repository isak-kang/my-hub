"""Tables the platform session check touches. Definitions match the migration ``0001_r1``."""

import sqlalchemy as sa

metadata = sa.MetaData()

sessions = sa.Table(
    "sessions",
    metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("user_id", sa.String(36), nullable=False),
    sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
    sa.Column("user_agent", sa.Text, nullable=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
)

# Read-only view of the identity-owned users table: only the columns the check needs (decision 0009).
users_access = sa.table(
    "users",
    sa.column("id", sa.String(36)),
    sa.column("status", sa.String(16)),
    sa.column("time_zone", sa.String(64)),
)
