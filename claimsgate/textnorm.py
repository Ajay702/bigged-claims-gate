"""Sentence splitting, tokenising, a small stemmer and phrase canonicalisation.

Matching ad copy to register wording is done on *concept tokens*: a phrase table maps everyday
wording ("worn out", "immunity", "turn food into energy") onto the register's vocabulary, then a
light suffix stemmer folds inflections. This is the stdlib stand-in for a sentence-embedding model;
`match.py` only depends on `concept_tokens()`, so an embedding retriever can replace it later.
"""
from __future__ import annotations

import re

from .lexicon import PHRASES, STOPWORDS

_SENT = re.compile(r"(?<=[.!?])\s+(?=[\"'“A-Z0-9])|\n+|\s+[|•]\s+|\s+—\s+(?=[A-Z])")


def split_sentences(text: str) -> list[str]:
    parts = []
    for chunk in _SENT.split(text.strip()):
        chunk = chunk.strip(" -•\t")
        if chunk:
            parts.append(chunk)
    return parts


def normalise(text: str) -> str:
    t = text.lower()
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", " ")
    t = re.sub(r"\bfiber\b", "fibre", t)
    t = re.sub(r"\bvit\.?\s*c\b", "vitamin c", t)
    t = re.sub(r"\bb6\b", "vitamin b6", t).replace("vitamin vitamin b6", "vitamin b6")
    t = re.sub(r"\bb12\b", "vitamin b12", t).replace("vitamin vitamin b12", "vitamin b12")
    return t


def stem(w: str) -> str:
    """Tiny suffix stripper: enough to fold immune/immunity, tired/tiredness, function/functioning."""
    for _ in range(2):
        for suf, rep, min_len in (("ational", "ate", 7), ("ities", "", 6), ("ness", "", 6), ("ity", "", 5),
                                  ("ies", "y", 5), ("ing", "", 6), ("ed", "", 5), ("es", "", 5),
                                  ("s", "", 4), ("ly", "", 5), ("e", "", 5)):
            if w.endswith(suf) and len(w) >= min_len and not w.endswith("ss"):
                w = w[: len(w) - len(suf)] + rep
                break
        else:
            break
    return w


_PHRASE_RE = [(re.compile(r"\b" + p + r"\b"), c) for p, c in sorted(PHRASES, key=lambda x: -len(x[0]))]


def canonicalise(text: str) -> str:
    """Replace known phrases with concept tokens like `@fatigue`, longest phrases first."""
    t = normalise(text)
    for rx, concept in _PHRASE_RE:
        t = rx.sub(" " + concept + " ", t)
    return t


def words(text: str) -> list[str]:
    return re.findall(r"@?[a-z0-9]+(?:-[a-z0-9]+)*", text)


def concept_tokens(text: str) -> set[str]:
    """Concept tokens (from the phrase table) plus stemmed content words, stopwords removed."""
    out = set()
    for w in words(canonicalise(text)):
        if w.startswith("@"):
            out.add(w)
        elif w not in STOPWORDS and not w.isdigit() and len(w) > 2:
            out.add(stem(w))
    return out
