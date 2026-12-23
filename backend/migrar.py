"""Copia única de SQLite y el índice anterior a un esquema de IguanIA vacío."""

import argparse
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from psycopg.types.json import Jsonb

from backend.busqueda.postgres import DATOS, conectar_local
from backend.database import ROOT, conectar

MIGRACION = ROOT / "supabase/migrations/20261223182452_iguania.sql"


def leer(origen):
    with closing(
        sqlite3.connect(origen.resolve().as_uri() + "?mode=ro", uri=True)
    ) as db:
        db.execute("BEGIN")
        productos = db.execute(
            "SELECT sku,name,cents FROM products ORDER BY sku"
        ).fetchall()
        aliases = db.execute(
            "SELECT id,phrase,sku,product_name,approved FROM aliases ORDER BY id"
        ).fetchall()
        presupuestos = db.execute(
            "SELECT id,customer,created,items,total FROM quotes ORDER BY id"
        ).fetchall()
    nombres = {sku: nombre for sku, nombre, _ in productos}
    vectores = []
    if (DATOS / "PG_VERSION").exists():
        with conectar_local() as anterior:
            if anterior.execute(
                "SELECT to_regclass('public.iguania_productos')"
            ).fetchone()[0]:
                filas = anterior.execute(
                    "SELECT sku,nombre,version,palabras::text,embedding::text FROM public.iguania_productos ORDER BY sku"
                )
                vectores = [f for f in filas if nombres.get(f[0]) == f[1]]
    return (
        productos,
        aliases,
        [(i, c, d, json.loads(items), t) for i, c, d, items, t in presupuestos],
        vectores,
    )


def copiar(origen):
    productos, aliases, presupuestos, vectores = leer(origen)
    with conectar() as db, db.cursor() as cur:
        db.execute(
            "LOCK TABLE products, aliases, quotes, iguania_productos IN ACCESS EXCLUSIVE MODE"
        )
        if db.execute(
            "SELECT EXISTS(SELECT FROM products UNION ALL SELECT FROM quotes UNION ALL SELECT FROM aliases)"
        ).fetchone()[0]:
            raise RuntimeError(
                "El destino ya contiene datos. Se cancela sin sobrescribirlos."
            )
        cur.executemany("INSERT INTO products VALUES(%s,%s,%s)", productos)
        cur.executemany("INSERT INTO aliases VALUES(%s,%s,%s,%s,%s)", aliases)
        cur.executemany(
            "INSERT INTO quotes VALUES(%s,%s,%s,%s,%s)",
            [(i, c, d, Jsonb(items), t) for i, c, d, items, t in presupuestos],
        )
        cur.executemany(
            "INSERT INTO iguania_productos VALUES(%s,%s,%s,%s::tsvector,%s::vector)",
            vectores,
        )
        for tabla, filas in [("aliases", aliases), ("quotes", presupuestos)]:
            if filas:
                db.execute(
                    "SELECT setval(pg_get_serial_sequence(%s,'id'),%s)",
                    (tabla, filas[-1][0]),
                )
        for consulta, esperado in [
            ("SELECT * FROM products ORDER BY sku", productos),
            ("SELECT * FROM aliases ORDER BY id", aliases),
            ("SELECT * FROM quotes ORDER BY id", presupuestos),
            (
                "SELECT sku,nombre,version,palabras::text,embedding::text FROM iguania_productos ORDER BY sku",
                vectores,
            ),
        ]:
            if db.execute(consulta).fetchall() != esperado:
                raise RuntimeError("La copia no coincide con el origen. Revirtiendo.")
    print(
        f"Verificados {len(productos)} productos, {len(aliases)} alias, {len(presupuestos)} presupuestos y {len(vectores)} vectores."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--origen",
        type=Path,
        default=Path(os.getenv("IGUANIA_DB", ROOT / "iguania.sqlite")),
    )
    copiar(parser.parse_args().origen)
