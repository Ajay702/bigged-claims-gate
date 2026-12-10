"""Nutrient reference values and the 'significant amount' rule.

Values: retained Regulation (EU) No 1169/2011, Annex XIII, Part A (legislation.gov.uk, OGL v3).
Significant amount (Annex XIII Part A, point 2), which defines 'source of' for vitamins and minerals:
  * 15% of the NRV per 100 g or 100 ml for products other than beverages,
  * 7.5% of the NRV per 100 ml for beverages,
  * 15% of the NRV per portion if the package contains only a single portion.
For food supplements the amount is assessed per recommended daily dose (the usual reading of the rule
for products sold in doses; see README limits).
"""
from __future__ import annotations

# canonical key -> (amount, unit)
NRV: dict[str, tuple[float, str]] = {
    "vitamin_a": (800, "ug"), "vitamin_d": (5, "ug"), "vitamin_e": (12, "mg"), "vitamin_k": (75, "ug"),
    "vitamin_c": (80, "mg"), "thiamin": (1.1, "mg"), "riboflavin": (1.4, "mg"), "niacin": (16, "mg"),
    "vitamin_b6": (1.4, "mg"), "folic_acid": (200, "ug"), "vitamin_b12": (2.5, "ug"), "biotin": (50, "ug"),
    "pantothenic_acid": (6, "mg"), "potassium": (2000, "mg"), "chloride": (800, "mg"), "calcium": (800, "mg"),
    "phosphorus": (700, "mg"), "magnesium": (375, "mg"), "iron": (14, "mg"), "zinc": (10, "mg"),
    "copper": (1, "mg"), "manganese": (2, "mg"), "fluoride": (3.5, "mg"), "selenium": (55, "ug"),
    "chromium": (40, "ug"), "molybdenum": (50, "ug"), "iodine": (150, "ug"),
}

_UNIT = {"g": 1e6, "mg": 1e3, "ug": 1.0, "µg": 1.0, "μg": 1.0, "mcg": 1.0,
         "grams": 1e6, "gram": 1e6, "milligrams": 1e3, "milligram": 1e3, "micrograms": 1.0, "microgram": 1.0}


def to_ug(amount: float, unit: str) -> float:
    return amount * _UNIT[unit.lower()]


def convert(amount: float, unit: str, target: str) -> float:
    return to_ug(amount, unit) / _UNIT[target.lower()]


def pct_nrv(key: str, amount: float, unit: str) -> float | None:
    if key not in NRV:
        return None
    ref, ref_unit = NRV[key]
    return 100.0 * to_ug(amount, unit) / to_ug(ref, ref_unit)
