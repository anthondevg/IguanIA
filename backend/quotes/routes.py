from fastapi import APIRouter, HTTPException, Response

from backend.database import connection

from .models import Quote, SavedQuote
from .pdf import render_pdf
from .repository import SQLiteApprovalRepository, get_quote, list_quotes
from .service import approve_quote

router = APIRouter(prefix="/api/quotes", tags=["Cotizaciones"])


@router.post("")
def approve(q: Quote) -> int:
    # El bloqueo debe comenzar antes de consultar precios y durar hasta guardar.
    with connection(write=True) as conn:
        return approve_quote(q, SQLiteApprovalRepository(conn))


@router.get("")
def history() -> list[SavedQuote]:
    return list_quotes()


@router.get("/{number}/pdf")
def pdf(number: int):
    quote = get_quote(number)
    if quote is None:
        raise HTTPException(404)
    return Response(
        render_pdf(quote),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="IguanIA-{number}.pdf"'},
    )
