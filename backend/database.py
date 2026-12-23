"""Conexiones de FastAPI al esquema privado de IguanIA."""

import os
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg import sql
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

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
    archivo = ROOT / "work" / "neon.dsn"
    if not dsn and archivo.exists():
        dsn = archivo.read_text(encoding="utf8").strip()
    if dsn:
        if (
            os.getenv("IGUANIA_NEON_WSS") == "1"
            or (ROOT / "work" / "neon.wss").exists()
        ):
            from backend.neon import conectar_websocket

            return conectar_websocket(dsn)
        return psycopg.connect(
            dsn, connect_timeout=10, sslmode="require", prepare_threshold=None
        )
    raise RuntimeError("Configura IGUANIA_PG_DSN o work/neon.dsn. Consulta README.md.")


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
                "Falta el esquema de IguanIA. Ejecuta alembic upgrade head."
            )
        yield conn


def crear_motor():
    return create_engine(
        "postgresql+psycopg://",
        creator=abrir,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        hide_parameters=True,
    )


motor = crear_motor()


@contextmanager
def connection():
    """Una sesión ORM por transacción. Al salir confirma o revierte los cambios."""
    with Session(motor) as session, session.begin():
        conn = session.connection()
        esquema = conn.dialect.identifier_preparer.quote(SCHEMA)
        conn.exec_driver_sql(f"SET LOCAL search_path = {esquema}, extensions, public")
        if conn.exec_driver_sql("SELECT current_schema()").scalar_one() != SCHEMA:
            raise RuntimeError(
                "Falta el esquema de IguanIA. Ejecuta alembic upgrade head."
            )
        yield session


def initialize():
    with connection() as session:
        session.connection().exec_driver_sql("SELECT 1 FROM products LIMIT 0")
