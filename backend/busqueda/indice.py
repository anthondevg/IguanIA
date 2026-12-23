"""Índice derivado del catálogo. No contiene precios ni datos de clientes."""

from openai import OpenAI
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from backend.catalog.text import normalize
from backend.database import connection
from backend.tablas import Documento

MODELO = "text-embedding-3-small"
DIMENSIONES = 1536
VERSION = f"{MODELO}:{DIMENSIONES}:v3"


# Vocabulario de búsqueda. No añade usos certificados ni cambia los nombres comerciales.
def documento(nombre: str) -> str:
    palabras = normalize(nombre).split()
    if "adhesivo" in palabras:
        return nombre + " pegamento cola para pegar y unir materiales"
    return nombre


def vectores(textos: list[str]) -> list[list[float]]:
    with OpenAI(timeout=12, max_retries=0) as cliente:
        datos = cliente.embeddings.create(
            model=MODELO, input=textos, dimensions=DIMENSIONES
        ).data
    return [item.embedding for item in sorted(datos, key=lambda d: d.index)]


def sincronizar(productos: list[dict], generar=vectores) -> int:
    actuales = {p["sku"]: p["name"] for p in productos}
    with connection() as session:
        consulta = select(Documento.sku, Documento.nombre).where(
            Documento.version == VERSION
        )
        previos = dict(session.execute(consulta).all())
    cambios = [
        (sku, nombre) for sku, nombre in actuales.items() if previos.get(sku) != nombre
    ]
    for inicio in range(0, len(cambios), 100):
        lote = cambios[inicio : inicio + 100]
        embeddings = generar([documento(nombre) for _, nombre in lote])
        filas = [
            {
                "sku": sku,
                "nombre": nombre,
                "version": VERSION,
                "palabras": func.to_tsvector("spanish", normalize(documento(nombre))),
                "embedding": vector,
            }
            for (sku, nombre), vector in zip(lote, embeddings, strict=True)
        ]
        nuevo = insert(Documento).values(filas)
        actualizar = nuevo.on_conflict_do_update(
            index_elements=[Documento.sku],
            set_={
                campo: nuevo.excluded[campo]
                for campo in ("nombre", "version", "palabras", "embedding")
            },
        )
        with connection() as session:
            session.execute(actualizar)
    return len(cambios)


if __name__ == "__main__":
    from backend.catalog.repository import list_products
    from backend.database import initialize

    initialize()
    productos = list_products()
    print(
        f"{sincronizar(productos)} vectores actualizados · {len(productos)} productos."
    )
