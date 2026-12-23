from datetime import datetime

from psycopg import Connection
from psycopg.types.json import Jsonb

from backend.database import connection

from .models import ApprovedItem, ProductSnapshot, SavedQuote


class PostgresApprovalRepository:
    def __init__(self, conn: Connection):
        self.conn = conn

    def products_by_sku(self, codes: set[str]) -> dict[str, ProductSnapshot]:
        rows = self.conn.execute(
            "SELECT * FROM products WHERE sku = ANY(%s) ORDER BY sku FOR SHARE",
            (list(codes),),
        )
        return {row["sku"]: dict(row) for row in rows}

    def save(self, customer: str, items: list[ApprovedItem], total: int) -> int:
        created = datetime.now().isoformat(timespec="minutes")
        cursor = self.conn.execute(
            "INSERT INTO quotes(customer,created,items,total) VALUES(%s,%s,%s,%s) RETURNING id",
            (customer, created, Jsonb(items), total),
        )
        return cursor.fetchone()["id"]


def list_quotes() -> list[SavedQuote]:
    with connection() as conn:
        return [row for row in conn.execute("SELECT * FROM quotes ORDER BY id DESC")]


def get_quote(number: int) -> SavedQuote | None:
    with connection() as conn:
        row = conn.execute("SELECT * FROM quotes WHERE id=%s", (number,)).fetchone()
        return row if row else None
