import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from backend.ai.agente import RespuestaModelo, Seleccion, ejecutar_bucle
from backend.ai.modelos import MaterialExtraido, PedidoExtraido
from backend.errors import BusinessError
from tests.test_rules import PRODUCTS

TEXTO = "dos tubos PVC"


def llamada(producto="tubo PVC", nombre="buscar_productos", diametro=None):
    material = MaterialExtraido(
        fragmento=TEXTO,
        producto=producto,
        cantidad=2,
        unidad=None,
        diametro=diametro,
        uso=None,
    )
    evento = SimpleNamespace(
        type="function_call",
        name=nombre,
        arguments=PedidoExtraido(materiales=[material]).model_dump_json(),
        call_id="id_consulta",
    )
    return SimpleNamespace(status="completed", output=[evento])


def fin(*codigos):
    seleccion = Seleccion(fragmento=TEXTO, referencias=list(codigos))
    return SimpleNamespace(
        status="completed",
        output=[],
        output_parsed=RespuestaModelo(selecciones=[seleccion]),
    )


def simular(texto, productos, aliases, limitar):
    modelo = Mock(side_effect=[llamada(), fin("PV12")])
    return ejecutar_bucle(texto, productos, aliases, modelo, limitar)


class PruebasAgente(unittest.TestCase):
    def test_devolver_resultados_sin_precios(self):
        modelo = Mock(side_effect=[llamada(), fin("PV34")])
        limitar = Mock()
        respuesta = ejecutar_bucle(TEXTO, PRODUCTS, {}, modelo, limitar)
        self.assertEqual(limitar.call_count, 2)
        salida = modelo.call_args.kwargs["input"][-1]
        self.assertEqual(salida["call_id"], "id_consulta")
        self.assertEqual(salida["type"], "function_call_output")
        candidatos = json.loads(salida["output"])[0]["candidatos"]
        self.assertEqual([set(c) for c in candidatos], [{"nombre", "sku"}] * 2)
        self.assertEqual(respuesta.materiales[0].opciones, ["PV34", "PV12"])

    def test_reformula_sin_resultados(self):
        modelo = Mock(side_effect=[llamada("cañería"), llamada(), fin("PV12")])
        resultado = ejecutar_bucle(TEXTO, PRODUCTS, {}, modelo, lambda: None)
        self.assertEqual(resultado.turnos, 3)
        self.assertEqual(resultado.busquedas[0].referencias, [])
        self.assertEqual(modelo.call_args.kwargs["tool_choice"], "none")

    def test_rechaza_herramientas_no_permitidas(self):
        with self.assertRaisesRegex(BusinessError, "no autorizada"):
            ejecutar_bucle(
                TEXTO,
                PRODUCTS,
                {},
                Mock(return_value=llamada(nombre="guardar")),
                lambda: None,
            )

    def test_rechaza_sku_inventado(self):
        with self.assertRaisesRegex(BusinessError, "no verificada"):
            ejecutar_bucle(
                TEXTO,
                PRODUCTS,
                {},
                Mock(side_effect=[llamada(), fin("NOEXISTE")]),
                lambda: None,
            )

    def test_no_duplica_la_medida(self):
        modelo = Mock(side_effect=[llamada("tubo 1/2", diametro="1/2"), fin("PV12")])
        resultado = ejecutar_bucle(TEXTO, PRODUCTS, {}, modelo, lambda: None)
        self.assertEqual(resultado.materiales[0].opciones, ["PV12"])

    def test_no_permite_ciclos_infinitos(self):
        modelo = Mock(return_value=llamada("cañería"))
        with self.assertRaisesRegex(BusinessError, "límite"):
            ejecutar_bucle(TEXTO, PRODUCTS, {}, modelo, lambda: None)
        self.assertEqual(modelo.call_count, 3)
