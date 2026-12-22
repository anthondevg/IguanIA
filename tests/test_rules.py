import unittest

from backend.catalog.parser import parse_request
from backend.errors import BusinessError
from backend.quotes.models import Line, Quote
from backend.quotes.service import approve_quote

PRODUCTS = [
    {"sku": "PV12", "name": "Tubo PVC ½″", "cents": 600},
    {"sku": "PV34", "name": "Tubo PVC ¾″", "cents": 800},
]


class MemoryRepository:
    def __init__(self):
        self.saved = []

    def products_by_sku(self, codes):
        return {
            product["sku"]: product for product in PRODUCTS if product["sku"] in codes
        }

    def save(self, customer, items, total):
        self.saved.append((customer, items, total))
        return len(self.saved)


class RulesTest(unittest.TestCase):
    def test_ambiguous_and_explicit_size(self):
        first, second = parse_request("dos tubos de PVC y 4 tubos de media", PRODUCTS)
        self.assertEqual(first["qty"], 2)
        self.assertEqual(first["options"], ["PV12", "PV34"])
        self.assertEqual(first["sku"], "")
        self.assertEqual(second["sku"], "PV12")

    def test_measure_conflicts_and_mixed_numbers(self):
        for text in ["2 PV12 de 3/4", "2 tubos de 1½", "2 tubos de 1 1/2"]:
            with self.subTest(text=text):
                self.assertEqual(parse_request(text, PRODUCTS)[0]["options"], [])
        self.assertEqual(parse_request("2 tubos de 1 / 2", PRODUCTS)[0]["sku"], "PV12")

    def test_invalid_quantities(self):
        for text in ["-2 tubos", "0 tubos", "1,5 tubos", "10000 tubos"]:
            with self.subTest(text=text), self.assertRaises(BusinessError):
                parse_request(text, PRODUCTS)

    def test_approval_preserves_duplicate_lines(self):
        repo = MemoryRepository()
        item = Line(sku="PV12", qty=2, cents=600)
        quote = Quote(customer=" ", items=[item, item])
        self.assertEqual(approve_quote(quote, repo), 1)
        customer, items, total = repo.saved[0]
        self.assertEqual((customer, len(items), total), ("Mostrador", 2, 2400))

    def test_price_change_prevents_save(self):
        repo = MemoryRepository()
        quote = Quote(customer="Ana", items=[Line(sku="PV12", qty=1, cents=500)])
        with self.assertRaises(BusinessError):
            approve_quote(quote, repo)
        self.assertEqual(repo.saved, [])
