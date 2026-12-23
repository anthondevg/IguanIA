"""Vocabulario local. Solo guardar términos propuestos explícitamente."""

import re
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from backend.database import connection
from backend.errors import BusinessError
from backend.tablas import Alias, Producto

from .parser import compatible_size, find_options, product_phrase
from .text import normalize


class Proposal(BaseModel):
    phrase: str = Field(min_length=2, max_length=100)
    sku: str = Field(min_length=1, max_length=40)


class Decision(BaseModel):
    action: Literal["approve", "remove"]


def list_aliases() -> list[dict]:
    with connection() as session:
        consulta = (
            select(
                Alias.__table__, (Alias.product_name != Producto.name).label("changed")
            )
            .join(Producto, Alias.sku == Producto.sku)
            .order_by(Alias.approved, Alias.id.desc())
        )
        return [
            {**row, "approved": bool(row["approved"])}
            for row in session.execute(consulta).mappings()
        ]


def catalogo_bloqueado(session):
    consulta = (
        select(Producto.sku, Producto.name)
        .order_by(Producto.sku)
        .with_for_update(read=True)
    )
    return [dict(row) for row in session.execute(consulta).mappings()]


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
    with connection() as session:
        name = validate(phrase, body.sku, catalogo_bloqueado(session))
        propuesta = (
            insert(Alias)
            .values(phrase=phrase, sku=body.sku, product_name=name)
            .on_conflict_do_nothing(index_elements=[Alias.phrase])
            .returning(Alias.id)
        )
        if session.scalar(propuesta) is None:
            raise BusinessError(
                "Este término ya está registrado. Revísalo en el catálogo."
            )


def decide(alias_id: int, decision: Decision) -> None:
    with connection() as session:
        alias = session.get(Alias, alias_id, with_for_update=True)
        if not alias:
            raise BusinessError("El término ya no existe.")
        if decision.action == "remove":
            session.delete(alias)
            return
        name = validate(alias.phrase, alias.sku, catalogo_bloqueado(session))
        if name != alias.product_name:
            raise BusinessError(
                "El nombre del producto cambió. Quita el término y vuelve a proponerlo."
            )
        alias.approved = 1
