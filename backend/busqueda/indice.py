"""Índice derivado del catálogo. No contiene precios ni datos de clientes."""

import json

from openai import OpenAI

from backend.catalog.text import normalize

from .postgres import conectar

MODELO = "text-embedding-3-small"
DIMENSIONES = 1536
VERSION = f"{MODELO}:{DIMENSIONES}:v3"


# Vocabulario de búsqueda. No añade usos certificados ni cambia los nombres comerciales.
def documento(nombre: str) -> str:
    palabras = normalize(nombre).split()
    if "adhesivo" in palabras:
        return nombre + " pegamento cola para pegar y unir materiales"
    return nombre


def vectores(textos: list[str]) -> list[str]:
    with OpenAI(timeout=12, max_retries=0) as cliente:
        datos = cliente.embeddings.create(
            model=MODELO, input=textos, dimensions=DIMENSIONES
        ).data
    return [json.dumps(item.embedding) for item in sorted(datos, key=lambda d: d.index)]


def crear_indice(conn):
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    conn.execute(f"""
    CREATE TABLE IF NOT EXISTS iguania_productos (
        sku text PRIMARY KEY,
        nombre text NOT NULL,
        version text NOT NULL,
        palabras tsvector NOT NULL,
        embedding vector({DIMENSIONES}) NOT NULL
    )""")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS iguania_texto ON iguania_productos USING gin(palabras)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS iguania_vector ON iguania_productos USING hnsw(embedding vector_cosine_ops)"
    )


def sincronizar(productos: list[dict], generar=vectores) -> int:
    actuales = {p["sku"]: p["name"] for p in productos}
    with conectar() as conn:
        crear_indice(conn)
        previos = dict(
            conn.execute(
                "SELECT sku,nombre FROM iguania_productos WHERE version=%s", (VERSION,)
            )
        )
    cambios = [
        (sku, nombre) for sku, nombre in actuales.items() if previos.get(sku) != nombre
    ]
    for inicio in range(0, len(cambios), 100):
        lote = cambios[inicio : inicio + 100]
        embeddings = generar([documento(nombre) for _, nombre in lote])
        filas = [
            (sku, nombre, VERSION, normalize(documento(nombre)), vector)
            for (sku, nombre), vector in zip(lote, embeddings, strict=True)
        ]
        with conectar() as conn, conn.cursor() as cursor:
            cursor.executemany(
                """
            INSERT INTO iguania_productos(sku,nombre,version,palabras,embedding)
            VALUES (%s,%s,%s,to_tsvector('spanish',%s),%s::vector)
            ON CONFLICT(sku) DO UPDATE SET nombre=excluded.nombre, version=excluded.version,
              palabras=excluded.palabras,embedding=excluded.embedding""",
                filas,
            )
    with conectar() as conn:
        conn.execute(
            "DELETE FROM iguania_productos WHERE NOT (sku=ANY(%s::text[]))",
            (list(actuales),),
        )
        conn.execute("ANALYZE iguania_productos")
    return len(cambios)


if __name__ == "__main__":
    from backend.catalog.repository import list_products
    from backend.database import initialize

    initialize()
    productos = list_products()
    print(
        f"{sincronizar(productos)} vectores actualizados · {len(productos)} productos."
    )
