"""Ensayo con SQLite de prueba y un esquema de PostgreSQL desechable."""

import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from backend.database import conectar
from backend.migrar import copiar
from tests.postgres import base_temporal


def probar():
    with TemporaryDirectory() as carpeta, base_temporal(demo=False):
        ruta = Path(carpeta) / "catalogo.sqlite"
        with closing(sqlite3.connect(ruta)) as db:
            db.executescript("""
                CREATE TABLE products(sku,name,cents);
                CREATE TABLE aliases(id,phrase,sku,product_name,approved);
                CREATE TABLE quotes(id,customer,created,items,total);
                INSERT INTO products VALUES('TEST','Cable',110);
                INSERT INTO aliases VALUES(4,'cablecito','TEST','Cable',1);
                INSERT INTO quotes VALUES(8,'Demo','2026-01-01','[{"sku":"TEST","qty":1,"name":"Cable","cents":100}]',100);
            """)
        with patch("backend.migrar.DATOS", Path(carpeta)):
            copiar(ruta)
            try:
                copiar(ruta)
            except RuntimeError as error:
                assert "ya contiene datos" in str(error)
            else:
                raise AssertionError("Se permitió una segunda importación")
        with conectar() as conn:
            assert (
                conn.execute("SELECT items FROM quotes").fetchone()[0][0]["cents"]
                == 100
            )
            assert (
                conn.execute(
                    "SELECT nextval(pg_get_serial_sequence('quotes','id'))"
                ).fetchone()[0]
                == 9
            )
            assert (
                conn.execute(
                    "SELECT nextval(pg_get_serial_sequence('aliases','id'))"
                ).fetchone()[0]
                == 5
            )


if __name__ == "__main__":
    probar()
