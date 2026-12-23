import asyncio
import base64
import json
import os
import sys
import tempfile

import httpx


async def test():
    with tempfile.TemporaryDirectory() as folder:
        os.environ["IGUANIA_DB"] = os.path.join(folder, "test.db")
        from api import app
        from backend.ai import routes
        from backend.ai.extraction import ProviderUnavailable
        from backend.ai.modelos import MaterialExtraido, PedidoExtraido

        # Ninguna prueba de navegador debe facturar llamadas externas.
        def fake_extract(text):
            if text == "simular fallo":
                raise ProviderUnavailable("Proveedor sin conexión.")
            return PedidoExtraido(
                materiales=[
                    MaterialExtraido(
                        fragmento=text,
                        producto="tubos PVC",
                        cantidad=None,
                        diametro="1/2",
                        uso=None,
                        unidad=None,
                    )
                ]
            )

        from tests.test_agente import simular

        routes.consultar_catalogo = simular
        routes.extract = fake_extract

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost"
        ) as c:
            for line in sys.stdin:
                path, method, headers, data = json.loads(line)
                r = await c.request(
                    method, path, headers=headers, content=base64.b64decode(data)
                )
                print(
                    json.dumps(
                        [
                            r.status_code,
                            r.headers.get("content-type"),
                            base64.b64encode(r.content).decode(),
                        ]
                    ),
                    flush=True,
                )


if __name__ == "__main__":
    asyncio.run(test())
