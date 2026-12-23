"""Ejercita GIN y HNSW en una tabla temporal, sin enviar datos a OpenAI."""

import json

from backend.busqueda.hibrida import rankings
from backend.busqueda.indice import DIMENSIONES, VERSION
from backend.database import connection
from tests.postgres import base_temporal


def ejecutar():
    with base_temporal(), connection() as session:
        conn = session.connection().connection.driver_connection
        conn.execute(
            f"CREATE TEMP TABLE iguania_productos (sku text,nombre text,version text,palabras tsvector,embedding vector({DIMENSIONES})) ON COMMIT DROP"
        )
        vector = json.dumps([1] + [0] * (DIMENSIONES - 1))
        conn.execute(
            """
        INSERT INTO iguania_productos
        SELECT i::text, 'Cemento', %s,to_tsvector('spanish','cemento'),
          CASE WHEN i=1 THEN %s::vector ELSE (ARRAY[0::real,1::real] || array_fill(0::real,ARRAY[1534]))::vector END
        FROM generate_series(1,1000) i""",
            (VERSION, vector),
        )
        conn.execute("CREATE INDEX ON iguania_productos USING gin(palabras)")
        conn.execute(
            "CREATE INDEX ON iguania_productos USING hnsw(embedding vector_cosine_ops)"
        )
        conn.execute("ANALYZE iguania_productos")
        conn.execute("SET LOCAL enable_seqscan=off")
        lexico, vecinos = rankings(session, "cemento", json.loads(vector), exacta=True)
        assert lexico and vecinos[0][0] == "1" and vecinos[0][2] > 0.99
        # Ejercitar HNSW con vecinos distintos, en lugar de 999 duplicados.
        conn.execute("DROP INDEX pg_temp.iguania_productos_embedding_idx")
        conn.execute("""
            UPDATE iguania_productos SET embedding =
              (ARRAY[1::real,((sku::int-1)/1000.0)::real] || array_fill(0::real,ARRAY[1534]))::vector
        """)
        conn.execute(
            "CREATE INDEX ON iguania_productos USING hnsw(embedding vector_cosine_ops)"
        )
        _, vecinos = rankings(session, "cemento", json.loads(vector), exacta=False)
        assert vecinos and vecinos[0][2] >= 0.999  # HNSW es aproximado.
        print(
            "PostgreSQL + pgvector: recuperación correcta sobre 1000 filas sintéticas."
        )


if __name__ == "__main__":
    ejecutar()
