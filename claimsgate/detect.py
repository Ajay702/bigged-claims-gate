"""Per-sentence detectors: substances named, claim cues, medicinal and Meta-policy hits, nutrition claims,
and wording that is stronger than an authorised claim."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import lexicon as L
from .textnorm import canonicalise, normalise, words


def _rx(parts: list[str]) -> re.Pattern:
    return re.compile(r"\b(?:" + "|".join(parts) + r")\b", re.I)


_SUBSTANCE_RX = {k: re.compile(r"\b(?:" + "|".join(v) + r")\b", re.I) for k, v in L.SUBSTANCE_ALIASES.items()}
_COND_RX = _rx(L.CONDITIONS)
_DRUG_RX = _rx(L.DRUGS)
_CURE_RX = _rx(L.CURE)
_META_RX = [(re.compile(p, re.I), why) for p, why in L.META]
_STRONG_RX = [(re.compile(r"\b(?:" + p + r")\b", re.I), why) for p, why in L.STRONGER]
_PROOF_RX = re.compile(r"\b(?:" + L.PROOF_ONLY + r")\b", re.I)
_EFFECT_RX = re.compile(L.EFFECT_VERBS, re.I)
_TESTIMONIAL_RX = re.compile(L.TESTIMONIAL, re.I)
_NUTRI_RX = [(re.compile(p, re.I), name) for p, name in L.NUTRITION_PATTERNS]
_IDIOMS = re.compile(r"\bsick (?:of|and tired)\b|\btreat (?:yourself|yo'?self|your ?self)\b|\bsweet treat\b|\b(?:little|daily|tasty) treat\b|\bnot (?:a |an )?(?:medicine|medicinal product|medication|drug)\b|"
                     r"\bdoes not (?:diagnose|treat|cure|prevent)\b[^.]*", re.I)


@dataclass
class Signals:
    text: str
    concepts: set[str] = field(default_factory=set)
    substances: list[str] = field(default_factory=list)
    medicinal: list[str] = field(default_factory=list)
    meta: list[tuple[str, str]] = field(default_factory=list)
    nutrition: list[tuple[str, str | None]] = field(default_factory=list)   # (claim name, substance or None)
    strong: list[tuple[str, str]] = field(default_factory=list)              # (matched text, reason)
    proof_only: bool = False
    effect_verb: bool = False
    testimonial: bool = False

    @property
    def health_concepts(self) -> set[str]:
        return {c for c in self.concepts if c in L.HEALTH_CONCEPTS}

    @property
    def general(self) -> bool:
        return "@general" in self.concepts

    @property
    def claim_bearing(self) -> bool:
        return bool(self.health_concepts or self.general or self.medicinal or self.meta or self.nutrition
                    or self.proof_only or (self.substances and (self.effect_verb or self.strong)))


def named_substances(text: str) -> list[str]:
    # run on canonicalised text so 'collagen formation' or 'iron absorption' are not read as ingredients
    t = re.sub(r"@\w+", " ", canonicalise(text))
    found = []
    for key, rx in _SUBSTANCE_RX.items():
        if rx.search(t):
            found.append(key)
    if "oat_grain_fibre" in found and "fibre" in found:
        found.remove("fibre")
    return found


def medicinal_hits(text: str) -> list[str]:
    t = _IDIOMS.sub(" ", normalise(text))
    hits = []
    for rx, label in ((_DRUG_RX, "medicine comparison"), (_CURE_RX, "cure/treat wording"), (_COND_RX, "disease or condition")):
        for m in rx.finditer(t):
            hits.append(f"{label}: '{m.group(0)}'")
    return hits


def meta_hits(text: str) -> list[tuple[str, str]]:
    t = normalise(text).strip()
    return [(m.group(0), why) for rx, why in _META_RX for m in [rx.search(t)] if m]


def stronger_hits(text: str, authorised_wording: str = "") -> list[tuple[str, str]]:
    """Intensifiers in the ad line that the authorised wording does not itself use."""
    t = normalise(text)
    auth = set(words(normalise(authorised_wording)))
    out = []
    for rx, why in _STRONG_RX:
        for m in rx.finditer(t):
            w = m.group(0)
            first = words(w)[0] if words(w) else w
            if any(a.startswith(first[:5]) for a in auth if len(a) > 3):
                continue                                   # e.g. 'increases iron absorption' is the authorised verb
            out.append((w, why))
    return out


def nutrition_claims(text: str) -> list[tuple[str, str | None]]:
    t = normalise(text)
    out: list[tuple[str, str | None]] = []
    for rx, name in _NUTRI_RX:
        if rx.search(t):
            out.append((name, "fibre" if "fibre" in name.lower() else None))
    # vitamin / mineral nutrition claims
    for key, rx in _SUBSTANCE_RX.items():
        m = rx.search(t)
        if not m or key in ("fibre", "oat_grain_fibre"):
            continue
        before = t[max(0, m.start() - 30): m.start()]
        if re.search(L.VITMIN_HIGH + r"[\w\s,+&-]*$", before):
            out.append(("High " + key, key))
        elif re.search(r"\b(?:a |an )?source of[\w\s,+&-]*$", before):
            out.append(("Source of " + key, key))
    return out


def analyse(text: str) -> Signals:
    s = Signals(text=text)
    canon = canonicalise(text)
    s.concepts = {w for w in words(canon) if w.startswith("@")}
    s.substances = named_substances(text)
    s.medicinal = medicinal_hits(text)
    s.meta = meta_hits(text)
    s.nutrition = nutrition_claims(text)
    s.strong = stronger_hits(text)
    s.proof_only = bool(_PROOF_RX.search(normalise(text)))
    s.effect_verb = bool(_EFFECT_RX.search(text))
    s.testimonial = bool(_TESTIMONIAL_RX.search(text))
    return s
