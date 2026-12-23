import os
import subprocess
from collections import deque
from threading import Lock
from time import monotonic

import psycopg
from fastapi import APIRouter, HTTPException
from openai import OpenAIError
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from backend.busqueda.indice import sincronizar, vectores
from backend.catalog import aliases, repository
from backend.catalog.models import RequestText

from .agente import ResultadoAgente, consultar_catalogo
from .extraction import ProviderUnavailable, extract
from .modelos import SugerenciaCatalogo
from .service import interpret

router = APIRouter(prefix="/api/ai", tags=["Iggy"])
calls: deque[float] = deque()
lock = Lock()


def check_limit():
    # Límite de la tienda local, por proceso. Las pruebas sin red inyectan un extractor.
    with lock:
        now = monotonic()
        while calls and calls[0] <= now - 3600:
            calls.popleft()
        if len(calls) >= int(os.getenv("IGUANIA_AI_PER_HOUR", "30")):
            raise HTTPException(
                429, "Límite de IA por hora alcanzado. Puedes usar el modo local."
            )
        calls.append(now)


@router.post("/interpret")
def interpret_order(body: RequestText) -> list[SugerenciaCatalogo]:
    if not body.text.strip():
        raise HTTPException(422, "Escribe un pedido.")
    check_limit()
    try:
        return interpret(
            body.text, extract, repository.list_products(), aliases.active_aliases()
        )
    except ProviderUnavailable as error:
        raise HTTPException(
            503, f"{error} Tu pedido sigue disponible para el modo local."
        ) from error


@router.post("/consultar")
def consultar(body: RequestText) -> ResultadoAgente:
    if not body.text.strip():
        raise HTTPException(422, "Escribe un pedido.")
    try:
        return consultar_catalogo(
            body.text, repository.list_products(), aliases.active_aliases(), check_limit
        )
    except ProviderUnavailable as error:
        raise HTTPException(503, f"{error} Puedes usar las reglas locales.") from error


class ConfirmacionIndice(BaseModel):
    confirmar: bool


sincronizando = Lock()


@router.post("/indexar")
def indexar(body: ConfirmacionIndice):
    if not body.confirmar:
        raise HTTPException(422, "Confirma el envío de nombres a OpenAI.")
    if not os.getenv("OPENAI_API_KEY"):
        raise HTTPException(503, "Configura la clave de OpenAI antes de indexar.")
    if not sincronizando.acquire(blocking=False):
        raise HTTPException(409, "La actualización del índice ya está en curso.")

    def generar_lote(textos):
        check_limit()
        return vectores(textos)

    try:
        productos = repository.list_products()
        return {
            "actualizados": sincronizar(productos, generar_lote),
            "total": len(productos),
        }
    except (
        psycopg.Error,
        SQLAlchemyError,
        OpenAIError,
        ImportError,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        raise HTTPException(
            503,
            "No se completó el índice. Revisa PostgreSQL, pgvector y la conexión a OpenAI.",
        ) from error
    finally:
        sincronizando.release()
