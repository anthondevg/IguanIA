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
            assert data == [{"sku": "MA01", "name": "Martillo", "cents": 750}]
            for _ in range(2):
                assert len((await c.post("products", json=data)).json()) == 11
            order = {
                "customer": "Mariana",
                "items": [{"sku": "MA01", "qty": 3, "cents": 750}],
            }
            number = (await c.post("quotes", json=order)).json()
            data[0]["cents"] = 1000
            await c.post("products", json=data)
            assert (await c.post("quotes", json=order)).status_code == 422
            assert (await c.get("quotes")).json()[0]["total"] == 2250
            pdf = await c.get(f"quotes/{number}/pdf")
            assert pdf.content.startswith(b"%PDF") and pdf.content.strip().endswith(
                b"%%EOF"
            )
            proposal = {"phrase": "Pega fuerte", "sku": "AD01"}

            async def parse_term():
                result = await c.post("parse", json={"text": "tres pega fuerte"})
                return result.json()[0]

            for phrase in ["tubos de PVC", "tubito de 3/4", "PV34"]:
                response = await c.post(
                    "aliases", json={"phrase": phrase, "sku": "PV12"}
                )
                assert response.status_code == 422, phrase
            pending = (await c.post("aliases", json=proposal)).json()[0]
            assert not pending["approved"]
            assert not (await parse_term())["sku"]
            assert (await c.post("aliases", json=proposal)).status_code == 422
            path = f"aliases/{pending['id']}"
            await c.post(path, json={"action": "approve"})
            match = await parse_term()
            assert (match["sku"], match["qty"], match["alias"]) == (
                "AD01",
                3,
                "pega fuerte",
            )
            product = {"sku": "AD01", "name": "Adhesivo PVC 118 ml", "cents": 700}
            await c.post("products", json=[product])
            assert (await parse_term())["sku"] == "AD01"
            product["name"] = "Otro adhesivo"
            await c.post("products", json=[product])
            assert not (await parse_term())["sku"]
            assert (await c.get("aliases")).json()[0]["changed"]
            assert (await c.post(path, json={"action": "remove"})).json() == []
            print("PASS: alias lifecycle and product changes")
            print("PASS: Excel, reimport, stale price, snapshot, PDF")


if __name__ == "__main__":
    asyncio.run(test())
