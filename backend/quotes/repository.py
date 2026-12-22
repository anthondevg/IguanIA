import json
import sqlite3
from datetime import datetime

from backend.database import connection

from .models import ApprovedItem, ProductSnapshot, SavedQuote


class SQLiteApprovalRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def products_by_sku(self, codes: set[str]) -> dict[str, ProductSnapshot]:
        placeholders = ",".join("?" for _ in codes)
        rows = self.conn.execute(
            f"SELECT * FROM products WHERE sku IN ({placeholders})", tuple(codes)
        )
        return {row["sku"]: dict(row) for row in rows}

    def save(self, customer: str, items: list[ApprovedItem], total: int) -> int:
        created = datetime.now().isoformat(timespec="minutes")
        cursor = self.conn.execute(
            "INSERT INTO quotes(customer,created,items,total) VALUES(?,?,?,?)",
            (customer, created, json.dumps(items), total),
        )
        assert cursor.lastrowid is not None
        return cursor.lastrowid


def decode_quote(row: sqlite3.Row) -> SavedQuote:
    return {**row, "items": json.loads(row["items"])}


def list_quotes() -> list[SavedQuote]:
    with connection() as conn:
        return [
            decode_quote(row)
            for row in conn.execute("SELECT * FROM quotes ORDER BY id DESC")
        ]


def get_quote(number: int) -> SavedQuote | None:
    with connection() as conn:
        row = conn.execute("SELECT * FROM quotes WHERE id=?", (number,)).fetchone()
        return decode_quote(row) if row else None
