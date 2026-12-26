"""Transparent lexical criterion: every term must match; "a|b" matches either; phrases are exact; '-' excludes."""

import re
import unicodedata
from dataclasses import dataclass

MAX_TERMS = 12
_TOKEN = re.compile(r'(-?)(?:"([^"]*)"|(\S+))')


@dataclass(frozen=True)
class Term:
    pattern: str
    negated: bool
    label: str


def fold(text: str) -> str:
    """Lowercase and strip accents, mirroring DuckDB strip_accents(lower(x))."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def _escape(word: str) -> str:
    return re.sub(r"([\\^$.|?*+()\[\]{}])", r"\\\1", word)


def _pattern(value: str, phrase: bool) -> str:
    words = fold(value).split()
    body = r"\s+".join(_escape(word) for word in words)
    start = r"\b" if re.match(r"[a-z0-9_]", words[0]) else ""
    # Single words match as prefixes ("lavor" finds "lavoratori"); phrases are whole words.
    end = r"\b" if phrase and re.search(r"[a-z0-9_]$", words[-1]) else ""
    return f"{start}{body}{end}"


def parse_query(query: str | None) -> list[Term]:
    terms: list[Term] = []
    for match in _TOKEN.finditer(query or ""):
        negated, phrase, word = match.groups()
        value = phrase if phrase is not None else word
        alternatives = [value] if phrase is not None else value.split("|")
        patterns = [_pattern(part, phrase is not None) for part in alternatives if part and fold(part).strip()]
        if not patterns:
            continue
        pattern = patterns[0] if len(patterns) == 1 else f"(?:{'|'.join(patterns)})"
        terms.append(Term(pattern, negated == "-", value.strip()))
    if len(terms) > MAX_TERMS:
        raise ValueError(f"Massimo {MAX_TERMS} termini per ricerca")
    return terms


def readable(query: str) -> str:
    return query.replace("|", " o ")


def segments(text: str, terms: list[Term], width: int | None = 280) -> list[dict]:
    """Split text into matched and unmatched parts, optionally windowed around the first match."""
    folded: list[str] = []
    origin: list[int] = []
    for index, char in enumerate(text):
        for piece in fold(char):
            folded.append(piece)
            origin.append(index)
    haystack = "".join(folded)

    spans: list[tuple[int, int]] = []
    for term in terms:
        if term.negated:
            continue
        for match in re.finditer(term.pattern, haystack, re.ASCII):
            if match.end() > match.start():
                spans.append((origin[match.start()], origin[match.end() - 1] + 1))
    spans.sort()

    start, end = 0, len(text)
    if width is not None and len(text) > width:
        anchor = spans[0][0] if spans else 0
        start = max(0, min(anchor - width // 4, len(text) - width))
        end = start + width

    parts: list[dict] = []
    position = start
    for left, right in spans:
        left, right = max(left, position), min(right, end)
        if left >= right:
            continue
        if left > position:
            parts.append({"text": text[position:left], "match": False})
        parts.append({"text": text[left:right], "match": True})
        position = right
    if position < end:
        parts.append({"text": text[position:end], "match": False})
    if parts and start > 0:
        parts.insert(0, {"text": "…", "match": False})
    if parts and end < len(text):
        parts.append({"text": "…", "match": False})
    return parts
