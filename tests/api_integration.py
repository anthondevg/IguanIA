import asyncio
import io
import os
import tempfile

import httpx
from openpyxl import Workbook


async def test():
    with tempfile.TemporaryDirectory() as folder:
        os.environ["IGUANIA_DB"] = os.path.join(folder, "test.db")
        from api import app

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost/api/"
        ) as c:
            book = Workbook()
            book.active.append(["Nombre", "Precio", "SKU"])
            book.active.append(["Martillo", 7.5, "MA01"])
            file = io.BytesIO()
            book.save(file)
            data = (
                await c.post("preview", files={"file": ("test.xlsx", file.getvalue())})
            ).json()
            assert data == [dict(sku="MA01", name="Martillo", cents=750)]
            for _ in range(2):
                assert len((await c.post("products", json=data)).json()) == 11
            order = dict(customer="Mariana", items=[dict(sku="MA01", qty=3, cents=750)])
            number = (await c.post("quotes", json=order)).json()
            data[0]["cents"] = 1000
            await c.post("products", json=data)
            assert (await c.post("quotes", json=order)).status_code == 422
            assert (await c.get("quotes")).json()[0]["total"] == 2250
            pdf = await c.get(f"quotes/{number}/pdf")
            assert pdf.content.startswith(b"%PDF") and pdf.content.strip().endswith(
                b"%%EOF"
            )
            print("PASS: Excel, reimport, stale price, snapshot, PDF")


if __name__ == "__main__":
    asyncio.run(test())
