import unittest

from claimsgate import nrv
from claimsgate import product as P
from claimsgate.register import load


def spec(**kw):
    base = {"id": "t", "name": "t", "category": "food", "form": "liquid", "serving": {"amount": 250, "unit": "ml"},
            "single_portion_pack": False, "servings_per_day": 1, "per_serving": {}, "nutrition_per_100": {}}
    base.update(kw)
    return base


class TestSignificantAmount(unittest.TestCase):
    def test_nrv_percent(self):
        self.assertAlmostEqual(nrv.pct_nrv("magnesium", 75, "mg"), 20.0)
        self.assertAlmostEqual(nrv.pct_nrv("biotin", 0.025, "mg"), 50.0)

    def test_beverage_uses_7_5_percent_per_100ml(self):
        # 30 mg Mg per 250 ml = 12 mg/100 ml = 3.2% NRV per 100 ml -> fails 7.5%
        s = spec(per_serving={"magnesium": {"amount": 30, "unit": "mg"}})
        self.assertFalse(P.check_significant_amount(s, "magnesium").ok)
        s["per_serving"]["magnesium"]["amount"] = 75   # 30 mg/100 ml = 8% -> passes
        self.assertTrue(P.check_significant_amount(s, "magnesium").ok)

    def test_single_portion_pack_alternative(self):
        # 60 mg in a single 500 ml bottle: 3.2%/100 ml fails, 16% per portion passes
        s = spec(serving={"amount": 500, "unit": "ml"}, single_portion_pack=True,
                 per_serving={"magnesium": {"amount": 60, "unit": "mg"}})
        self.assertTrue(P.check_significant_amount(s, "magnesium").ok)

    def test_supplement_per_daily_dose_and_high_in(self):
        s = spec(category="food_supplement", form="solid", serving={"amount": 4, "unit": "g"}, servings_per_day=2,
                 per_serving={"zinc": {"amount": 1, "unit": "mg"}})
        self.assertTrue(P.check_significant_amount(s, "zinc").ok)        # 2 mg/day = 20%
        self.assertFalse(P.check_significant_amount(s, "zinc", 2).ok)    # 'high in' needs 30%


class TestNutritionAndRowConditions(unittest.TestCase):
    reg = load()

    def test_low_sugars_liquid(self):
        s = spec(nutrition_per_100={"sugars_g": 2.4})
        self.assertTrue(P.check_nutrition_claim(s, "Low sugars", self.reg).ok)
        s["nutrition_per_100"]["sugars_g"] = 3.8
        self.assertFalse(P.check_nutrition_claim(s, "Low sugars", self.reg).ok)

    def test_high_fibre_per_100kcal_alternative(self):
        s = spec(form="solid", serving={"amount": 30, "unit": "g"}, nutrition_per_100={"fibre_g": 4, "energy_kcal": 100})
        self.assertTrue(P.check_nutrition_claim(s, "High fibre", self.reg).ok)   # 4 g/100 kcal >= 3

    def test_daily_intake_condition(self):
        fibre = P.load_product("fibre_powder")
        row = next(r for r in self.reg["health_claims"] if r["status"] == "authorised"
                   and r["substance_key"] == "glucomannan" and "weight loss" in r["claim"])
        checks = P.check_row_conditions(fibre, row, self.reg)
        self.assertEqual([c.ok for c in checks], [True, False])    # 1 g per portion ok, 2 g/day < 3 g/day

    def test_product_validation(self):
        with self.assertRaises(ValueError):
            P.validate({"id": "x"})


if __name__ == "__main__":
    unittest.main()
