import unittest

from claimsgate import conditions as C
from claimsgate.register import REGISTER_XLSX, ingest
from claimsgate.xlsx import read_workbook


class TestXlsx(unittest.TestCase):
    def test_reads_both_sheets_and_fills_merged_cells(self):
        book = read_workbook(str(REGISTER_XLSX))
        self.assertIn("Health_claims", book)
        self.assertIn("Nutrition_claims", book)
        rows = book["Health_claims"]
        self.assertGreater(len(rows), 2500)
        self.assertEqual(rows[2][0], "Claim type")


class TestIngest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = ingest()
        cls.auth = [r for r in cls.d["health_claims"] if r["status"] == "authorised"]

    def test_row_counts(self):
        hc = self.d["health_claims"]
        self.assertGreater(len(hc), 2000)
        self.assertGreaterEqual(len(self.auth), 260)
        self.assertEqual(sum(1 for r in hc if r["source"] == "annex"), 6)
        self.assertEqual(len(self.d["nutrition_claims"]), 30)

    def test_magnesium_fatigue_claim_and_condition(self):
        row = next(r for r in self.auth if r["claim"] == "Magnesium contributes to a reduction of tiredness and fatigue")
        self.assertEqual(row["substance_key"], "magnesium")
        self.assertEqual(row["conditions"], [{"kind": "source_of", "nutrient": "magnesium", "factor": 1}])

    def test_glucomannan_weight_loss_conditions(self):
        row = next(r for r in self.auth if r["substance_key"] == "glucomannan" and "weight loss" in r["claim"])
        kinds = {(c["kind"], c["amount"], c["unit"]) for c in row["conditions"]}
        self.assertIn(("portion_min", 1.0, "g"), kinds)
        self.assertIn(("daily_min", 3.0, "g"), kinds)

    def test_html_entities_cleaned(self):
        self.assertFalse(any("&nbsp;" in r["claim"] or "<p" in r["claim"] for r in self.d["health_claims"]))

    def test_parse_coverage(self):
        parsed = [r for r in self.auth if r["conditions"][0]["kind"] != "unparsed"]
        self.assertGreaterEqual(len(parsed) / len(self.auth), 0.85)


class TestConditionParser(unittest.TestCase):
    def test_comma_decimal_per_100(self):
        c = C.parse_conditions("The claim may be used only for food which contains at least 82,5 mg of choline per 100 g or 100 ml", "choline")
        self.assertEqual(c[0]["kind"], "per100_min")
        self.assertAlmostEqual(c[0]["amount"], 82.5)

    def test_high_fibre_reference(self):
        c = C.parse_conditions("The claim may be used only for food which is high in that fibre as referred to in the claim HIGH FIBRE as listed in the Annex", "oat_grain_fibre")
        self.assertEqual(c, [{"kind": "nutrition_claim", "claim": "High fibre"}])

    def test_restated_daily_intake_is_deduplicated(self):
        c = C.parse_conditions("The claim may be used only for food which provides a daily intake of 4 g of glucomannan. "
                               "Information shall be given that the effect is obtained with a daily intake of 4 g of glucomannan.", "glucomannan")
        self.assertEqual(len(c), 1)

    def test_nutrition_thresholds(self):
        t = C.parse_nutrition_thresholds("Low sugars", "A claim that a food is low in sugars ... may only be made where the product contains no more than 5 g of sugars per 100 g for solids or 2,5 g of sugars per 100 ml for liquids.")
        self.assertEqual({(x["value"], x["basis"], x["applies"], x["op"]) for x in t},
                         {(5.0, "100g", "solid", "max"), (2.5, "100ml", "liquid", "max")})
        p = C.parse_nutrition_thresholds("High protein", "... where at least 20% of the energy value of the food is provided by protein.")
        self.assertEqual(p[0]["basis"], "energy_pct")

    def test_unparseable_is_flagged(self):
        self.assertEqual(C.parse_conditions("Reformulated drinks shall comply with the description.", "x")[0]["kind"], "unparsed")


if __name__ == "__main__":
    unittest.main()
