import json
import shutil
import unittest
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from biowitness import certificate, evaluate
from biowitness.__main__ import main, verify
from biowitness.engine import NO, UNKNOWN, YES, classify, interval
from biowitness.history import replay

DEMO = Path(__file__).resolve().parents[1] / "examples" / "penguins" / "study.json"


class DataTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "study.json"
        self.csv = self.file.with_name("counts.csv")
        self.csv.write_bytes(
            b"year,mass\n" + b"2007,10.00\n" * 10 + b"2007,NA\n2008,9.999999\n"
        )
        self.rule = {
            "id": "a",
            "where": {"year": "2007"},
            "source": "birds",
            "column": "mass",
            "at_least": "10",
            "above_pct": 50,
            "min_n": 10,
        }
        self.spec = {
            "version": 1,
            "assumptions": ["One record per bird."],
            "sources": [
                {
                    "id": "birds",
                    "file": "counts.csv",
                    "url": "https://example.org/d",
                    "sha256": sha256(self.csv.read_bytes()).hexdigest(),
                }
            ],
            "claims": [
                {"id": "c", "all_of": ["b"]},
                {"id": "b", "all_of": ["a"]},
                self.rule,
            ],
        }

    def run_spec(self, withdraw=()):
        self.file.write_text(json.dumps(self.spec), encoding="utf-8")
        return evaluate(self.file, withdraw)["results"]

    def test_decimal_cutoff_and_exclusions(self):
        self.rule["where"] = {}
        r = self.run_spec()["a"]
        self.assertEqual((r["hits"], r["n"], r["missing"]), (10, 11, [11]))
        self.assertEqual(r["records"][-1], 12)

    def test_unsupported_inputs(self):
        for k, v in [
            ("where", {"typo": "2007"}),
            ("source", "ghost"),
            ("above_pct", True),
            ("at_least", "1e2"),
            ("at_least", "NaN"),
            ("above_pct", 100),
            ("min_n", 0),
            ("column", "year"),
            ("extra", 1),
        ]:
            with self.subTest(k=k, v=v), self.assertRaises(ValueError):
                self.spec["claims"][-1] = {**self.rule, k: v}
                self.run_spec()

    def test_missing_data(self):
        self.rule["where"] = {"year": "2020"}
        r = self.run_spec()["a"]
        self.assertEqual((r["verdict"], r["interval"]), (UNKNOWN, None))

    def test_small_sample(self):
        self.rule["min_n"] = 11
        self.assertEqual(self.run_spec()["a"]["verdict"], UNKNOWN)

    def test_withdrawal_propagates(self):
        self.assertEqual(self.run_spec()["c"]["verdict"], YES)
        changed = self.run_spec(["a"])
        self.assertEqual(changed["a"]["before_withdrawal"], YES)
        self.assertEqual(changed["c"]["verdict"], UNKNOWN)
        self.assertEqual(self.run_spec()["c"]["verdict"], YES)

    def test_unknown_withdrawal(self):
        with self.assertRaisesRegex(ValueError, "unknown withdrawal"):
            self.run_spec(["typo"])

    def test_dag_validation(self):
        for deps in [["c"], ["typo"], ["a", "a"], []]:
            with self.subTest(deps=deps), self.assertRaises(ValueError):
                self.spec["claims"][1]["all_of"] = deps
                self.run_spec()

    def test_duplicate_id(self):
        self.spec["claims"].append(self.rule)
        with self.assertRaisesRegex(ValueError, "duplicate claim"):
            self.run_spec()

    def test_duplicate_json_key(self):
        self.file.write_text('{"version":1, "version":1}')
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            evaluate(self.file)

    def test_hash_mismatch(self):
        self.csv.write_bytes(self.csv.read_bytes() + b"2007,0\n")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.run_spec()

    def test_malformed_csv(self):
        for raw in [b"year,year\n", b"year,mass\n2007\n", b"year,mass\n2007,NaN\n"]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.csv.write_bytes(raw)
                self.spec["sources"][0]["sha256"] = sha256(raw).hexdigest()
                self.run_spec()

    def test_no_external_files(self):
        self.spec["sources"][0]["file"] = "../counts.csv"
        with self.assertRaisesRegex(ValueError, "local CSV"):
            self.run_spec()

    def test_backtest_reversal(self):
        self.csv.write_bytes(self.csv.read_bytes() + b"2008,1\n" * 10)
        self.spec["sources"][0]["sha256"] = sha256(self.csv.read_bytes()).hexdigest()
        self.spec["claims"].append(
            {**self.rule, "id": "later", "where": {"year": "2008"}}
        )
        result = replay({"results": self.run_spec(), "withdrawn": []}, "year")
        self.assertEqual(result["summary"]["score_rule"]["disagreements"], 1)

    def test_duplicate_year(self):
        self.spec["claims"].append({**self.rule, "id": "other"})
        with self.assertRaisesRegex(ValueError, "duplicate cohort"):
            replay({"results": self.run_spec()}, "year")


class ReplayTests(unittest.TestCase):
    def test_exact_boundary(self):
        self.assertEqual(classify(12, 16, 50, 1), UNKNOWN)
        self.assertEqual(classify(4, 16, 50, 1), UNKNOWN)
        self.assertEqual(classify(13, 16, 50, 1), YES)
        self.assertEqual(classify(3, 16, 50, 1), NO)

    def test_score_matches_wilson_away_from_rounding(self):
        for n in range(1, 81):
            for k in range(n + 1):
                lo, hi = interval(k, n)
                for pct in [10, 25, 50, 73, 90]:
                    p = pct / 100
                    if p not in (lo, hi):
                        expected = YES if p < lo else NO if p > hi else UNKNOWN
                        self.assertEqual(classify(k, n, pct, 1), expected)

    def test_demo(self):
        report = evaluate(DEMO)
        r = report["results"]
        self.assertTrue(r["all-species-every-year"]["mixed"])
        self.assertEqual(r["gentoo-every-year"]["verdict"], YES)
        self.assertEqual(r["adelie-every-year"]["verdict"], NO)
        self.assertEqual(r["chinstrap-2008"]["verdict"], UNKNOWN)
        self.assertEqual(sum(v.get("n", 0) for v in r.values()), 342)
        hist = replay(report, "year")
        self.assertEqual((len(hist["pairs"]), hist["unresolved"]), (6, 1))
        self.assertEqual(hist["summary"]["score_rule"]["matches"], 4)
        self.assertEqual(hist["summary"]["raw_share"]["matches"], 5)

    def test_deterministic(self):
        self.assertEqual(certificate(evaluate(DEMO)), certificate(evaluate(DEMO)))

    def test_json_and_exit_codes(self):
        out = StringIO()
        with redirect_stdout(out), redirect_stderr(StringIO()):
            self.assertEqual(
                main([str(DEMO), "--json", "--require", "gentoo-every-year"]), 0
            )
            self.assertEqual(len(json.loads(out.getvalue())["results"]), 13)
            self.assertEqual(main([str(DEMO), "--require", "chinstrap-2008"]), 1)
            self.assertEqual(main([str(DEMO), "--require", "typo"]), 2)

    def test_protect_existing_files(self):
        with (
            TemporaryDirectory() as tmp,
            redirect_stdout(StringIO()),
            redirect_stderr(StringIO()),
        ):
            dest = Path(tmp) / "file.lean"
            dest.write_text("existing")
            self.assertEqual(main([str(DEMO), "--save-lean", str(dest)]), 2)
            self.assertEqual(dest.read_text(), "existing")


@unittest.skipUnless(shutil.which("lean"), "requires Lean")
class LeanTests(unittest.TestCase):
    def test_actual_and_withdrawn(self):
        verify(certificate(evaluate(DEMO)))
        verify(certificate(evaluate(DEMO, ["gentoo-2008"])))

    def test_tampered_verdict_rejected(self):
        report = evaluate(DEMO)
        report["results"]["gentoo-2007"]["verdict"] = NO
        with self.assertRaisesRegex(RuntimeError, "Lean rejected"):
            verify(certificate(report))

    def test_tampered_parent_rejected(self):
        report = evaluate(DEMO)
        report["results"]["chinstrap-every-year"]["verdict"] = YES
        with self.assertRaisesRegex(RuntimeError, "Lean rejected"):
            verify(certificate(report))
