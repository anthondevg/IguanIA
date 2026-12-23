"""Vocabulario local. Solo guardar términos propuestos explícitamente."""

import re
from typing import Literal

from pydantic import BaseModel, Field

from backend.database import connection
from backend.errors import BusinessError

from .parser import compatible_size, find_options, product_phrase
from .text import normalize


class Proposal(BaseModel):
    phrase: str = Field(min_length=2, max_length=100)
    sku: str = Field(min_length=1, max_length=40)


class Decision(BaseModel):
    action: Literal["approve", "remove"]


def list_aliases() -> list[dict]:
    with connection() as conn:
        rows = conn.execute("""
            SELECT a.id,a.phrase,a.sku,a.product_name,a.approved,
                   a.product_name != p.name AS changed
            FROM aliases a JOIN products p ON a.sku=p.sku
            ORDER BY a.approved,a.id DESC""")
        return [
            {**row, "approved": bool(row["approved"]), "changed": bool(row["changed"])}
            for row in rows
        ]


def active_aliases() -> dict[str, str]:
    return {
        row["phrase"]: row["sku"]
        for row in list_aliases()
        if row["approved"] and not row["changed"]
    }


def validate(phrase: str, sku: str, products: list[dict]) -> str:
    product = next((p for p in products if p["sku"] == sku), None)
    if not product:
        raise BusinessError("Ese producto ya no está en el catálogo.")
    if not compatible_size(phrase, product["name"]):
        raise BusinessError("La medida del término y la del producto no coinciden.")
    if find_options(phrase.split(), phrase, products) or any(
        normalize(p["sku"]) in phrase.split() for p in products
    ):
        raise BusinessError(
            "Ese término ya identifica productos. Usa un nombre local distinto."
        )
    return product["name"]


def propose(body: Proposal) -> None:
    phrase = product_phrase(normalize(body.phrase).split())
    if (
        not re.search("[a-z]{3}", phrase)
        or re.search(r"[,;\n]|\by\b", body.phrase, re.IGNORECASE)
        or phrase in {"media", "pvc", "galon", "unidad", "unidades"}
    ):
        raise BusinessError(
            "Indica un solo nombre local, sin cantidades ni datos de clientes."
        )
    with connection() as conn:
        products = [
            dict(row) for row in conn.execute("SELECT sku,name FROM products FOR SHARE")
        ]
        name = validate(phrase, body.sku, products)
        cursor = conn.execute(
            "INSERT INTO aliases(phrase,sku,product_name) VALUES(%s,%s,%s) ON CONFLICT(phrase) DO NOTHING",
            (phrase, body.sku, name),
        )
        if not cursor.rowcount:
            raise BusinessError(
                "Este término ya está registrado. Revísalo en el catálogo."
            )


def decide(alias_id: int, decision: Decision) -> None:
    with connection() as conn:
        row = conn.execute(
            "SELECT * FROM aliases WHERE id=%s FOR UPDATE", (alias_id,)
        ).fetchone()
        if not row:
            raise BusinessError("El término ya no existe.")
        if decision.action == "remove":
            conn.execute("DELETE FROM aliases WHERE id=%s", (alias_id,))
            return
        products = [
            dict(product)
            for product in conn.execute("SELECT sku,name FROM products FOR SHARE")
        ]
        name = validate(row["phrase"], row["sku"], products)
        if name != row["product_name"]:
            raise BusinessError(
                "El nombre del producto cambió. Quita el término y vuelve a proponerlo."
            )
        conn.execute("UPDATE aliases SET approved=1 WHERE id=%s", (alias_id,))
