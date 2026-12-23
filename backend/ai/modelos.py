"""Contratos de datos de Iggy, en orden de procesamiento."""

from pydantic import AliasGenerator, BaseModel, ConfigDict


class MaterialExtraido(BaseModel):
    """Un material interpretado por Iggy, con evidencia literal del mensaje."""

    model_config = ConfigDict(extra="forbid")
    fragmento: str
    producto: str
    cantidad: int | None
    unidad: str | None
    diametro: str | None
    uso: str | None


class PedidoExtraido(BaseModel):
    """Respuesta completa del modelo de lenguaje para un mensaje."""

    model_config = ConfigDict(extra="forbid")
    materiales: list[MaterialExtraido]


# Los clientes existentes reciben las mismas claves HTTP que antes.
_CAMPOS_HTTP = {
    "fragmento": "source",
    "producto": "product",
    "cantidad": "quantity",
    "unidad": "unit",
    "diametro": "diameter",
    "uso": "usage",
    "opciones": "options",
    "alias": "alias",
}


class SugerenciaCatalogo(MaterialExtraido):
    """El backend añade candidatos reales y el alias local, si existe."""

    model_config = ConfigDict(
        alias_generator=AliasGenerator(serialization_alias=_CAMPOS_HTTP.get)
    )
    opciones: list[str]
    alias: str | None
