import json
import shutil
import unittest
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from biowitness import certificate, evaluate
from biowitness.__main__ import main, verify
from biowitness.engine import NO, UNKNOWN, YES
from biowitness.library import changes


class LibraryTests(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.study = self.root / "library.json"
        (self.root / "counts").mkdir()
        self.raw = self.root / "counts" / "stats.json"
        self.data = {
            "a": -0.1,
            "b": -0.15,
            "gain": [-0.2, 0.6],
            "test": {"p_value": 0.02, "logrank_z": 1.99},
        }
        self.spec = {
            "version": 2,
            "release": "trial-1",
            "sources": [
                {
                    "id": "counts",
                    "kind": "snapshot",
                    "url": "https://example.org/statistics",
                    "assumptions": ["Test fixture."],
                }
            ],
            "claims": [
                {"id": "overall", "statement": "Both tests", "all_of": ["a", "b"]},
                {
                    "id": "a",
                    "source": "counts",
                    "statement": "a exceeds b",
                    "greater": ["a", "b"],
                },
                {
                    "id": "b",
                    "source": "counts",
                    "statement": "test",
                    "survival": "test",
                },
                {
                    "id": "edge",
                    "source": "counts",
                    "statement": "interval positive",
                    "interval_above_zero": "gain",
                },
            ],
        }
        self.save()

    def save(self):
        raw = json.dumps(self.data).encode()
        self.raw.write_bytes(raw)
        self.spec["sources"][0]["files"] = {"stats.json": sha256(raw).hexdigest()}
        self.study.write_text(json.dumps(self.spec))

    def test_dependency_recalculation(self):
        old = evaluate(self.study)
        self.assertEqual(old["results"]["overall"]["verdict"], YES)
        self.assertEqual(old["results"]["edge"]["verdict"], UNKNOWN)
        oldpath = self.root / "old.json"
        oldpath.write_text(json.dumps(old))
        self.spec["release"] = "trial-2"
        self.data["test"]["logrank_z"] = -1.99
        self.save()
        new = evaluate(self.study)
        self.assertEqual(new["results"]["overall"]["verdict"], NO)
        self.assertTrue(new["results"]["overall"]["mixed"])
        diff = changes(oldpath, new)
        self.assertEqual(set(diff["changed"]), {"b", "overall"})
        self.assertEqual(diff["changed_sources"], ["counts"])
        self.assertEqual(diff["changed"]["overall"]["from"], YES)
        self.assertEqual(diff["changed"]["overall"]["to"], NO)

    def test_cli_diff(self):
        prior = self.root / "report.json"
        prior.write_text(json.dumps(evaluate(self.study)))
        output = StringIO()
        with redirect_stdout(output):
            code = main(
                [
                    str(self.study),
                    "--against",
                    str(prior),
                    "--withdraw",
                    "a",
                    "--require",
                    "overall",
                    "--json",
                ]
            )
        self.assertEqual(code, 1)
        r = json.loads(output.getvalue())
        self.assertEqual(r["diff"]["changed"]["overall"]["to"], UNKNOWN)
        self.assertEqual(r["results"]["a"]["before_withdrawal"], YES)

    def test_digest_and_unknown_fields(self):
        self.raw.write_text("[]")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            evaluate(self.study)
        self.data.pop("a")
        self.save()
        with self.assertRaisesRegex(ValueError, "unknown metric"):
            evaluate(self.study)

    def test_boundary_and_missing(self):
        for p in (None, 0.05, 0.51):
            self.data["test"]["p_value"] = p
            self.data["test"]["logrank_z"] = 1.99 if p is not None else None
            self.save()
            self.assertEqual(evaluate(self.study)["results"]["b"]["verdict"], UNKNOWN)

    def test_bad_inputs(self):
        for bad in (True, -0.1, 1.1, "NaN"):
            self.data["test"]["p_value"] = bad
            self.save()
            with self.assertRaises(ValueError):
                evaluate(self.study)

    @unittest.skipUnless(shutil.which("lean"), "requires Lean")
    def test_lean(self):
        verify(certificate(evaluate(self.study)))
        self.data["a"] = -1
        self.data["gain"] = [-0.5, -0.1]
        self.data["test"]["logrank_z"] = -2
        self.save()
        r = evaluate(self.study)
        verify(certificate(r))
        r["results"]["b"]["verdict"] = YES
        with self.assertRaisesRegex(RuntimeError, "Lean rejected"):
            verify(certificate(r))
