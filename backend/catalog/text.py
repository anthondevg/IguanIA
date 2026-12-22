import re
import unicodedata


def normalize(text: str) -> str:
    text = re.sub(r"(?<=\d)(?=[½¾¼])", " ", str(text).lower())
    text = (
        text.replace("½", "1/2")
        .replace("¾", "3/4")
        .replace("¼", "1/4")
        .replace("⁄", "/")
    )
    text = re.sub(r"(\d)\s*/\s*(\d)", r"\1/\2", text)
    plain = "".join(
        char
        for char in unicodedata.normalize("NFD", text)
        if not unicodedata.combining(char)
    )
    return " ".join(re.findall(r"[a-z0-9/]+", plain))
