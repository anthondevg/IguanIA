"""Cada ejecución usa un esquema único de PostgreSQL local, nunca la nube."""

from contextlib import contextmanager
from unittest.mock import patch
from uuid import uuid4

from alembic import command
from alembic.config import Config
from psycopg import sql

from backend import database
from backend.busqueda.postgres import conectar_local


@contextmanager
def base_temporal(*, demo=True):
    esquema = "test_" + uuid4().hex
    with (
        patch.object(database, "abrir", conectar_local),
        patch.object(database, "SCHEMA", esquema),
    ):
        motor = database.crear_motor()
        try:
            with patch.object(database, "motor", motor):
                command.upgrade(Config(str(database.ROOT / "alembic.ini")), "head")
                if demo:
                    with database.conectar() as conn, conn.cursor() as cur:
                        cur.executemany(
                            "INSERT INTO products VALUES(%s,%s,%s)",
                            database.INITIAL_PRODUCTS,
                        )
                yield
        finally:
            motor.dispose()
            with conectar_local() as conn:
                conn.execute(
                    sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(
                        sql.Identifier(esquema)
                    )
                )
