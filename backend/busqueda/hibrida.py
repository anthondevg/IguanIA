"""Combina dos rankings independientes y respeta las restricciones del catálogo."""

import logging
import os
import re
import subprocess
from dataclasses import dataclass

import psycopg
from openai import OpenAIError
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from backend.catalog.parser import compatible_size
from backend.catalog.text import normalize
from backend.database import connection
from backend.tablas import Documento

from .indice import VERSION, vectores

logger = logging.getLogger(__name__)
MIN_SIMILITUD = 0.42


@dataclass
class Resultado:
    opciones: list[str]
    modo: str
    lexicos: list[str]
    semanticos: list[str]


def fusionar(lexicos: list[str], semanticos: list[str]) -> list[str]:
    """Reciprocal Rank Fusion. Cada lista vota según la posición, empezando en 1."""
    puntos = {}
    for lista in (lexicos, semanticos):
        for posicion, sku in enumerate(lista, 1):
            puntos[sku] = puntos.get(sku, 0) + 1 / (60 + posicion)
    return sorted(puntos, key=lambda sku: -puntos[sku])[:5]


def rankings(conn, texto: str, vector: list[float], *, exacta: bool):
    palabras = list(dict.fromkeys(re.findall("[a-z]{3,}", normalize(texto))))
    consulta = " | ".join(palabras)
    doc = Documento
    lexicos = []
    if consulta:
        terminos = func.to_tsquery("spanish", consulta)
        puntuacion = func.ts_rank_cd(doc.palabras, terminos)
        por_palabras = (
            select(doc.sku, doc.nombre)
            .where(doc.version == VERSION, doc.palabras.bool_op("@@")(terminos))
            .order_by(puntuacion.desc(), doc.sku)
            .limit(30)
        )
        lexicos = conn.execute(por_palabras).all()

    if not exacta:
        # Explorar más vecinos en HNSW antes de recortar a los 30 candidatos.
        conn.connection().exec_driver_sql("SET LOCAL hnsw.ef_search = 160")
    distancia = doc.embedding.cosine_distance(vector)
    # Sumar cero impide usar el índice aproximado al comparar todo el catálogo.
    orden = distancia + 0 if exacta else distancia
    por_significado = (
        select(doc.sku, doc.nombre, (1 - distancia).label("similitud"))
        .where(doc.version == VERSION)
        .order_by(orden)
        .limit(30)
    )
    return lexicos, conn.execute(por_significado).all()


class Buscador:
    def __init__(self, productos, limitar=lambda: None, generar=vectores):
        self.nombres = {p["sku"]: p["name"] for p in productos}
        self.limitar = limitar
        self.generar = generar
        self.trazas = []
        self.disponible = True

    def buscar(self, consulta, evidencia, uso, locales, alias):
        tokens = dict.fromkeys(evidencia.split() + consulta.split())
        exactos = [sku.upper() for sku in tokens if sku.upper() in self.nombres]
        if exactos or alias:
            validos = (
                [
                    sku
                    for sku in exactos
                    if compatible_size(consulta, self.nombres[sku])
                    and compatible_size(evidencia, self.nombres[sku])
                ]
                if exactos
                else locales()
            )
            resultado = Resultado(validos, "alias" if alias else "sku", validos, [])
        elif not self.disponible:
            resultado = self.local(locales)
        else:
            try:
                resultado = self.recuperar(consulta, evidencia, uso)
            except (
                psycopg.Error,
                SQLAlchemyError,
                OpenAIError,
                OSError,
                subprocess.SubprocessError,
                ImportError,
            ):
                logger.warning(
                    "Índice o embeddings no disponibles. Se usa el catálogo local."
                )
                self.disponible = False
                resultado = self.local(locales)
        self.trazas.append(resultado)
        return resultado.opciones

    @staticmethod
    def local(locales):
        opciones = locales()
        return Resultado(opciones, "local", opciones, [])

    def recuperar(self, consulta, evidencia, uso):
        texto = " ".join(filter(None, [consulta, uso]))
        self.limitar()
        vector = self.generar([texto])[0]
        with connection() as conn:
            filas, vecinos = rankings(
                conn, texto, vector, exacta=len(self.nombres) <= 1000
            )

        def vigente(sku, nombre):
            return (
                self.nombres.get(sku) == nombre
                and compatible_size(consulta, nombre)
                and compatible_size(evidencia, nombre)
            )

        # Evita que una coincidencia solo por material (p. ej. PVC) oculte la categoría solicitada.
        categorias = {
            "tubo",
            "codo",
            "cabilla",
            "cemento",
            "pintura",
            "rodillo",
            "brocha",
            "adhesivo",
        }
        # En "pegamento para tubos", tubo describe el uso y no el objeto solicitado.
        objeto = consulta.partition(" para ")[0]
        solicitadas = {t.rstrip("s") for t in objeto.split()} & categorias
        # El LLM a veces omite "para" en "pegamento para tubos".
        # En esa frase el tubo es el destino del adhesivo.
        if {"adhesivo", "pegamento", "cola"} & set(objeto.split()):
            solicitadas = {"adhesivo", "pegamento", "cola"}

        def relevante(sku, nombre):
            tokens = {t.rstrip("s") for t in normalize(nombre).split()}
            return vigente(sku, nombre) and (
                not solicitadas or bool(solicitadas & tokens)
            )

        lexicos = [sku for sku, nombre in filas if relevante(sku, nombre)]
        semanticos = [
            sku
            for sku, nombre, sim in vecinos
            if sim >= MIN_SIMILITUD and relevante(sku, nombre)
        ]
        return Resultado(
            fusionar(lexicos, semanticos), "hibrida", lexicos[:5], semanticos[:5]
        )


def habilitado():
    return os.getenv("IGUANIA_HIBRIDA", "1") == "1"
