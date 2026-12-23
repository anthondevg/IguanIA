"""Conexiones de FastAPI al esquema privado de IguanIA."""

import os
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "iguania"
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


def abrir():
    dsn = os.getenv("IGUANIA_PG_DSN")
    archivo = ROOT / "work" / "supabase.dsn"
    if not dsn and archivo.exists():
        dsn = archivo.read_text(encoding="utf8").strip()
    if dsn:
        return psycopg.connect(
            dsn, connect_timeout=10, sslmode="require", prepare_threshold=None
        )
    raise RuntimeError(
        "Configura IGUANIA_PG_DSN o work/supabase.dsn. Consulta README.md."
    )


@contextmanager
def conectar():
    with abrir() as conn:
        conn.execute(
            sql.SQL("SET LOCAL search_path = {}, extensions, public").format(
                sql.Identifier(SCHEMA)
            )
        )
        if conn.execute("SELECT current_schema()").fetchone()[0] != SCHEMA:
            raise RuntimeError(
                "Falta el esquema de IguanIA. Aplica la migración de Supabase."
            )
        yield conn


@contextmanager
def connection():
    with conectar() as conn:
        conn.row_factory = dict_row
        yield conn


def initialize():
    with conectar() as conn:
        conn.execute("SELECT 1 FROM products LIMIT 0")
