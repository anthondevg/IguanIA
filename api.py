"""Punto de entrada compartido por Uvicorn, el lanzador local y las pruebas."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import database
from backend.ai import routes as ai
from backend.catalog import routes as catalog
from backend.errors import BusinessError
from backend.quotes import routes as quotes

database.initialize()
app = FastAPI(title="IguanIA")
app.include_router(ai.router)
app.include_router(catalog.router)
app.include_router(quotes.router)


@app.exception_handler(BusinessError)
async def business_error(request: Request, error: BusinessError):
    return JSONResponse(status_code=422, content={"detail": str(error)})


# Registrar el frontend al final para que no capture las rutas de la API.
dist = Path(__file__).parent / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True))
