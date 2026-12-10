"""Turn free-text 'conditions of use' cells into structured, checkable conditions.

Register cells are written in legal prose with comma decimals ("82,5 mg"), ranges ("1,5-3 g"),
and cross-references to nutrition claims ("as referred to in the claim HIGH FIBRE"). Each parsed
condition is a plain dict so it can be stored in register.json and shown in the UI:

  {"kind": "source_of",      "nutrient": "magnesium", "factor": 1}   # significant amount (NRV rule)
  {"kind": "nutrition_claim", "claim": "High fibre"}                  # must meet that nutrition claim
  {"kind": "daily_min",      "amount": 3.0, "unit": "g", "substance": "glucomannan"}
  {"kind": "portion_min",    "amount": 1.0, "unit": "g", "substance": "glucomannan"}
  {"kind": "per100_min",     "amount": 82.5, "unit": "mg", "substance": "choline"}
  {"kind": "unparsed",       "text": "..."}                           # needs a human
"""
from __future__ import annotations

import re

_NUM = r"(\d+(?:[.,]\d+)?)"
_UNIT = r"(mg|g|µg|μg|ug|micrograms?|milligrams?|grams?)"


def num(s: str) -> float:
    return float(s.replace(",", "."))


def _unit(u: str) -> str:
    u = u.lower()
    return {"micrograms": "ug", "microgram": "ug", "µg": "ug", "μg": "ug", "milligrams": "mg",
            "milligram": "mg", "grams": "g", "gram": "g"}.get(u, u)


def _subst(s: str) -> str:
    s = s.strip().lower()
    s = re.split(r"\b(?:per|in|from|which|for|and the|as part|daily|each|,)\b|[.;(]", s)[0]
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


# "SOURCE OF [NAME OF VITAMIN/S] AND/OR [NAME OF MINERAL/S]" (the vitamin/mineral significant amount)
_SOURCE_VITMIN = re.compile(r"(?:at least\s+)?(?:a\s+)?source of (.+?) as referred to in the claim SOURCE OF \[NAME OF VITAMIN",
                            re.I)
_HIGH_VITMIN = re.compile(r"high in (.+?) as referred to in the claim HIGH \[NAME OF VITAMIN", re.I)
_NUTRI_REF = re.compile(r"as referred to in the claim ([A-Z][A-Z0-9\- /]+?)(?=\s+(?:as listed|in the Annex|listed)|[.,]|$)")
_DAILY = re.compile(r"daily (?:intake|dose|consumption) of (?:at least )?" + _NUM + r"(?:\s*-\s*" + _NUM + r")?\s*" + _UNIT +
                    r"\s+(?:of\s+)?([a-zA-Z][\w\- ]{1,60})", re.I)
_PORTION = re.compile(r"contains (?:at least )?" + _NUM + r"\s*" + _UNIT + r" of ([a-zA-Z][\w\- ()]{1,60}?)\s+"
                      r"(?:per|in a|in one|in each)\s+(?:single\s+)?quantified portion", re.I)
_PER100 = re.compile(r"contains (?:at least )?" + _NUM + r"\s*" + _UNIT + r" of ([a-zA-Z][\w\- ]{1,40}?)\s+per 100 ?(g|ml)", re.I)

NUTRITION_REF_NAMES = {
    "HIGH FIBRE": "High fibre", "SOURCE OF FIBRE": "Source of fibre", "SOURCE OF PROTEIN": "Source of protein",
    "HIGH PROTEIN": "High protein", "LOW SODIUM/SALT": "Low sodium/salt", "LOW SODIUM": "Low sodium/salt",
    "SOURCE OF OMEGA-3 FATTY ACIDS": "Source of Omega-3 fatty acids", "SOURCE OF OMEGA 3 FATTY ACIDS": "Source of Omega-3 fatty acids",
    "HIGH OMEGA-3 FATTY ACIDS": "High Omega-3 fatty acids", "LOW IN SATURATED FAT": "Low saturated fat",
    "LOW SATURATED FAT": "Low saturated fat", "HIGH UNSATURATED FAT": "High unsaturated fat",
    "SUGARS-FREE": "Sugars-free", "SUGAR-FREE": "Sugars-free", "LOW FAT": "Low fat", "LOW SUGARS": "Low sugars",
}


def parse_conditions(text: str, substance_key: str = "") -> list[dict]:
    """Extract every condition we can check against a product spec. Order is stable."""
    out: list[dict] = []
    if not text:
        return out
    for m in _SOURCE_VITMIN.finditer(text):
        out.append({"kind": "source_of", "nutrient": _nutrient_key(m.group(1), substance_key), "factor": 1})
    for m in _HIGH_VITMIN.finditer(text):
        out.append({"kind": "source_of", "nutrient": _nutrient_key(m.group(1), substance_key), "factor": 2})
    for m in _NUTRI_REF.finditer(text):
        ref = m.group(1).strip().upper()
        if ref.startswith("SOURCE OF [") or ref.startswith("HIGH ["):
            continue
        name = NUTRITION_REF_NAMES.get(ref) or NUTRITION_REF_NAMES.get(ref.replace("–", "-"))
        out.append({"kind": "nutrition_claim", "claim": name or ref.capitalize()})
    for m in _PORTION.finditer(text):
        out.append({"kind": "portion_min", "amount": num(m.group(1)), "unit": _unit(m.group(2)),
                    "substance": _subst(m.group(3)) or substance_key})
    for m in _PER100.finditer(text):
        out.append({"kind": "per100_min", "amount": num(m.group(1)), "unit": _unit(m.group(2)),
                    "substance": _subst(m.group(3)) or substance_key, "basis": m.group(4).lower()})
    for m in _DAILY.finditer(text):
        out.append({"kind": "daily_min", "amount": num(m.group(1)), "unit": _unit(m.group(3)),
                    "substance": _subst(m.group(4)) or substance_key})
    uniq: list[dict] = []
    for c in out:                      # the same requirement is often restated in the information clause
        if c["kind"] == "daily_min" and any(u["kind"] == "daily_min" and u["amount"] == c["amount"] and u["unit"] == c["unit"]
                                            for u in uniq):
            continue
        if c not in uniq:
            uniq.append(c)
    if not uniq:
        uniq.append({"kind": "unparsed", "text": text[:300]})
    return uniq


def _nutrient_key(phrase: str, fallback: str) -> str:
    p = phrase.lower().strip()
    if p in ("that vitamin", "that mineral", "the vitamin", "the mineral", "it") or "[" in p:
        return fallback
    p = re.sub(r"\(.*?\)", "", p).strip()
    p = re.sub(r"[^a-z0-9]+", "_", p).strip("_")
    return {"vitamin_b1": "thiamin", "thiamine": "thiamin", "folate": "folic_acid", "vitamin_b2": "riboflavin",
            "vitamin_b3": "niacin"}.get(p, p) or fallback


# ---------------------------------------------------------------- nutrition claims sheet

_NUTRIENT_OF = [
    (r"saturated", "sat_fat_g"), (r"sugar", "sugars_g"), (r"sodium|salt", "sodium_g"), (r"fibre", "fibre_g"),
    (r"protein", "protein_g"), (r"energy", "energy_kcal"), (r"\bfat\b", "fat_g"),
]


def _claim_nutrient(name: str) -> str | None:
    n = name.lower()
    for pat, key in _NUTRIENT_OF:
        if re.search(pat, n):
            return key
    return None


_THRESH = re.compile(_NUM + r"\s*(kcal|g|mg)(?:\s*\([\d,.]+\s*kJ\))?\s*(?:of\s+[a-z\-/ ,]+?\s*)?(?:per|/)\s*100\s*(g|ml|kcal)"
                     r"(?:\s+for\s+(solids|liquids))?", re.I)
_ENERGY_PCT = re.compile(r"at least\s+" + _NUM + r"\s*% of the energy value", re.I)


def parse_nutrition_thresholds(name: str, text: str) -> list[dict]:
    """'Low sugars' -> [{nutrient: sugars_g, op: max, value: 5, basis: 100g, applies: solid}, {... 2.5, 100ml, liquid}].
    Alternatives in one list are OR-ed for the product's form (solid uses 100g, liquid uses 100ml)."""
    nutrient = _claim_nutrient(name)
    lname = name.lower()
    if nutrient is None or any(w in lname for w in ("omega", "unsaturated", "monosaturated", "polyunsaturated",
                                                    "reduced", "light", "increase", "contains", "natural",
                                                    "no added", "[name")):
        return []
    op = "min" if re.match(r"(source|high)", lname) else "max"
    out = []
    pm = _ENERGY_PCT.search(text)
    if pm:
        return [{"nutrient": nutrient, "op": op, "value": num(pm.group(1)), "basis": "energy_pct", "applies": "any"}]
    text = re.sub(r"\([^)]*milk[^)]*\)", "", text)
    first_sentence = re.split(r"(?<=[a-z0-9)])\.\s+(?=[A-Z])", text)[0]
    for m in _THRESH.finditer(first_sentence):
        value, unit, basis, form = num(m.group(1)), m.group(2).lower(), m.group(3).lower(), (m.group(4) or "").lower()
        if unit == "mg":
            value /= 1000.0
        applies = {"solids": "solid", "liquids": "liquid"}.get(form, "any")
        out.append({"nutrient": nutrient, "op": op, "value": value, "basis": "100" + basis, "applies": applies})
    # "per 100 g or 100 ml" -> both bases
    if re.search(r"per 100 g or (?:per )?100 ml", first_sentence) and out and all(t["basis"] == "100g" for t in out):
        out.append({**out[0], "basis": "100ml"})
    return out
