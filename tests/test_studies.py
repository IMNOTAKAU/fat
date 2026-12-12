import unittest
from collections import Counter
from pathlib import Path

from biowitness import evaluate
from biowitness.engine import NO, UNKNOWN, YES


class PublicLibrary(unittest.TestCase):
    study = Path(__file__).resolve().parents[1] / "studies" / "library.json"

    def test_public_questions(self):
        report = evaluate(self.study)
        states = {k: v["verdict"] for k, v in report["results"].items()}
        self.assertEqual(Counter(states.values()), {YES: 33, NO: 3, UNKNOWN: 12})
        self.assertEqual(states["rp-score"], YES)
        self.assertEqual(states["rp-consistent"], NO)
        self.assertEqual(states["rp-gain"], UNKNOWN)
        self.assertEqual(states["itp-both-sexes"], YES)
        self.assertEqual(states["itp-m-robust"], YES)
        self.assertEqual(states["itp-f-robust"], UNKNOWN)
        self.assertEqual(states["itp-aca-2009-f-omit-ut"], UNKNOWN)
        self.assertEqual(states["itp-aca-2013-f-omit-ut"], YES)

    def test_withdrawal_is_distinct_from_site_exclusion(self):
        results = evaluate(self.study, withdraw=["itp-aca-2009-f"])["results"]
        self.assertEqual(results["itp-both-sexes"]["verdict"], UNKNOWN)
        self.assertEqual(results["itp-f-both"]["verdict"], UNKNOWN)
        self.assertEqual(results["itp-m-both"]["verdict"], YES)
        self.assertEqual(results["itp-aca-2009-f-omit-um"]["verdict"], YES)
        self.assertEqual(results["rp-smaller"]["verdict"], YES)
