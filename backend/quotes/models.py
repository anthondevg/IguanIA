from typing import TypedDict

from pydantic import BaseModel, Field


class Line(BaseModel):
    sku: str
    qty: int = Field(ge=1, le=9999, strict=True)
    cents: int


class Quote(BaseModel):
    customer: str = Field(max_length=100)
    items: list[Line] = Field(min_length=1, max_length=200)


class ProductSnapshot(TypedDict):
    sku: str
    name: str
    cents: int


class ApprovedItem(ProductSnapshot):
    qty: int


class SavedQuote(TypedDict):
    id: int
    created: str
    customer: str
    total: int
    items: list[ApprovedItem]
