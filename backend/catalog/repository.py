from backend.database import connection

from .models import Product


def list_products() -> list[dict]:
    with connection() as conn:
        rows = conn.execute("SELECT * FROM products ORDER BY name")
        return [dict(row) for row in rows]


def save_products(products: list[Product]) -> None:
    with connection() as conn, conn.cursor() as cursor:
        cursor.executemany(
            """INSERT INTO products(sku,name,cents) VALUES(%s,%s,%s)
            ON CONFLICT(sku) DO UPDATE SET name=excluded.name, cents=excluded.cents""",
            [
                (product.sku.upper(), product.name.strip(), product.cents)
                for product in products
            ],
        )
