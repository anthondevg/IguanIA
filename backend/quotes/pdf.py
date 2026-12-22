import io

from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from .models import SavedQuote


def render_pdf(quote: SavedQuote) -> bytes:
    number = quote["id"]
    buffer = io.BytesIO()
    page = Canvas(buffer, pagesize=(595, 842))

    def draw_header():
        page.setFillColorRGB(0.04, 0.25, 0.19)
        page.setFont("Helvetica-Bold", 19)
        page.drawString(42, 782, f"Ferretería El Llano    /    Cotización {number:04}")
        page.setFont("Helvetica", 11)
        page.drawString(42, 750, quote["created"].replace("T", " "))
        for index, text in enumerate(
            simpleSplit(quote["customer"], "Helvetica", 11, 490)
        ):
            page.drawString(42, 726 - 14 * index, text)
        page.drawString(42, 670, "Producto")
        page.drawRightString(420, 670, "Cant. × USD")
        page.drawRightString(552, 670, "Subtotal USD")
        return 640

    y = draw_header()
    for item in quote["items"]:
        parts = simpleSplit(
            item["sku"] + "   " + item["name"].replace("″", '"'), "Helvetica", 11, 245
        )
        if y - 14 * len(parts) < 120:
            page.showPage()
            y = draw_header()
        page.drawRightString(420, y, f"{item['qty']} × {item['cents'] / 100:.2f}")
        page.drawRightString(552, y, f"{item['qty'] * item['cents'] / 100:.2f}")
        for text in parts:
            page.drawString(42, y, text)
            y -= 14
        y -= 12
    page.setFont("Helvetica-Bold", 15)
    page.drawRightString(552, y - 14, f"Total USD {quote['total'] / 100:.2f}")
    page.setFont("Helvetica", 10)
    page.drawString(
        42,
        54,
        "IguanIA   /   Demostración local. Disponibilidad sujeta a confirmación.",
    )
    page.save()
    return buffer.getvalue()
