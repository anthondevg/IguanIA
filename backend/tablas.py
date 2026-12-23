"""Modelos persistentes. Los contratos HTTP y las reglas de negocio viven aparte."""

from pgvector.sqlalchemy import Vector
from sqlalchemy import BigInteger, ForeignKey, Identity, Index, SmallInteger, Text
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Producto(Base):
    __tablename__ = "products"
    sku: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    cents: Mapped[int] = mapped_column(BigInteger)


class Alias(Base):
    __tablename__ = "aliases"
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    phrase: Mapped[str] = mapped_column(Text, unique=True)
    sku: Mapped[str] = mapped_column(ForeignKey("products.sku"))
    product_name: Mapped[str] = mapped_column(Text)
    approved: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    __table_args__ = (Index("aliases_sku", "sku"),)


class Presupuesto(Base):
    __tablename__ = "quotes"
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    customer: Mapped[str] = mapped_column(Text)
    created: Mapped[str] = mapped_column(Text)
    items: Mapped[list[dict]] = mapped_column(JSONB)
    total: Mapped[int] = mapped_column(BigInteger)


class Documento(Base):
    __tablename__ = "iguania_productos"
    sku: Mapped[str] = mapped_column(
        ForeignKey("products.sku", ondelete="CASCADE"), primary_key=True
    )
    nombre: Mapped[str] = mapped_column(Text)
    version: Mapped[str] = mapped_column(Text)
    palabras: Mapped[str] = mapped_column(TSVECTOR)
    embedding: Mapped[list[float]] = mapped_column(Vector(1536))
    __table_args__ = (
        Index("iguania_texto", "palabras", postgresql_using="gin"),
        Index(
            "iguania_vector",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )
