"""La IA extrae atributos. El catálogo local aporta todas las referencias candidatas."""

import re
from collections.abc import Callable

from pydantic import BaseModel

from backend.catalog.parser import compatible_size, find_options
from backend.catalog.text import normalize
from backend.errors import BusinessError

from .extraction import Order


class Suggestion(BaseModel):
    source: str
    product: str
    quantity: int | None
    unit: str | None
    diameter: str | None
    usage: str | None
    options: list[str]
    alias: str | None


def interpret(
    text: str,
    extract: Callable[[str], Order],
    products: list[dict],
    aliases: dict[str, str],
) -> list[Suggestion]:
    order = extract(text)
    if not order.items:
        raise BusinessError(
            "No identifiqué materiales. Incluye los productos que quieres cotizar."
        )
    if len(order.items) > 30:
        raise BusinessError("Divide el mensaje en pedidos de hasta 30 materiales.")
    result = []
    cursor = 0
    for item in order.items:
        source = item.source.strip()
        position = text.find(source, cursor)
        if not source or position < 0 or not item.product.strip():
            raise BusinessError(
                "No pude verificar todos los fragmentos de la IA. Separa los materiales en líneas y vuelve a intentarlo."
            )
        cursor = position + len(source)
        if item.quantity is not None and not 1 <= item.quantity <= 9999:
            raise BusinessError(
                "Revisa las cantidades. Deben ser enteros entre 1 y 9999."
            )
        phrase = normalize(item.product)
        query = normalize(" ".join(filter(None, [phrase, item.diameter, item.unit])))
        options = find_options(query.split(), query, products)
        alias = None
        if not options and phrase in aliases:
            alias = phrase
            options = [aliases[phrase]]
        # Una medida del mensaje original prevalece aunque el modelo la haya omitido.
        evidence = re.sub(r"^\d+ +", "", normalize(source))
        candidates = [
            p["sku"]
            for p in products
            if p["sku"] in options
            and compatible_size(evidence, p["name"])
            and compatible_size(query, p["name"])
        ]
        result.append(
            Suggestion(
                **item.model_dump(exclude={"source"}),
                source=source,
                options=candidates[:5],
                alias=alias if candidates else None,
            )
        )
    return result
