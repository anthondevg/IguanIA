import unittest
from contextlib import nullcontext
from unittest.mock import Mock, patch

import psycopg

from backend.busqueda.hibrida import Buscador, fusionar
from tests.test_rules import PRODUCTS


class PruebasBusqueda(unittest.TestCase):
    def test_voto_doble_y_tope(self):
        resultado = fusionar(["A", "B", "C", "D"], ["E", "B", "F", "G"])
        self.assertEqual(resultado[0], "B")
        self.assertEqual(len(set(resultado)), 5)

    def test_sku_exacto_sin_consumir_embeddings(self):
        generar = Mock()
        buscador = Buscador(PRODUCTS, generar=generar)
        self.assertEqual(buscador.buscar("pv12", "pv12", None, list, None), ["PV12"])
        self.assertEqual(buscador.buscar("pv12", "pv12 3/4", None, list, None), [])
        self.assertEqual(
            buscador.buscar("pega", "pega", None, lambda: ["PV12"], "pega"), ["PV12"]
        )
        generar.assert_not_called()

    def test_fallo_reutiliza_busqueda_local(self):
        generar = Mock(side_effect=psycopg.OperationalError())
        buscador = Buscador(PRODUCTS, generar=generar)
        with self.assertLogs("backend.busqueda.hibrida", level="WARNING"):
            for _ in range(2):
                self.assertEqual(
                    buscador.buscar("tubo", "tubo", None, lambda: ["PV12"], None),
                    ["PV12"],
                )
        generar.assert_called_once()
        self.assertEqual(buscador.trazas[-1].modo, "local")

    def test_filtros_antes_de_fusionar(self):
        buscador = Buscador(PRODUCTS, generar=lambda _: ["vector"])
        filas = [("PV12", "nombre antiguo"), ("INVENTADO", "Tubo PVC ½")]
        vecinos = [(p["sku"], p["name"], 0.9) for p in PRODUCTS]
        with (
            patch("backend.busqueda.hibrida.connection", return_value=nullcontext()),
            patch("backend.busqueda.hibrida.rankings", return_value=(filas, vecinos)),
        ):
            self.assertEqual(
                buscador.buscar("tubo", "tubo de media", None, list, None), ["PV12"]
            )
            self.assertEqual(buscador.trazas[0].lexicos, [])

    def test_pegamento_sin_preposicion(self):
        productos = [
            {"sku": "AD01", "name": "Adhesivo PVC"},
            {"sku": "PV12", "name": "Tubo PVC"},
        ]
        buscador = Buscador(productos, generar=lambda _: ["vector"])
        filas = [("PV12", "Tubo PVC"), ("AD01", "Adhesivo PVC")]
        with (
            patch("backend.busqueda.hibrida.connection", return_value=nullcontext()),
            patch("backend.busqueda.hibrida.rankings", return_value=(filas, [])),
        ):
            resultado = buscador.buscar(
                "pegamento tubos de plastico",
                "algo para pegar tubos de plastico",
                None,
                list,
                None,
            )
            self.assertEqual(resultado, ["AD01"])
