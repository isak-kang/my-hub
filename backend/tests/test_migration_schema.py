"""Table definitions used by the code must match the hand-written migration (docs/decisions/0007).

The migration never imports contexts, so the two can drift. This test runs the migration's
``upgrade()`` against a recording ``op`` (no database) and compares each column's type, nullability
and primary key with the tables the repositories use.
"""

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from app.contexts.identity.infrastructure import tables as identity_tables
from app.contexts.ledger.infrastructure import tables as ledger_tables
from app.contexts.schedule.infrastructure import tables as schedule_tables
from app.platform.auth import tables as platform_tables

VERSIONS = Path(__file__).resolve().parents[1] / "app/platform/persistence/migrations/versions"
DIALECT = postgresql.dialect()


def _migrated_tables() -> dict[str, sa.Table]:
    metadata = sa.MetaData()
    recorder = SimpleNamespace(
        create_table=lambda name, *columns, **kw: sa.Table(name, metadata, *columns, **kw),
        create_index=lambda *args, **kw: None,
    )
    for path in sorted(VERSIONS.glob("*.py")):
        spec = importlib.util.spec_from_file_location(path.stem, path)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.op = recorder
        module.upgrade()
    return dict(metadata.tables)


def _shape(table: sa.Table) -> dict[str, tuple[str, bool, bool]]:
    return {
        column.name: (str(column.type.compile(dialect=DIALECT)), bool(column.nullable), column.primary_key)
        for column in table.columns
    }


CODE_TABLES = [
    identity_tables.users,
    identity_tables.oauth_states,
    schedule_tables.events,
    schedule_tables.todos,
    ledger_tables.categories,
    ledger_tables.subscriptions,
    ledger_tables.transactions,
    platform_tables.sessions,
]


@pytest.mark.parametrize("table", CODE_TABLES, ids=lambda table: table.name)
def test_code_table_matches_migration(table: sa.Table) -> None:
    migrated = _migrated_tables()
    assert table.name in migrated
    assert _shape(table) == _shape(migrated[table.name])


def test_platform_reads_existing_user_columns() -> None:
    users = _migrated_tables()["users"]
    for column in platform_tables.users_access.columns:
        assert column.name in users.columns
        assert str(column.type.compile(dialect=DIALECT)) == str(
            users.columns[column.name].type.compile(dialect=DIALECT)
        )
