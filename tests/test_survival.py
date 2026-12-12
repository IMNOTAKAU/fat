import math
import unittest

from biowitness.survival import compare, stratified


class SurvivalTests(unittest.TestCase):
    a = ((2, True), (4, True), (4, True), (9, True), (4, False), (10, False))
    b = ((1, True), (2, True), (2, True), (4, True), (7, True), (3, False))

    def test_ties_and_censoring(self):
        # Independent reference: scipy.stats.logrank and ecdf with CensoredData.
        # scipy reports observed minus expected, opposite to our convention.
        d = compare(self.a, self.b)
        self.assertAlmostEqual(d["logrank_z"], 1.6019866064932693)
        self.assertAlmostEqual(d["p_value"], 0.10915857126318342)
        self.assertEqual((d["treated_median"], d["control_median"]), (4, 2))
        self.assertEqual((d["treated_events"], d["control_events"]), (4, 5))
        self.assertEqual(d["delta_pct"], 100)

    def test_stratum_scores_add_before_normalization(self):
        a, b = self.a, self.b
        two = stratified([(a, b), (a, b)])
        self.assertAlmostEqual(
            two["logrank_z"], math.sqrt(2) * compare(a, b)["logrank_z"]
        )
        self.assertEqual(stratified([(a, b), (b, a)])["p_value"], 1)
        self.assertEqual(
            stratified([(a, b), ([(1, False)], [(1, False)])])["p_value"],
            compare(a, b)["p_value"],
        )

    def test_unreached_median(self):
        d = compare([(3, False), (4, False)], self.b)
        self.assertIsNone(d["treated_median"])
        self.assertIsNone(d["delta_pct"])
        self.assertIsNotNone(d["p_value"])

    def test_no_information(self):
        d = compare([(0, True)], [(0, True)])
        self.assertIsNone(d["p_value"])
        self.assertIsNone(d["logrank_z"])
        self.assertIsNone(d["delta_pct"])

    def test_bad_data(self):
        for bad in [
            [],
            [(1, 1)],
            [(-1, True)],
            [(math.inf, True)],
            [(math.nan, False)],
        ]:
            with self.assertRaises(ValueError):
                compare(bad, self.b)
        with self.assertRaises(ValueError):
            stratified([])
