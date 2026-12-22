import re
import unicodedata


def normalize(text: str) -> str:
    text = str(text).lower().replace("½", "1/2").replace("¾", "3/4").replace("⁄", "/")
    return " ".join(re.findall(r"[a-z0-9/]+", unicodedata.normalize("NFD", text)))
