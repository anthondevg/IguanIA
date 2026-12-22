import csv
import io
from contextlib import ExitStack
from decimal import Decimal
from zipfile import ZipFile

from openpyxl import load_workbook

from backend.errors import BusinessError

from .models import Product
from .text import normalize

MAX_BYTES = 2_000_000


def validate_batch(rows: list[Product]) -> None:
    codes = {product.sku.upper() for product in rows}
    if (
        not 1 <= len(rows) <= 2000
        or len(codes) != len(rows)
        or any(len(product.name.strip()) < 2 for product in rows)
    ):
        raise BusinessError("Verifica nombres y códigos duplicados.")


def preview_products(filename: str, data: bytes) -> list[Product]:
    if len(data) > MAX_BYTES:
        raise BusinessError("Máximo 2 MB.")
    with ExitStack() as stack:
        try:
            if filename.lower().endswith(".xlsx"):
                with ZipFile(io.BytesIO(data)) as archive:
                    if sum(entry.file_size for entry in archive.infolist()) > 12000000:
                        raise ValueError()
                book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
                stack.callback(book.close)
                sheet = book.active
                if sheet.max_column > 80 or sheet.max_row > 2001:
                    raise ValueError()
                rows = iter(sheet.values)
            else:
                text = data.decode("utf-8-sig")
                rows = csv.reader(
                    io.StringIO(text),
                    delimiter=";" if ";" in text.splitlines()[0] else ",",
                )
            return parse_rows(rows)
        except Exception as error:
            raise BusinessError(
                "Revisa las columnas SKU, Nombre y Precio, los importes y códigos únicos. Máximo 2.000 filas."
            ) from error


def parse_rows(rows) -> list[Product]:
    header = list(map(normalize, next(rows)))
    sku_column, name_column, price_column = [
        next(index for index, value in enumerate(header) if value in names)
        for names in [
            ["sku", "codigo", "referencia"],
            ["nombre", "producto", "descripcion"],
            ["precio", "usd", "precio usd"],
        ]
    ]
    result = []
    for index, row in enumerate(rows, 2):
        if not any(row):
            continue
        if index > 2001 or not row[name_column] or not row[sku_column]:
            raise ValueError()
        amount = Decimal(str(row[price_column]).replace(",", ".")) * 100
        if amount != int(amount):
            raise ValueError()
        result.append(
            Product(
                sku=str(row[sku_column]).strip().upper(),
                name=str(row[name_column]).strip(),
                cents=int(amount),
            )
        )
    if not result or len({p.sku for p in result}) != len(result):
        raise ValueError()
    return result
