import copy
import json
import unittest

from claimsgate.cli import _regressions
from claimsgate.register import ROOT


class StrictGuardTest(unittest.TestCase):
    def setUp(self):
        self.first = json.loads((ROOT / "results" / "eval_test3_first_run.json").read_text())

    def test_same_numbers_pass(self):
        self.assertEqual(_regressions("test3", self.first), [])

    def test_worse_recall_fails(self):
        r = copy.deepcopy(self.first)
        r["gate"]["recall_noncompliant"] -= 0.01
        self.assertTrue(any("recall" in m for m in _regressions("test3", r)))

    def test_more_false_blocks_fails(self):
        r = copy.deepcopy(self.first)
        r["gate"]["false_block_authorised"] += 0.01
        self.assertTrue(any("false-block" in m for m in _regressions("test3", r)))

    def test_dev_needs_targets(self):
        r = copy.deepcopy(self.first)
        r["targets_met"] = False
        self.assertEqual(len(_regressions("dev", r)), 1)


if __name__ == "__main__":
    unittest.main()
