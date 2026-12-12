import csv
import json
import tempfile
import unittest
from pathlib import Path

from biowitness.cancer import _predict, _prepare, _scores, run

STUDY = Path(__file__).resolve().parents[1] / "studies" / "cancer"


class CancerBenchmark(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run(STUDY)
        cls.predictions = cls.report["predictions"]

    def test_published_table_one(self):
        counts = self.report["counts"]
        self.assertEqual(
            (
                counts["all_papers"],
                counts["all_experiments"],
                counts["all_effects"],
                counts["replication_rows"],
            ),
            (23, 50, 158, 188),
        )
        self.assertEqual(
            self.report["excluded"],
            {"representative_image": 35, "original_null": 22, "missing_pair": 4},
        )
        self.assertEqual(
            (counts["papers"], counts["positive"], counts["smaller"]), (19, 97, 94)
        )
        self.assertEqual(
            (
                counts["significant_same_direction"],
                counts["nonsignificant"],
                counts["significant_opposite_direction"],
            ),
            (42, 48, 7),
        )
        self.assertEqual(sum(r["replicates"] for r in self.predictions), 112)
        self.assertEqual(len({r["id"] for r in self.predictions}), 97)
        self.assertEqual(sum(r["original_p"] > 0.05 for r in self.predictions), 7)
        self.assertAlmostEqual(self.report["median_original_smd"], 2.955051)
        self.assertAlmostEqual(self.report["median_replication_smd"], 0.4258394)

    def test_report_replays(self):
        self.assertEqual(
            json.loads(json.dumps(self.report, allow_nan=False)), run(STUDY)
        )

    def test_wrong_source_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "effects.csv").write_bytes(b"wrong data")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                run(Path(tmp))

    def test_published_comparison_detects_disagreement(self):
        with (STUDY / "effects.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        rows[0]["published_p"] = "0.01"
        with self.assertRaisesRegex(ValueError, "author effect-level audit"):
            _prepare(rows)

    def test_sign_and_transformed_values(self):
        negative = [
            r
            for r in self.predictions
            if r["status"] == "significant_opposite_direction"
        ]
        self.assertTrue(
            all(r["replication_estimate"] < 0 and not r["success"] for r in negative)
        )
        hrs = [
            r
            for r in self.predictions
            if r["scale_before_conversion"] == "Hazard ratio"
        ]
        self.assertEqual(len(hrs), 6)
        hr = next(r for r in hrs if r["id"] == "19.2.1")
        self.assertAlmostEqual(hr["replication_estimate"], 0.247830780338513)
        self.assertEqual(hr["success"], 1)

    def test_alternative_standard_errors(self):
        changed = {
            r["id"]
            for r in self.predictions
            if r["unadjusted_se_success"] != r["success"]
        }
        self.assertEqual(changed, {"9.2.4", "48.1.1"})
        self.assertEqual(self.report["counts"]["unadjusted_se_same_direction"], 40)
        self.assertAlmostEqual(
            self.report["unadjusted_se_sensitivity"]["model_brier"], 0.25510447
        )

    def test_no_held_out_outcome_leakage(self):
        for held in {r["paper"] for r in self.predictions}:
            altered = [
                {
                    **r,
                    "success": 1 - r["success"],
                    "replication_p": 1,
                    "replication_estimate": 0,
                }
                if r["paper"] == held
                else r
                for r in self.predictions
            ]
            original = [
                r["probabilities"] for r in self.predictions if r["paper"] == held
            ]
            current = [
                r["probabilities"] for r in _predict(altered) if r["paper"] == held
            ]
            self.assertEqual(original, current)

    def test_paper_weighting(self):
        sample = [
            {"paper": "a", "original_n": 12, "original_p": 0.1, "success": 1},
            {"paper": "b", "original_n": 12, "original_p": 0.1, "success": 0},
        ]
        duplicated = _scores(_predict(sample + sample[:1] * 5))
        for method, score in _scores(_predict(sample)).items():
            self.assertAlmostEqual(score, duplicated[method])
        self.assertAlmostEqual(_predict(sample)[0]["probabilities"]["baseline"], 1 / 3)

    def test_brier_and_delete_paper_interval(self):
        b = self.report["benchmark"]
        self.assertAlmostEqual(b["model_brier"], 0.242305374)
        self.assertAlmostEqual(b["p_only_brier"], 0.250862474)
        self.assertAlmostEqual(b["baseline_brier"], 0.269389329)
        self.assertAlmostEqual(b["improvement"], b["baseline_brier"] - b["model_brier"])
        self.assertAlmostEqual(b["jackknife_lower"], -0.040376342)
        self.assertAlmostEqual(b["jackknife_upper"], 0.094544252)
