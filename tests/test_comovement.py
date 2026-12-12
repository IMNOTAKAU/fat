import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from fat import evaluate
from fat.comovement import read, restricted_mean, run, score

STUDY = Path(__file__).resolve().parents[1] / "studies/comovement.fat"


class ControlSurvivalTests(unittest.TestCase):
    def test_ties_and_horizon(self):
        # At 2 days one dies and one leaves. Survival is 2/3 until day 5.
        self.assertAlmostEqual(
            restricted_mean([(2, True), (2, False), (5, True)], 4), 2 + 4 / 3
        )
        self.assertEqual(restricted_mean([(6, True), (8, True)], 10), 7)
        self.assertEqual(restricted_mean([(1000, False)]), 1000)
        with self.assertRaisesRegex(ValueError, "follow-up"):
            restricted_mean([(700, False)])
        self.assertIsNone(score([(0, 3), (0, -3)])["r"])

    def test_missing_and_duplicate_rows(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "controls.csv"
            row = "2021,UT,f,one,800,dead\n"
            path.write_text("year,site,sex,id,days,status\n" + row, encoding="ascii")
            with self.assertRaisesRegex(ValueError, "incomplete history"):
                run(path.parent)
            with path.open("a", encoding="ascii") as f:
                f.write(row)
            with self.assertRaisesRegex(ValueError, "duplicate mouse"):
                read(path)

    def test_historical_and_later_years(self):
        report = evaluate(STUDY)
        data = report["studies"]["comovement"]
        self.assertEqual(data["mice"], 10185)
        self.assertEqual(data["years"]["2021"], 594)
        self.assertAlmostEqual(data["baseline_days"]["UM"]["m"], 798.88834961)
        h = data["history"]
        self.assertAlmostEqual(h["r"], 0.368892739)
        self.assertEqual((h["agree"], h["pairs"]), (31, 48))
        self.assertAlmostEqual(min(h["omit_year"].values()), 0.300862093)
        self.assertAlmostEqual(min(h["omit_site"].values()), 0.315967415)
        self.assertAlmostEqual(h["omit_2018_2020"], 0.19883, places=5)
        self.assertAlmostEqual(h["permutation"]["two_sided_p"], 0.049, delta=0.005)
        self.assertAlmostEqual(data["test"]["2021"]["product"], -40.0945479584)
        self.assertAlmostEqual(data["test"]["2021"]["r"], -0.1563352096)
        self.assertIsNone(data["pooled_test_r"])
        self.assertEqual(
            {k: v["verdict"] for k, v in report["results"].items()},
            {
                "historical": "supported",
                "agreement": "supported",
                "check-2021": "contradicted",
                "check-2022": "inconclusive",
                "both-years": "contradicted",
            },
        )

    def test_later_year_cannot_change_training_estimates(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            rows = (
                (STUDY.parent / "comovement/controls.csv")
                .read_text(encoding="ascii")
                .splitlines()
            )
            additional = [
                r.replace("2021,", "2022,", 1) for r in rows if r.startswith("2021,")
            ]
            path = folder / "controls.csv"
            path.write_text("\n".join(rows + additional) + "\n", encoding="ascii")
            data = run(folder)
            self.assertAlmostEqual(data["history"]["r"], 0.368892739)
            self.assertAlmostEqual(data["pooled_test_r"], -0.1563352096)
            self.assertEqual(data["test"]["2022"]["status"], "observed")
