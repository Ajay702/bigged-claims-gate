"""Retrieval of register wording by meaning.

Each register claim becomes a weighted set of concept tokens (textnorm.concept_tokens minus the
substance's own name). An ad sentence 'covers' a row when it contains the row's tokens; coverage is
IDF-weighted so that rare, specific tokens ("@collagen", "faecal") matter more than common ones.
Coverage 1.0 = the sentence talks about the same health relationship as the register row.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

from .textnorm import concept_tokens


@dataclass
class Hit:
    row: dict
    coverage: float
    tokens: frozenset


class RegisterIndex:
    def __init__(self, register: dict):
        self.register = register
        self.authorised = [r for r in register["health_claims"] if r["status"] == "authorised"]
        self.rejected = [r for r in register["health_claims"] if r["status"] != "authorised"]
        self.tokens: dict[str, frozenset] = {}
        for r in self.authorised + self.rejected:
            own = concept_tokens(r["substance"]) | concept_tokens(r["substance_key"].replace("_", " "))
            self.tokens[r["row_id"]] = frozenset(t for t in concept_tokens(r["claim"]) if t not in own)
        df = Counter(t for r in self.authorised for t in self.tokens[r["row_id"]])
        n = len(self.authorised)
        self.idf = {t: math.log((n + 1) / (c + 0.5)) for t, c in df.items()}
        self.by_substance: dict[str, list[dict]] = {}
        for r in self.authorised:
            self.by_substance.setdefault(r["substance_key"], []).append(r)
        self.rejected_by_substance: dict[str, list[dict]] = {}
        for r in self.rejected:
            self.rejected_by_substance.setdefault(r["substance_key"], []).append(r)
        self.concept_rows: dict[str, list[dict]] = {}
        for r in self.authorised:
            for t in self.tokens[r["row_id"]]:
                if t.startswith("@"):
                    self.concept_rows.setdefault(t, []).append(r)

    def _w(self, t: str) -> float:
        return self.idf.get(t, 3.0)

    def coverage(self, sent: set[str], row: dict) -> float:
        rt = self.tokens[row["row_id"]]
        if not rt:
            return 0.0
        tot = sum(self._w(t) for t in rt)
        return sum(self._w(t) for t in rt if t in sent) / tot

    def hits(self, sent: set[str], substance_keys: list[str], min_cov: float = 0.34) -> list[Hit]:
        out = []
        for key in substance_keys:
            for r in self.by_substance.get(key, []):
                c = self.coverage(sent, r)
                if c >= min_cov:
                    out.append(Hit(r, c, self.tokens[r["row_id"]]))
        out.sort(key=lambda h: (-h.coverage, len(h.tokens), h.row["row_id"]))
        return out

    def hits_any(self, sent: set[str], min_cov: float = 0.999) -> list[Hit]:
        """Nearest neighbours over every authorised row regardless of substance (used by baseline B2
        and to say which substances *would* carry a claim)."""
        cand = {r["row_id"]: r for t in sent if t in self.concept_rows for r in self.concept_rows[t]}
        out = [Hit(r, c, self.tokens[r["row_id"]]) for r in cand.values() if (c := self.coverage(sent, r)) >= min_cov]
        out.sort(key=lambda h: (-h.coverage, len(h.tokens), h.row["row_id"]))
        return out

    def substances_for(self, concepts: set[str]) -> list[str]:
        subs = {r["substance"] for c in concepts for r in self.concept_rows.get(c, [])
                if self.tokens[r["row_id"]] <= frozenset(concepts) | {t for t in self.tokens[r["row_id"]] if not t.startswith("@")}}
        return sorted(subs)

    def rejected_row(self, sent: set[str], substance_keys: list[str]) -> dict | None:
        """Best-matching *non-authorised* register row for the product's substances (to cite the refusal)."""
        best, best_s = None, 0.0
        for key in substance_keys:
            for r in self.rejected_by_substance.get(key, []):
                rt = self.tokens[r["row_id"]]
                if not rt:
                    continue
                inter = sum(self._w(t) for t in rt if t in sent)
                s = inter / (sum(self._w(t) for t in sent) + 1e-9)
                if s > best_s:
                    best, best_s = r, s
        return best if best_s > 0 else None
