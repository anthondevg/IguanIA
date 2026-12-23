"""Combina dos rankings independientes y respeta las restricciones del catálogo."""

import logging
import os
import re
import subprocess
from dataclasses import dataclass

import psycopg
from openai import OpenAIError

from backend.catalog.parser import compatible_size
from backend.catalog.text import normalize

from .indice import VERSION, vectores
from .postgres import DATOS, conectar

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


def rankings(conn, texto: str, vector: str, *, exacta: bool):
    palabras = list(dict.fromkeys(re.findall("[a-z]{3,}", normalize(texto))))
    consulta = " | ".join(palabras)
    lexicos = (
        conn.execute(
            """
        WITH q AS (SELECT to_tsquery('spanish', %s) AS terminos)
        SELECT sku,nombre FROM iguania_productos,q
        WHERE version=%s AND palabras @@ q.terminos
        ORDER BY ts_rank_cd(palabras,q.terminos) DESC,sku LIMIT 30
    """,
            (consulta, VERSION),
        ).fetchall()
        if consulta
        else []
    )
    # Sumar cero impide que PostgreSQL use el índice aproximado para este orden.
    orden = "(embedding <=> %s::vector) + 0" if exacta else "embedding <=> %s::vector"
    semanticos = conn.execute(
        f"""
        SELECT sku,nombre,1-(embedding <=> %s::vector) AS similitud
        FROM iguania_productos WHERE version=%s
        ORDER BY {orden} LIMIT 30
    """,
        (vector, VERSION, vector),
    ).fetchall()
    return lexicos, semanticos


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
        with conectar() as conn:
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
    return os.getenv("IGUANIA_HIBRIDA", "1") == "1" and bool(
        os.getenv("IGUANIA_PG_DSN") or (DATOS / "PG_VERSION").exists()
    )
