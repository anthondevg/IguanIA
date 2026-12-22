import re

from backend.errors import BusinessError

from .models import ParsedLine
from .text import normalize

QUANTITIES = {
    "un": 1,
    "una": 1,
    "dos": 2,
    "tres": 3,
    "cuatro": 4,
    "cinco": 5,
    "seis": 6,
    "siete": 7,
    "ocho": 8,
    "nueve": 9,
    "diez": 10,
}
PREFIXES = {"necesito", "quiero", "dame", "agrega", "cotiza", "por", "favor"}
STOP_WORDS = PREFIXES | {"saco", "sacos", "una", "para", "del"}
GENERIC_TERMS = {"pvc", "1/2", "3/4", "galon"}


def read_quantity(raw: str, first_word: str) -> int:
    if re.search(r"\d+[.,]\d+\s+(?:sacos|tubos|cabillas)|^\s*-\d", raw):
        raise BusinessError("Usa cantidades enteras positivas.")
    quantity = (
        int(first_word) if first_word.isdigit() else QUANTITIES.get(first_word, 1)
    )
    if not 1 <= quantity <= 9999:
        raise BusinessError("Usa cantidades de 1 a 9.999.")
    return quantity


def product_phrase(words: list[str]) -> str:
    start = 0
    while start < len(words) and words[start] in PREFIXES:
        start += 1
    if start < len(words) and (words[start].isdigit() or words[start] in QUANTITIES):
        start += 1
    return " ".join(words[start:])


def compatible_size(phrase: str, name: str) -> bool:
    def sizes(text: str) -> set[str]:
        return set(re.findall(r"(?:\d+ )?\d+/\d+", text))

    requested = sizes(phrase)
    if "tres cuartos" in phrase:
        requested.add("3/4")
    if "media" in phrase.split():
        requested.add("1/2")
    return not requested or requested == sizes(normalize(name))


def find_options(words: list[str], normalized: str, products: list[dict]) -> list[str]:
    # Las medidas mixtas en el nombre requieren revisión manual.
    if re.search(r"\d+\s+\d+/\d+", normalized) and not re.match(
        r"^\d+\s+\d+/\d+", normalized
    ):
        return []
    exact = [product["sku"] for product in products if product["sku"].lower() in words]
    phrase = product_phrase(words)
    if exact:
        return [
            p["sku"]
            for p in products
            if p["sku"] in exact and compatible_size(phrase, p["name"])
        ]

    terms = {
        word.rstrip("s")
        for word in words
        if len(word) > 2 and word not in QUANTITIES and word not in STOP_WORDS
    }
    if "media" in terms:
        terms.remove("media")
        terms.add("1/2")

    best_score = 0
    options = []
    for product in products:
        name = normalize(product["name"])
        if not compatible_size(phrase, name):
            continue
        tokens = {word.rstrip("s") for word in name.split()}
        common = tokens & terms
        # El material o la medida por sí solos no identifican un producto.
        if not common - GENERIC_TERMS:
            continue
        score = len(common)
        if score > best_score:
            best_score = score
            options = []
        if score == best_score:
            options.append(product["sku"])
    return options


def parse_request(
    text: str, products: list[dict], aliases: dict[str, str] | None = None
) -> list[ParsedLine]:
    result: list[ParsedLine] = []
    # No separar una coma decimal como si fuera otra línea de pedido.
    for raw in re.split(r",(?!\d)|[;\n]|\s+y\s+", text, flags=re.IGNORECASE):
        normalized = normalize(raw)
        words = normalized.split()
        while words and words[0] in PREFIXES:
            words.pop(0)
        if not words:
            continue
        quantity = read_quantity(raw, words[0])
        phrase = product_phrase(words)
        options = find_options(words, normalized, products)
        # Un alias nunca sustituye una coincidencia actual del catálogo.
        alias = None
        if not options and aliases and phrase in aliases:
            candidate = next((p for p in products if p["sku"] == aliases[phrase]), None)
            if candidate and compatible_size(phrase, candidate["name"]):
                options = [candidate["sku"]]
                alias = phrase
        result.append(
            {
                "raw": raw.strip(),
                "alias": alias,
                "qty": quantity,
                "options": options,
                "sku": options[0] if len(options) == 1 else "",
            }
        )
    if not result:
        raise BusinessError("Escribe una lista de productos.")
    return result
