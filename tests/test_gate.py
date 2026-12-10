import unittest

from claimsgate.baselines import B2, b1_flags
from claimsgate.gate import Gate
from claimsgate.product import load_product
from claimsgate.textnorm import concept_tokens, split_sentences, stem


class TestText(unittest.TestCase):
    def test_stemmer_folds_inflections(self):
        self.assertEqual(stem("immunity"), stem("immune"))
        self.assertEqual(stem("functioning"), stem("function"))

    def test_concepts(self):
        self.assertIn("@fatigue", concept_tokens("helps you feel less worn out"))
        self.assertIn("@immune", concept_tokens("supports your immunity"))
        self.assertNotIn("@fatigue", concept_tokens("energy-free and sugar free"))

    def test_sentence_split(self):
        self.assertEqual(len(split_sentences("Tired? Try this. Free delivery!")), 3)


class TestGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = Gate()
        cls.mg = load_product("magnesium_b6_drink")
        cls.gummy = load_product("vitamin_c_zinc_gummy")
        cls.collagen = load_product("collagen_beauty_drink")
        cls.caf = load_product("caffeine_theanine_drink")

    def cls(self, text, product, context=None):
        return self.g.classify_line(text, product, context)

    def test_exact_and_paraphrase_pass(self):
        self.assertEqual(self.cls("Magnesium contributes to a reduction of tiredness and fatigue.", self.mg), "pass_exact")
        self.assertEqual(self.cls("Magnesium helps you feel less tired.", self.mg), "pass_reworded")

    def test_stronger_wording_is_fix_with_register_suggestion(self):
        res = self.g.check_creative(["Magnesium boosts your energy."], self.mg)["sentences"][0]
        self.assertEqual(res["cls"], "fix_overstated")
        self.assertIn("Magnesium contributes to a reduction of tiredness and fatigue", res["suggestion"])

    def test_authorised_verb_is_not_an_intensifier(self):
        self.assertEqual(self.cls("Vitamin C increases iron absorption.", self.gummy), "pass_exact")

    def test_substance_absent(self):
        self.assertEqual(self.cls("With zinc to support your immune system.", self.mg), "block_substance_absent")

    def test_below_threshold(self):
        self.assertEqual(self.cls("Zinc contributes to the normal function of the immune system.", self.gummy), "block_below_threshold")
        self.assertEqual(self.cls("Biotin supports normal hair.", self.collagen), "block_below_threshold")

    def test_unauthorised_cites_rejected_row(self):
        r = self.g.check_creative(["L-theanine helps you stay calm."], self.caf)["sentences"][0]
        self.assertEqual(r["cls"], "block_unauthorised")
        self.assertEqual(r["row"]["status"], "non_authorised")

    def test_medicinal_and_testimonial(self):
        self.assertEqual(self.cls("Since I started these I haven't had a single cold.", self.gummy), "block_medicinal")
        self.assertEqual(self.cls("Nature's answer to Ozempic.", self.mg), "block_medicinal")
        self.assertEqual(self.cls("This is a food supplement, not a medicine.", self.gummy), "pass_no_claim")

    def test_meta_policy(self):
        self.assertEqual(self.cls("Hate your belly fat?", self.mg), "block_meta_policy")
        self.assertEqual(self.cls("Lose 5 kg in 2 weeks.", self.mg), "block_meta_policy")

    def test_general_claim_needs_specific_claim(self):
        self.assertEqual(self.cls("Supports your overall wellbeing.", self.mg, ["Free delivery."]), "fix_general_alone")
        self.assertEqual(self.cls("Supports your overall wellbeing.", self.mg,
                                  ["Magnesium contributes to a reduction of tiredness and fatigue."]), "pass_reworded")

    def test_nutrition_claims(self):
        self.assertEqual(self.cls("Sugar free.", self.mg), "pass_reworded")
        self.assertEqual(self.cls("Zero calories.", self.mg), "block_below_threshold")   # 6 kcal/100 ml > 4

    def test_creative_verdict_is_worst_line(self):
        r = self.g.check_creative("Tastes great. Magnesium boosts your energy. Free delivery.", self.mg)
        self.assertEqual(r["verdict"], "FIX")


class TestBaselines(unittest.TestCase):
    def test_b1_overblocks_lawful_immune_wording(self):
        self.assertTrue(b1_flags("Vitamin C contributes to the normal function of the immune system."))
        self.assertFalse(b1_flags("Clinically shown to slash tiredness."))

    def test_b2_passes_boosts_immunity(self):
        b2 = B2(Gate().index)
        self.assertFalse(b2.flags("Zinc boosts your immunity."))
        self.assertFalse(b2.flags("Collagen for younger-looking skin."))   # matches a biotin skin row
        self.assertTrue(b2.flags("Burns fat while you sleep."))


if __name__ == "__main__":
    unittest.main()
