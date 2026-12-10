import unittest

from claimsgate import metrics as M


class TestMetrics(unittest.TestCase):
    def test_wilson(self):
        lo, hi = M.wilson(95, 100)
        self.assertAlmostEqual(lo, 0.888, places=2)
        self.assertAlmostEqual(hi, 0.978, places=2)
        self.assertEqual(M.wilson(0, 0), (0.0, 0.0))

    def test_macro_f1_and_binary(self):
        gold = ["pass_exact", "block_medicinal", "fix_overstated", "pass_no_claim"]
        pred = ["pass_exact", "block_medicinal", "pass_reworded", "pass_no_claim"]
        self.assertLess(M.macro_f1(gold, pred), 1.0)
        b = M.binary(gold, [False, True, False, False])
        self.assertAlmostEqual(b["recall_noncompliant"], 0.5)
        self.assertEqual(b["false_block_authorised"], 0.0)

    def test_bootstrap_brackets_point_estimate(self):
        xs = [1] * 90 + [0] * 10
        lo, hi = M.bootstrap(xs, lambda s: sum(s) / len(s), n=500)
        self.assertLess(lo, 0.9)
        self.assertGreater(hi, 0.9)


if __name__ == "__main__":
    unittest.main()
