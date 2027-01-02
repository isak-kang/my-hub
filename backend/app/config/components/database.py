from app.config.components.base import BaseConfig


class DatabaseConfig(BaseConfig):
    """Database settings, read as ``get_settings().database``.

    ``DATABASE_URL`` is an async SQLAlchemy URL for PostgreSQL, e.g.
    ``postgresql+asyncpg://myhub:<password>@localhost:5432/myhub`` (decision 0010).
    Empty means no database: the app starts, but routes that need one fail.
    """

    database_url: str = ""
    database_echo: bool = False
