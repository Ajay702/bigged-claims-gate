"""Product specs and the conditions-of-use checker.

A product spec is the brand's own data (label / formulation sheet): amount of each substance per
serving, serving size, servings per day, and the nutrition declaration per 100 g or 100 ml.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from . import nrv
from .register import ROOT

PRODUCTS_DIR = ROOT / "data" / "products"


@dataclass
class Check:
    ok: bool
    condition: dict
    detail: str          # one plain sentence, shown in the report


def load_product(ref: str | Path) -> dict:
    p = Path(ref)
    if not p.exists():
        p = PRODUCTS_DIR / f"{ref}.json"
    spec = json.loads(Path(p).read_text())
    validate(spec)
    return spec


def all_products() -> dict[str, dict]:
    return {p.stem: load_product(p) for p in sorted(PRODUCTS_DIR.glob("*.json"))}


def validate(spec: dict) -> None:
    for k in ("id", "name", "form", "serving", "servings_per_day", "per_serving"):
        if k not in spec:
            raise ValueError(f"product spec is missing '{k}'")
    if spec["form"] not in ("solid", "liquid"):
        raise ValueError("form must be 'solid' or 'liquid'")
    for key, a in spec["per_serving"].items():
        if not isinstance(a.get("amount"), (int, float)) or a.get("unit") not in ("g", "mg", "ug"):
            raise ValueError(f"per_serving.{key} needs a numeric amount and a unit of g, mg or ug")


def substances(spec: dict) -> set[str]:
    return set(spec["per_serving"])


def has_substance(spec: dict, key: str) -> bool:
    if key == "fibre":
        return any(k.endswith("fibre") for k in spec["per_serving"]) or spec.get("nutrition_per_100", {}).get("fibre_g", 0) > 0
    return key in spec["per_serving"]


def _amount(spec: dict, key: str, unit: str) -> float | None:
    a = spec["per_serving"].get(key)
    if a is None:
        return None
    return nrv.convert(a["amount"], a["unit"], unit)


def _fmt(x: float) -> str:
    return f"{x:.3g}" if x < 10 else f"{x:.0f}"


def check_significant_amount(spec: dict, key: str, factor: int = 1) -> Check:
    """'Source of' (factor 1) or 'high in' (factor 2) a vitamin or mineral."""
    cond = {"kind": "source_of", "nutrient": key, "factor": factor}
    word = "a source of" if factor == 1 else "high in"
    if key not in nrv.NRV:
        return Check(False, cond, f"{key} has no NRV, so 'source of' cannot be met")
    a = spec["per_serving"].get(key)
    if a is None:
        return Check(False, cond, f"the product contains no {key.replace('_', ' ')}")
    per_serving_pct = nrv.pct_nrv(key, a["amount"], a["unit"])
    need = 15.0 * factor
    serving = spec["serving"]
    if spec.get("category") == "food_supplement":
        pct, basis = per_serving_pct * spec.get("servings_per_day", 1), "per daily dose"
        ok = pct >= need
    else:
        per100 = per_serving_pct * 100.0 / serving["amount"]
        if spec["form"] == "liquid":
            need100 = 7.5 * factor
            ok100 = per100 >= need100
            okportion = spec.get("single_portion_pack", False) and per_serving_pct >= need
            ok = ok100 or okportion
            show_portion = okportion if ok else (spec.get("single_portion_pack", False) and per_serving_pct / need > per100 / need100)
            if (okportion and not ok100) or (not ok and show_portion):
                pct, basis = per_serving_pct, "per single-portion pack"
            else:
                pct, basis, need = per100, "per 100 ml", need100
        else:
            ok100 = per100 >= need
            okportion = spec.get("single_portion_pack", False) and per_serving_pct >= need
            ok = ok100 or okportion
            pct, basis = (per_serving_pct, "per single-portion pack") if (okportion and not ok100) else (per100, "per 100 g")
    name = key.replace("_", " ")
    verdict = "meets" if ok else "is below"
    detail = (f"{_fmt(a['amount'])} {a['unit']} {name} per serving = {_fmt(pct)}% NRV {basis}; "
              f"{word} {name} needs {_fmt(need)}% NRV, so it {verdict} the condition")
    return Check(ok, cond, detail)


def nutrient_value(spec: dict, nutrient: str, basis: str) -> float | None:
    n = spec.get("nutrition_per_100", {})
    if nutrient not in n:
        return None
    v = n[nutrient]
    if basis in ("100g", "100ml"):
        return v
    if basis == "100kcal":
        e = n.get("energy_kcal")
        return None if not e else v * 100.0 / e
    if basis == "energy_pct":     # protein provides x% of energy (4 kcal/g)
        e = n.get("energy_kcal")
        return None if not e else 100.0 * v * 4.0 / e
    return None


def check_nutrition_claim(spec: dict, claim_name: str, register: dict) -> Check:
    row = next((r for r in register["nutrition_claims"] if r["claim"].lower() == claim_name.lower()), None)
    cond = {"kind": "nutrition_claim", "claim": claim_name}
    if row is None or not row["thresholds"]:
        return Check(True, cond, f"'{claim_name}': no numeric threshold parsed, needs a manual check")
    form = spec["form"]
    applicable = [t for t in row["thresholds"] if t["applies"] in ("any", form)
                  and not (t["basis"] == "100ml" and form == "solid") and not (t["basis"] == "100g" and form == "liquid")]
    if not applicable:
        applicable = row["thresholds"]
    results = []
    for t in applicable:
        v = nutrient_value(spec, t["nutrient"], t["basis"])
        if v is None:
            continue
        ok = v >= t["value"] if t["op"] == "min" else v <= t["value"]
        unit = "%" if t["basis"] == "energy_pct" else ("kcal" if t["nutrient"] == "energy_kcal" else "g")
        basis = "of energy" if t["basis"] == "energy_pct" else "per " + t["basis"].replace("100", "100 ")
        word = "at least" if t["op"] == "min" else "at most"
        results.append((ok, f"{_fmt(v)} {unit} {t['nutrient'].split('_')[0]} {basis}; '{row['claim']}' "
                            f"needs {word} {_fmt(t['value'])} {unit}"))
    if not results:
        return Check(True, cond, f"'{claim_name}': product spec lacks the nutrient, needs a manual check")
    good = [r for r in results if r[0]]
    ok, detail = (True, good[0][1]) if good else (False, results[0][1])
    cond = {**cond, "row_id": row["row_id"]}
    return Check(ok, cond, detail + (" (met)" if ok else " (not met)"))


def check_row_conditions(spec: dict, row: dict, register: dict) -> list[Check]:
    """All parsed conditions of one authorised register row against the product."""
    out = []
    for c in row.get("conditions", []):
        k = c["kind"]
        if k == "source_of":
            key = c["nutrient"] if c["nutrient"] in nrv.NRV else row["substance_key"]
            out.append(check_significant_amount(spec, key, c.get("factor", 1)))
        elif k == "nutrition_claim":
            out.append(check_nutrition_claim(spec, c["claim"], register))
        elif k in ("daily_min", "portion_min"):
            key = row["substance_key"]
            amt = _amount(spec, key, c["unit"])
            need = c["amount"]
            if amt is None:
                out.append(Check(False, c, f"the product contains no {key.replace('_', ' ')}"))
                continue
            have = amt * (spec.get("servings_per_day", 1) if k == "daily_min" else 1)
            what = "a day" if k == "daily_min" else "per portion"
            ok = have + 1e-9 >= need
            out.append(Check(ok, c, f"{_fmt(have)} {c['unit']} {key.replace('_', ' ')} {what}; the claim needs "
                                    f"{_fmt(need)} {c['unit']} {what}" + (" (met)" if ok else " (not met)")))
        elif k == "per100_min":
            key = row["substance_key"]
            amt = _amount(spec, key, c["unit"])
            if amt is None:
                out.append(Check(False, c, f"the product contains no {key.replace('_', ' ')}"))
                continue
            per100 = amt * 100.0 / spec["serving"]["amount"]
            ok = per100 >= c["amount"]
            out.append(Check(ok, c, f"{_fmt(per100)} {c['unit']} per 100; needs {_fmt(c['amount'])} {c['unit']}"))
        else:
            out.append(Check(True, c, "condition text could not be parsed; flagged for manual review"))
    return out
