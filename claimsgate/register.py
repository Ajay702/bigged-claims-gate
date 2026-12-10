"""Ingest the GB Nutrition and Health Claims register (and its proprietary-data annex) into typed rows."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path

from .xlsx import read_workbook
from . import conditions as cond

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
REGISTER_XLSX = RAW / "gb-nhc-register-2026-05-19.xlsx"
ANNEX_XLSX = RAW / "gb-nhc-proprietary-annex-2025-02-27.xlsx"
REGISTER_JSON = ROOT / "data" / "register.json"


@dataclass
class HealthClaimRow:
    row_id: str                 # stable id, e.g. "HC-0412" (sheet row number in the source workbook)
    source: str                 # "register" | "annex"
    article: str                # "Art.13(1)", "Art.13(5)", "Art.14(1)(a)", ...
    substance: str              # as written in the register
    substance_key: str          # canonical key used by product specs
    claim: str                  # authorised (or rejected) wording
    conditions_text: str
    status: str                 # "authorised" | "non_authorised"
    proprietary: bool
    entry_id: str
    conditions: list[dict] = field(default_factory=list)   # structured, see conditions.py

    def to_json(self) -> dict:
        return asdict(self)


@dataclass
class NutritionClaimRow:
    row_id: str
    claim: str
    conditions_text: str
    thresholds: list[dict]


def _norm_article(a: str) -> str:
    return re.sub(r"\s+", "", a)


def substance_key(name: str) -> str:
    """'Vitamin B6' -> 'vitamin_b6'; 'Glucomannan (konjac mannan)' -> 'glucomannan'."""
    n = name.lower()
    n = re.sub(r"\(.*?\)", " ", n)
    n = n.replace("&", " and ")
    n = re.sub(r"[^a-z0-9]+", "_", n).strip("_")
    aliases = {"vitamin_b1": "thiamin", "thiamine": "thiamin", "folate": "folic_acid",
               "vitamin_b2": "riboflavin", "vitamin_b3": "niacin", "pantothenic_acid": "pantothenic_acid"}
    return aliases.get(n, n)


def ingest(register_path: Path = REGISTER_XLSX, annex_path: Path = ANNEX_XLSX) -> dict:
    book = read_workbook(str(register_path))
    hc_rows = book["Health_claims"]
    header_i = next(i for i, r in enumerate(hc_rows) if r and r[0] == "Claim type")
    claims: list[HealthClaimRow] = []
    seen: set[tuple] = set()
    for i in range(header_i + 1, len(hc_rows)):
        r = (hc_rows[i] + [""] * 9)[:9]
        art, subst, claim, cond_text, _rel, _op, _reg, status, entry = r
        if not claim or not subst:
            continue                      # continuation row (extra opinion reference only)
        key = (subst, claim, cond_text, status)
        if key in seen:                   # merged-cell fill duplicates the record onto continuation rows
            continue
        seen.add(key)
        st = "authorised" if status.lower().startswith("authorised") else "non_authorised"
        row = HealthClaimRow(
            row_id=f"HC-{i + 1:04d}", source="register", article=_norm_article(art) or "Art.13(1)",
            substance=subst, substance_key=substance_key(subst), claim=claim, conditions_text=cond_text,
            status=st, proprietary=status.strip().endswith("*"), entry_id=entry)
        if st == "authorised":
            row.conditions = cond.parse_conditions(cond_text, row.substance_key)
        claims.append(row)

    annex_rows = read_workbook(str(annex_path))
    sheet = next(iter(annex_rows.values()))
    a_head = next(i for i, r in enumerate(sheet) if r and r[0] == "Claim type")
    for i in range(a_head + 1, len(sheet)):
        r = (sheet[i] + [""] * 9)[:9]
        art, subst, claim, cond_text, _op, _reg, status, holder, _exp = r
        if not claim or not subst:
            continue
        key = ("annex", subst, claim, cond_text)
        if key in seen:
            continue
        seen.add(key)
        claims.append(HealthClaimRow(
            row_id=f"AX-{i + 1:04d}", source="annex", article=_norm_article(art) or "Art.13(5)",
            substance=subst, substance_key=substance_key(subst), claim=claim, conditions_text=cond_text,
            status="authorised" if status.lower().startswith("authorised") else "non_authorised",
            proprietary=True, entry_id="", conditions=cond.parse_conditions(cond_text, substance_key(subst))))

    nut_sheet = book["Nutrition_claims"]
    n_head = next(i for i, r in enumerate(nut_sheet) if r and r[0] == "Nutrition claim")
    nutrition = []
    for i in range(n_head + 1, len(nut_sheet)):
        r = (nut_sheet[i] + ["", ""])[:2]
        if not r[0]:
            continue
        nutrition.append(NutritionClaimRow(row_id=f"NC-{i + 1:02d}", claim=r[0], conditions_text=r[1],
                                           thresholds=cond.parse_nutrition_thresholds(r[0], r[1])))
    return {
        "source": {
            "register": register_path.name, "annex": annex_path.name,
            "licence": "Open Government Licence v3.0",
            "publisher": "Department of Health and Social Care (gov.uk)",
        },
        "health_claims": [c.to_json() for c in claims],
        "nutrition_claims": [asdict(n) for n in nutrition],
    }


def write(out: Path = REGISTER_JSON) -> dict:
    data = ingest()
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    return data


_CACHE: dict | None = None


def load(path: Path = REGISTER_JSON) -> dict:
    global _CACHE
    if _CACHE is None:
        if not path.exists():
            write(path)
        _CACHE = json.loads(path.read_text())
    return _CACHE
