import os
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager

db_path = os.getenv("IGUANIA_DB", "iguania.sqlite")
INITIAL_PRODUCTS = [
    ("CE42", "Cemento gris Portland 42,5 kg", 900),
    ("CA12", "Cabilla ½″ · 12 m", 800),
    ("PV12", "Tubo PVC ½″ · 3 m", 600),
    ("PV34", "Tubo PVC ¾″ · 3 m", 800),
    ("PB01", "Pintura blanca mate · galón", 1800),
    ("AD01", "Adhesivo PVC 118 ml", 450),
    ("CO12", "Codo PVC ½″ · 90°", 75),
    ("CO34", "Codo PVC ¾″ · 90°", 105),
    ("BR02", "Brocha 2″", 325),
    ("RO01", "Rodillo de pintura", 700),
]


@contextmanager
def connection(*, write: bool = False) -> Iterator[sqlite3.Connection]:
    """Una conexión por operación. El bloque confirma los cambios o los revierte si hay un error."""
    with closing(sqlite3.connect(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        with conn:
            if write:
                conn.execute("BEGIN IMMEDIATE")
            yield conn


def initialize() -> None:
    with connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS products(sku TEXT PRIMARY KEY,name TEXT,cents INTEGER);
        CREATE TABLE IF NOT EXISTS aliases(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phrase TEXT NOT NULL UNIQUE,
            sku TEXT NOT NULL,
            product_name TEXT NOT NULL,
            approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1))
        );
        CREATE TABLE IF NOT EXISTS quotes(id INTEGER PRIMARY KEY,customer TEXT,created TEXT,items TEXT,total INTEGER);
        """)
        conn.executemany(
            "INSERT OR IGNORE INTO products VALUES(?,?,?)", INITIAL_PRODUCTS
        )
