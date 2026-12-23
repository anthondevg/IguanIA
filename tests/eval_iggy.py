"""Evaluación manual con pedidos ficticios. Realiza llamadas facturables."""

from backend.ai.extraction import ProviderUnavailable, extract
from backend.ai.service import interpret
from backend.catalog.parser import parse_request
from backend.database import INITIAL_PRODUCTS
from backend.errors import BusinessError

CASES = [
    (
        "Buenas, de cemento gris necesito cinco sacos y unos tubos de PVC para aguas negras.",
        [(5, {"CE42"}), (None, {"PV12", "PV34"})],
    ),
    (
        "Me cotizas tres cabillas de media y dos codos de tres cuartos",
        [(3, {"CA12"}), (2, {"CO34"})],
    ),
    (
        "Necesito 5 sacos de cemento, 3 cabillas de media, 2 tubos de PVC y un galón de pintura blanca.",
        [(5, {"CE42"}), (3, {"CA12"}), (2, {"PV12", "PV34"}), (1, {"PB01"})],
    ),
]


def run():
    products = [
        {"sku": sku, "name": name, "cents": cents}
        for sku, name, cents in INITIAL_PRODUCTS
    ]
    passed = 0
    baseline = 0
    for text, expected in CASES:
        local = parse_request(text, products)
        baseline += [(row["qty"], set(row["options"])) for row in local] == expected
        try:
            rows = interpret(text, extract, products, {})
            actual = [(row.cantidad, set(row.opciones)) for row in rows]
            print(text, actual)
            passed += actual == expected
        except (ProviderUnavailable, BusinessError) as error:
            print(text, str(error))
    print(f"Reglas locales {baseline}/{len(CASES)} pedidos correctos")
    print(f"IA {passed}/{len(CASES)} pedidos con cantidades y opciones correctas")
    return passed == len(CASES)


if __name__ == "__main__":
    raise SystemExit(0 if run() else 1)
