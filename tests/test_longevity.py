import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from biowitness.longevity import run

DATA = Path(__file__).resolve().parents[1] / "studies" / "longevity"


class LongevityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run(DATA)
        cls.rows = cls.report["comparisons"]

    def test_complete_cohorts(self):
        self.assertEqual(len(self.rows), 16)
        self.assertEqual(self.report["subjects"], 1778)
        self.assertEqual(self.report["events"], 1682)
        self.assertEqual(self.report["censored"], 96)
        for key, row in self.rows.items():
            if row["site"] == "all":
                for metric in [
                    "treated_n",
                    "control_n",
                    "treated_events",
                    "control_events",
                ]:
                    total = sum(
                        self.rows[f"{key}-{site}"][metric]
                        for site in ("tjl", "um", "ut")
                    )
                    self.assertEqual(total, row[metric])

    def test_stratified_results(self):
        # Two-sided chi-square values cross-checked with statsmodels.survdiff.
        for suffix, p, n_sites in [
            ("2009-f", 0.00480890705, 1),
            ("2009-m", 1.081248e-11, 2),
            ("2013-f", 0.00271371262, 1),
            ("2013-m", 6.451636e-9, 3),
        ]:
            with self.subTest(suffix=suffix):
                row = self.rows[f"itp-aca-{suffix}"]
                self.assertEqual(row["strata"], 3)
                self.assertAlmostEqual(row["p_value"] / p, 1.0, places=5)
                self.assertGreater(row["logrank_z"], 0)
                self.assertEqual(row["sites_supported"], n_sites)

    def test_withdrawal_recomputes_test(self):
        female = self.rows["itp-aca-2009-f"]
        self.assertEqual(female["strongest_site"], "ut")
        self.assertFalse(female["robust_to_site_removal"])
        result = female["leave_one_site_out"]["ut"]
        self.assertEqual(result["strata"], 2)
        self.assertAlmostEqual(result["p_value"], 0.0583377739)
        for suffix in ("2009-m", "2013-m", "2013-f"):
            self.assertTrue(self.rows[f"itp-aca-{suffix}"]["robust_to_site_removal"])

    def test_2009_jackson_female_control_discrepancy(self):
        row = self.rows["itp-aca-2009-f-tjl"]
        self.assertEqual((row["control_n"], row["control_events"]), (96, 60))
        self.assertEqual((row["control_median"], row["treated_median"]), (908, 911))

    def test_changed_extract_fails_closed(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "c2009.csv").write_bytes((DATA / "c2009.csv").read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                run(root)
