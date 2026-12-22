from typing import Protocol

from backend.errors import BusinessError

from .models import ApprovedItem, ProductSnapshot, Quote


class ApprovalRepository(Protocol):
    def products_by_sku(self, codes: set[str]) -> dict[str, ProductSnapshot]: ...
    def save(self, customer: str, items: list[ApprovedItem], total: int) -> int: ...


def approve_quote(quote: Quote, repository: ApprovalRepository) -> int:
    """Usar los precios del servidor y conservar una copia de cada producto aprobado."""
    products = repository.products_by_sku({line.sku for line in quote.items})
    items: list[ApprovedItem] = []
    for line in quote.items:
        product = products.get(line.sku)
        if product is None or product["cents"] != line.cents:
            raise BusinessError(
                "Hay precios o productos pendientes. Recarga el catálogo."
            )
        items.append({**product, "qty": line.qty})
    total = sum(item["qty"] * item["cents"] for item in items)
    return repository.save(quote.customer.strip() or "Mostrador", items, total)
