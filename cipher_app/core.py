from __future__ import annotations

import regex
from typing import Dict, Iterable

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class MappingError(ValueError):
    pass


def graphemes(value: str) -> list[str]:
    """Split text into Unicode grapheme clusters (user-perceived characters)."""
    return regex.findall(r"\X", value)


def is_single_character(value: str) -> bool:
    return len(graphemes(value)) == 1


def validate_mapping(mapping: dict[str, str]) -> None:
    if not isinstance(mapping, dict) or not mapping:
        raise MappingError("A layout must contain at least one mapping.")

    seen_values: set[str] = set()
    seen_normalized_sources: set[str] = set()
    for source, replacement in mapping.items():
        if not isinstance(source, str) or not is_single_character(source):
            raise MappingError(f"Source {source!r} must be exactly one character.")
        normalized_source = source.upper()
        if normalized_source in seen_normalized_sources:
            raise MappingError("Source characters must be unique regardless of English letter case.")
        seen_normalized_sources.add(normalized_source)
        if not isinstance(replacement, str) or not is_single_character(replacement):
            raise MappingError(
                f"Replacement for {source!r} must be exactly one character."
            )
        if replacement in seen_values:
            raise MappingError("Replacement characters must be unique.")
        seen_values.add(replacement)


def encode(text: str, mapping: dict[str, str], case_sensitive: bool = False) -> str:
    validate_mapping(mapping)
    lookup = mapping if case_sensitive else {
        key.upper(): value for key, value in mapping.items()
    }

    output: list[str] = []
    for char in graphemes(text):
        key = char if case_sensitive else char.upper()
        output.append(lookup.get(key, char))
    return "".join(output)


def decode(text: str, mapping: dict[str, str]) -> str:
    validate_mapping(mapping)
    reverse = {value: key for key, value in mapping.items()}
    return "".join(reverse.get(char, char) for char in graphemes(text))


def default_mapping() -> dict[str, str]:
    # Identity mapping gives every English letter an editable starting entry.
    return {letter: letter for letter in ALPHABET}
