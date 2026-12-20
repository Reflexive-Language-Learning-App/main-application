"""Stable public identity shared by Track A and Arena. Never rotate this namespace."""
from unicodedata import normalize
from uuid import UUID, uuid5

WORD_NAMESPACE = UUID("ea1d7ac6-2a18-48c8-bae3-967d35419244")


def make_word_id(language_code: str, target_word: str, reading: str | None,
                 sense_tag: str) -> UUID:
    parts = (language_code, target_word, reading or "", sense_tag)
    if not all((language_code, target_word, sense_tag)) or any(
        "|" in part or part != part.strip() for part in parts
    ):
        raise ValueError("invalid vocabulary identity")
    return uuid5(WORD_NAMESPACE, normalize("NFC", "|".join(parts)))
