"""
The Postgres cluster shared by all product stacks, see ``docker/postgres/``.

Every product gets its own databases in it (``<db>`` plus the ``<db>_init`` and
``<db>_baseline`` templates, see :mod:`.service`). Redis is not shared: it stays in the
product stacks.

The service manager talks to the cluster with psycopg, through the port that the
compose file publishes on ``127.0.0.1``.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field

import psycopg
from psycopg import sql

from .compose import ComposeProject, ensure_network
from .definitions import (
    POSTGRES_DIR,
    POSTGRES_PORT,
    POSTGRES_PROJECT_NAME,
    SHARED_NETWORK,
)

logger = logging.getLogger(__name__)

TEMPLATE_SUFFIXES = ("init", "baseline")


@dataclass
class SharedDatabase:
    name: str = "postgres"
    compose: ComposeProject = field(init=False)

    def __post_init__(self) -> None:
        self.compose = ComposeProject(
            compose_file=POSTGRES_DIR / "compose.yaml",
            project_name=POSTGRES_PROJECT_NAME,
        )

    # Lifecycle

    def is_running(self) -> bool:
        return any(
            container.service == "db" and container.state == "running"
            for container in self.compose.ps()
        )

    def up(self, *, stream: bool = False) -> None:
        self._check_definition()
        ensure_network(SHARED_NETWORK)
        self.compose.up(stream=stream)

    def stop(self, *, stream: bool = False) -> None:
        self.compose.stop(stream=stream)

    def down(self, *, stream: bool = False) -> None:
        """
        Remove the cluster, including the databases of all products.
        """
        self.compose.down(volumes=True, stream=stream)

    # Queries

    @contextmanager
    def connect(self) -> Iterator[psycopg.Connection]:
        """
        Connect to the maintenance database as the ``postgres`` superuser.

        In autocommit mode: ``CREATE``/``DROP DATABASE`` can't run in a transaction.
        """
        with psycopg.connect(
            host="127.0.0.1",
            port=POSTGRES_PORT,
            user="postgres",
            dbname="postgres",
            autocommit=True,
            connect_timeout=5,
        ) as connection:
            yield connection

    def database_names(self) -> list[str]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT datname FROM pg_database WHERE NOT datistemplate "
                "AND datname <> 'postgres' ORDER BY datname"
            ).fetchall()
        return [name for (name,) in rows]

    def ensure_database(self, name: str) -> None:
        """
        Create the (empty) database, if it doesn't exist yet.

        It's created from ``template1``, which has the extensions of
        ``docker/postgres/init.sql``.
        """
        with self.connect() as connection:
            exists = connection.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s", [name]
            ).fetchone()
            if not exists:
                logger.debug("Creating database %s", name)
                connection.execute(
                    sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name))
                )

    def drop_database(self, name: str) -> None:
        """
        Drop the database, disconnecting any clients.
        """
        with self.connect() as connection:
            connection.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(
                    sql.Identifier(name)
                )
            )

    def drop_databases(self, name: str) -> None:
        """
        Drop the database and its templates.
        """
        for db in [name, *(f"{name}_{suffix}" for suffix in TEMPLATE_SUFFIXES)]:
            logger.debug("Dropping database %s", db)
            self.drop_database(db)

    def fingerprint(self, name: str) -> str | None:
        """
        The fingerprint a snapshot is tagged with, ``None`` if it doesn't exist.
        """
        with self.connect() as connection:
            row = connection.execute(
                "SELECT shobj_description(oid, 'pg_database') FROM pg_database "
                "WHERE datname = %s",
                [name],
            ).fetchone()
        return row[0] if row else None

    def snapshot(self, name: str, *, as_template: str, fingerprint: str) -> None:
        """
        Copy the database to a template database tagged with the fingerprint.
        """
        db, template = sql.Identifier(name), sql.Identifier(as_template)
        start = time.monotonic()
        with self.connect() as connection:
            # keep the web service out while copying
            connection.execute(
                sql.SQL("ALTER DATABASE {} ALLOW_CONNECTIONS false").format(db)
            )
            try:
                connection.execute(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = %s AND pid <> pg_backend_pid()",
                    [name],
                )
                connection.execute(
                    sql.SQL("DROP DATABASE IF EXISTS {}").format(template)
                )
                connection.execute(
                    sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(template, db)
                )
                connection.execute(
                    sql.SQL("COMMENT ON DATABASE {} IS {}").format(
                        template, sql.Literal(fingerprint)
                    )
                )
            finally:
                connection.execute(
                    sql.SQL("ALTER DATABASE {} ALLOW_CONNECTIONS true").format(db)
                )
        logger.info(
            "Snapshotted %s as %s in %.2fs", name, as_template, time.monotonic() - start
        )

    def restore(self, name: str, *, from_template: str) -> None:
        """
        Re-create the database from the template database.
        """
        start = time.monotonic()
        self.drop_database(name)
        with self.connect() as connection:
            connection.execute(
                sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(
                    sql.Identifier(name), sql.Identifier(from_template)
                )
            )
        logger.debug(
            "Restored %s from %s in %.2fs",
            name,
            from_template,
            time.monotonic() - start,
        )

    # Status

    def _check_definition(self) -> None:
        """
        Catch drift between ``POSTGRES_PORT`` and the compose file.
        """
        db = self.compose.config().services["db"]
        if not any(port.published == str(POSTGRES_PORT) for port in db.ports):
            raise ValueError(
                f"{self.compose.compose_file} does not publish the db service on "
                f"port {POSTGRES_PORT}."
            )

    def status(self) -> dict[str, object]:
        db = next((c for c in self.compose.ps() if c.service == "db"), None)
        info: dict[str, object] = {
            "image": self.compose.config().services["db"].image,
            "address": f"127.0.0.1:{POSTGRES_PORT}",
            "db": f"{db.state} ({db.health or '-'})" if db else "absent",
        }
        if db and db.state == "running":
            info["databases"] = ", ".join(self.database_names()) or "-"
        return info
