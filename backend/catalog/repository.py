from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from backend.database import connection
from backend.tablas import Producto

from .models import Product


def list_products() -> list[dict]:
    with connection() as session:
        rows = session.execute(select(Producto.__table__).order_by(Producto.name))
        return [dict(row) for row in rows.mappings()]


def save_products(products: list[Product]) -> None:
    if not products:
        return
    por_sku = {
        p.sku.upper(): {"sku": p.sku.upper(), "name": p.name.strip(), "cents": p.cents}
        for p in products
    }
    nuevo = insert(Producto)
    guardar = nuevo.on_conflict_do_update(
        index_elements=[Producto.sku],
        set_={"name": nuevo.excluded.name, "cents": nuevo.excluded.cents},
    )
    with connection() as session:
        session.execute(guardar, [por_sku[sku] for sku in sorted(por_sku)])
