"""La IA extrae atributos. El catálogo local aporta todas las referencias candidatas."""

import re
from collections.abc import Callable

from backend.busqueda.hibrida import Buscador
from backend.catalog.parser import compatible_size, find_options
from backend.catalog.text import normalize
from backend.errors import BusinessError

from .modelos import PedidoExtraido, SugerenciaCatalogo


def interpret(
    texto: str,
    extract: Callable[[str], PedidoExtraido],
    productos: list[dict],
    aliases: dict[str, str],
) -> list[SugerenciaCatalogo]:
    return resolver_pedido(texto, extract(texto), productos, aliases)


def resolver_pedido(
    texto: str,
    pedido: PedidoExtraido,
    productos: list[dict],
    aliases: dict[str, str],
    buscador: Buscador | None = None,
) -> list[SugerenciaCatalogo]:
    """Verifica fragmentos y medidas tanto para extracción directa como para herramientas."""
    if not pedido.materiales:
        raise BusinessError(
            "No identifiqué materiales. Incluye los productos que quieres cotizar."
        )
    if len(pedido.materiales) > 30:
        raise BusinessError("Divide el mensaje en pedidos de hasta 30 materiales.")
    sugerencias = []
    cursor = 0
    for material in pedido.materiales:
        fragmento = material.fragmento.strip()
        posicion = texto.find(fragmento, cursor)
        if not fragmento or posicion < 0 or not material.producto.strip():
            raise BusinessError(
                "No pude verificar todos los fragmentos de la IA. Separa los materiales en líneas y vuelve a intentarlo."
            )
        cursor = posicion + len(fragmento)
        if material.cantidad is not None and not 1 <= material.cantidad <= 9999:
            raise BusinessError(
                "Revisa las cantidades. Deben ser enteros entre 1 y 9999."
            )
        frase = normalize(material.producto)
        # No duplicar una fracción que aparece tanto en el nombre como en el atributo.
        diametro = normalize(material.diametro or "")
        if diametro in frase.split():
            diametro = ""
        consulta = normalize(" ".join(filter(None, [frase, diametro, material.unidad])))
        evidencia = re.sub(r"^\d+ +", "", normalize(fragmento))
        alias = frase if frase in aliases else None

        def buscar_local(consulta=consulta, evidencia=evidencia, alias=alias):
            opciones = find_options(consulta.split(), consulta, productos)
            if not opciones and alias:
                opciones = [aliases[alias]]
            return [
                p["sku"]
                for p in productos
                if p["sku"] in opciones
                and compatible_size(evidencia, p["name"])
                and compatible_size(consulta, p["name"])
            ]

        if buscador is None:
            candidatos = buscar_local()
        else:
            candidatos = buscador.buscar(
                consulta, evidencia, material.uso, buscar_local, alias
            )
        if alias and aliases[alias] not in candidatos:
            alias = None
        sugerencias.append(
            SugerenciaCatalogo(
                **material.model_dump(exclude={"fragmento"}),
                fragmento=fragmento,
                opciones=candidatos[:5],
                alias=alias if candidatos else None,
            )
        )
    return sugerencias
