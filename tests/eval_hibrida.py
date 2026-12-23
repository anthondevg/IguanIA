"""Evaluación manual de recuperación con el catálogo de ejemplo ya indexado."""

from backend.busqueda.hibrida import Buscador
from backend.busqueda.indice import vectores
from backend.catalog.parser import find_options
from backend.catalog.repository import list_products
from backend.catalog.text import normalize

CASOS = [
    ("cemento", {"CE42"}),
    ("tubo PVC", {"PV12", "PV34"}),
    ("codo de media", {"CO12"}),
    ("pegamento para unir tuberías plásticas", {"AD01"}),
    ("algo para pegar tubos de plástico", {"AD01"}),
    ("cola para plomería", {"AD01"}),
    ("pintura blanca", {"PB01"}),
    ("barra de acero para refuerzo", {"CA12"}),
    ("herramienta para pintar paredes", {"RO01", "BR02"}),
    ("arena lavada", {"AN01"}),
    ("martillo", {"MA16", "MA20"}),
    ("broca para concreto de 8 mm", {"BM08"}),
    ("bombillo LED 12 W luz cálida", {"FO13"}),
    ("cinta para sellar roscas", {"TF12"}),
    ("taladro inalámbrico", {"TA02"}),
    ("cinta métrica de 5 metros", {"FM05"}),
    ("codo de media 45 grados", {"CO45M"}),
    ("cortadora láser industrial", set()),
    ("nevera de dos puertas", set()),
]


def evaluar():
    productos = list_products()
    faltantes = set().union(*(esperados for _, esperados in CASOS)) - {
        p["sku"] for p in productos
    }
    if faltantes:
        raise RuntimeError(
            f"Faltan productos de la demo en el catálogo: {sorted(faltantes)}"
        )
    textos = [normalize(texto) for texto, _ in CASOS]
    cache = dict(zip(textos, vectores(textos), strict=True))
    buscador = Buscador(productos, generar=lambda lote: [cache[t] for t in lote])
    base = total = aciertos = palabras = vectores_solos = 0
    for texto, (_, esperados) in zip(textos, CASOS, strict=True):
        locales = find_options(texto.split(), texto, productos)
        resultado = buscador.buscar(
            texto, texto, None, lambda locales=locales: locales, None
        )
        traza = buscador.trazas[-1]
        assert traza.modo == "hibrida"
        print(texto, locales, "->", resultado, "sem", buscador.trazas[-1].semanticos)
        if esperados:
            total += len(esperados)
            palabras += len(esperados.intersection(traza.lexicos))
            vectores_solos += len(esperados.intersection(traza.semanticos))
            base += len(esperados.intersection(locales[:5]))
            aciertos += len(esperados.intersection(resultado))
        elif resultado:
            print("REVISAR: posible falso positivo")
    print(
        f"Recall@5 anterior {base}/{total}, texto enriquecido {palabras}/{total}, solo vectores {vectores_solos}/{total}, híbrido {aciertos}/{total}"
    )


if __name__ == "__main__":
    evaluar()
