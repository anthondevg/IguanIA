from fastapi import APIRouter, UploadFile

from . import repository
from .imports import MAX_BYTES, preview_products, validate_batch
from .models import ParsedLine, Product, RequestText
from .parser import parse_request

router = APIRouter(prefix="/api", tags=["Catálogo"])


@router.get("/catalog")
def catalog() -> list[Product]:
    return repository.list_products()


@router.post("/products")
def upsert(rows: list[Product]) -> list[Product]:
    validate_batch(rows)
    repository.save_products(rows)
    return repository.list_products()


@router.post("/preview")
def preview(file: UploadFile) -> list[Product]:
    return preview_products(file.filename or "", file.file.read(MAX_BYTES + 1))


@router.post("/parse")
def parse(body: RequestText) -> list[ParsedLine]:
    return parse_request(body.text, repository.list_products())
