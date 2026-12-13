"""Core text helpers. Pure functions, standard library only."""
import math
import re
import unicodedata

_WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*")


def normalize_whitespace(text: str) -> str:
    """Collapse runs of whitespace to single spaces and trim the ends."""
    return " ".join(text.split())


def slugify(text: str) -> str:
    """Turn a title into a URL slug: 'Hello, World!' -> 'hello-world'."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    words = re.findall(r"[a-z0-9]+", ascii_text.lower())
    return "-".join(words)


def word_count(text: str) -> int:
    """Count words. Contractions and hyphenated words count as one word."""
    return len(_WORD_RE.findall(text))


def reading_stats(text: str) -> dict:
    """Return words, non-whitespace characters, sentences and minutes at 200 wpm."""
    words = word_count(text)
    characters = sum(1 for char in text if not char.isspace())
    sentences = sum(1 for chunk in re.split(r"[.!?]", text) if _WORD_RE.search(chunk))
    reading_minutes = math.ceil(words / 200) if words else 0
    return {
        "words": words,
        "characters": characters,
        "sentences": sentences,
        "reading_minutes": reading_minutes,
    }
