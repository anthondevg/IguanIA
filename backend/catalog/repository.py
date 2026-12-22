from backend.database import connection

from .models import Product


def list_products() -> list[dict]:
    with connection() as conn:
        rows = conn.execute("SELECT * FROM products ORDER BY name")
        return [dict(row) for row in rows]


def save_products(products: list[Product]) -> None:
    with connection(write=True) as conn:
        conn.executemany(
            "INSERT OR REPLACE INTO products(sku,name,cents) VALUES(?,?,?)",
            [
                (product.sku.upper(), product.name.strip(), product.cents)
                for product in products
            ],
        )
