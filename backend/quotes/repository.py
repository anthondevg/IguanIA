from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import connection
from backend.tablas import Presupuesto, Producto

from .models import ApprovedItem, ProductSnapshot, SavedQuote


class PostgresApprovalRepository:
    def __init__(self, session: Session):
        self.session = session

    def products_by_sku(self, codes: set[str]) -> dict[str, ProductSnapshot]:
        consulta = (
            select(Producto.__table__)
            .where(Producto.sku.in_(codes))
            .order_by(Producto.sku)
            .with_for_update(read=True)
        )
        return {
            row["sku"]: dict(row) for row in self.session.execute(consulta).mappings()
        }

    def save(self, customer: str, items: list[ApprovedItem], total: int) -> int:
        presupuesto = Presupuesto(
            customer=customer,
            created=datetime.now().isoformat(timespec="minutes"),
            items=items,
            total=total,
        )
        self.session.add(presupuesto)
        self.session.flush()
        return presupuesto.id


def list_quotes() -> list[SavedQuote]:
    with connection() as session:
        consulta = select(Presupuesto.__table__).order_by(Presupuesto.id.desc())
        return [dict(row) for row in session.execute(consulta).mappings()]


def get_quote(number: int) -> SavedQuote | None:
    with connection() as session:
        consulta = select(Presupuesto.__table__).where(Presupuesto.id == number)
        row = session.execute(consulta).mappings().one_or_none()
        return dict(row) if row else None
