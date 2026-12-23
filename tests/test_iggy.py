import unittest
from unittest.mock import patch

from backend.ai.extraction import ProviderUnavailable, extract
from backend.ai.modelos import MaterialExtraido, PedidoExtraido
from backend.ai.service import interpret
from backend.errors import BusinessError
from tests.test_rules import PRODUCTS


def fixture(fragmento, cantidad=None, diametro=None):
    return PedidoExtraido(
        materiales=[
            MaterialExtraido(
                fragmento=fragmento,
                cantidad=cantidad,
                producto="tubo PVC",
                diametro=diametro,
                uso=None,
                unidad=None,
            )
        ]
    )


class IggyTests(unittest.TestCase):
    def test_no_api_key(self):
        with (
            patch.dict("os.environ", {"OPENAI_API_KEY": ""}),
            self.assertRaises(ProviderUnavailable),
        ):
            extract("2 tubos")

    def test_unknown_quantity_requires_confirmation(self):
        text = "unos tubos"
        row = interpret(text, lambda _: fixture(text), PRODUCTS, {})[0]
        self.assertIsNone(row.cantidad)
        self.assertEqual(row.opciones, ["PV12", "PV34"])

    def test_original_measure_filters_model(self):
        text = "dos tubos de media"
        row = interpret(text, lambda _: fixture(text, 2, "3/4"), PRODUCTS, {})[0]
        self.assertEqual(row.opciones, [])

    def test_invented_source_rejected(self):
        with self.assertRaises(BusinessError):
            interpret("cemento", lambda _: fixture("tubos"), PRODUCTS, {})

    def test_no_price_or_sku_in_model_contract(self):
        self.assertEqual(
            set(MaterialExtraido.model_fields),
            {"fragmento", "producto", "cantidad", "unidad", "diametro", "uso"},
        )

    def test_esquema_enviado_al_modelo(self):
        import json

        import httpx
        from openai import OpenAI

        def responder(request):
            esquema = json.loads(request.content)["text"]["format"]["schema"]
            self.assertEqual(list(esquema["properties"]), ["materiales"])
            campos = esquema["$defs"]["MaterialExtraido"]["properties"]
            self.assertEqual(set(campos), set(MaterialExtraido.model_fields))
            return httpx.Response(
                200,
                json={
                    "id": "resp_prueba",
                    "object": "response",
                    "status": "completed",
                    "output": [
                        {
                            "id": "msg_prueba",
                            "type": "message",
                            "role": "assistant",
                            "status": "completed",
                            "content": [
                                {
                                    "type": "output_text",
                                    "text": '{"materiales":[]}',
                                    "annotations": [],
                                }
                            ],
                        }
                    ],
                },
            )

        cliente = OpenAI(
            api_key="prueba",
            http_client=httpx.Client(transport=httpx.MockTransport(responder)),
        )
        with (
            patch.dict("os.environ", {"OPENAI_API_KEY": "prueba"}),
            patch("backend.ai.extraction.OpenAI", return_value=cliente),
        ):
            self.assertEqual(extract("Hola").materiales, [])
