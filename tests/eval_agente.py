"""Prueba opcional con productos ficticios. Consume hasta tres llamadas de API."""

from backend.ai.agente import consultar_catalogo
from backend.database import INITIAL_PRODUCTS


def run():
    productos = [
        {"sku": sku, "name": name, "cents": cents}
        for sku, name, cents in INITIAL_PRODUCTS
    ]
    resultado = consultar_catalogo(
        "Necesito dos tubos de PVC y tres cabillas de media",
        productos,
        {},
        lambda: None,
    )
    print(resultado.model_dump_json(by_alias=True))
    assert [(m.cantidad, set(m.opciones)) for m in resultado.materiales] == [
        (2, {"PV12", "PV34"}),
        (3, {"CA12"}),
    ]
    assert 2 <= resultado.turnos <= 3


if __name__ == "__main__":
    run()
