"""Lazy database access: the corpus explorer keeps working when PostgreSQL is down."""

import threading
from contextlib import contextmanager
from typing import Iterator

import sqlalchemy as sa
from alembic import command
from alembic.config import Config

from observatory.config import PROJECT_ROOT

MIGRATIONS = PROJECT_ROOT / "backend" / "migrations"


class DatabaseUnavailable(RuntimeError):
    pass


class Database:
    def __init__(self, url: str):
        options: dict = {"pool_pre_ping": True}
        if url.startswith("postgresql"):
            options["connect_args"] = {"connect_timeout": 3}
        self._engine = sa.create_engine(url, **options)
        if url.startswith("sqlite"):
            sa.event.listen(self._engine, "connect", lambda dbapi, _: dbapi.execute("PRAGMA foreign_keys=ON"))
        self._lock = threading.Lock()
        self._migrated = False

    def _migrate(self) -> None:
        with self._lock:
            if self._migrated:
                return
            config = Config()
            config.set_main_option("script_location", str(MIGRATIONS))
            with self._engine.begin() as connection:
                config.attributes["connection"] = connection
                command.upgrade(config, "head")
            self._migrated = True

    @contextmanager
    def transaction(self) -> Iterator[sa.Connection]:
        try:
            self._migrate()
            with self._engine.begin() as connection:
                yield connection
        except (sa.exc.OperationalError, sa.exc.InterfaceError) as exc:
            raise DatabaseUnavailable(
                "PostgreSQL non raggiungibile: avvia Docker Desktop ed esegui 'docker compose up -d postgres'."
            ) from exc
