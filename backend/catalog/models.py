from typing import TypedDict

from pydantic import BaseModel, Field


class Product(BaseModel):
    sku: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")
    name: str = Field(min_length=2, max_length=120)
    cents: int = Field(gt=0, le=100000000)


class RequestText(BaseModel):
    text: str = Field(min_length=1, max_length=2500)


class ParsedLine(TypedDict):
    raw: str
    qty: int
    options: list[str]
    sku: str

    alias: str | None
