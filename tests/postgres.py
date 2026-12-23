"""Cada ejecución usa un esquema único de PostgreSQL local, nunca la nube."""

import re
from contextlib import contextmanager
from unittest.mock import patch
from uuid import uuid4

from psycopg import sql

from backend import database
from backend.busqueda.postgres import conectar_local
from backend.migrar import MIGRACION


@contextmanager
def base_temporal(*, demo=True):
    esquema = "test_" + uuid4().hex
    ddl = re.sub(r"\biguania\b", esquema, MIGRACION.read_text(encoding="utf8"))
    with conectar_local() as conn:
        conn.execute(ddl)
        if demo:
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO products VALUES(%s,%s,%s)", database.INITIAL_PRODUCTS
                )
    try:
        with (
            patch.object(database, "abrir", conectar_local),
            patch.object(database, "SCHEMA", esquema),
        ):
            yield
    finally:
        with conectar_local() as conn:
            conn.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(esquema))
            )
