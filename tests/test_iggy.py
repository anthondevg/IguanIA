import unittest
from unittest.mock import patch

from backend.ai.extraction import Item, Order, ProviderUnavailable, extract
from backend.ai.service import interpret
from backend.errors import BusinessError
from tests.test_rules import PRODUCTS


def fixture(source, quantity=None, diameter=None):
    return Order(
        items=[
            Item(
                source=source,
                quantity=quantity,
                product="tubo PVC",
                diameter=diameter,
                usage=None,
                unit=None,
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
        self.assertIsNone(row.quantity)
        self.assertEqual(row.options, ["PV12", "PV34"])

    def test_original_measure_filters_model(self):
        text = "dos tubos de media"
        row = interpret(text, lambda _: fixture(text, 2, "3/4"), PRODUCTS, {})[0]
        self.assertEqual(row.options, [])

    def test_invented_source_rejected(self):
        with self.assertRaises(BusinessError):
            interpret("cemento", lambda _: fixture("tubos"), PRODUCTS, {})

    def test_no_price_or_sku_in_model_contract(self):
        self.assertEqual(
            set(Item.model_fields),
            {"source", "product", "quantity", "unit", "diameter", "usage"},
        )
