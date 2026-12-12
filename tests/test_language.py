import json
import re
import shutil
import unittest
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from fat import compile_fat, evaluate
from fat.__main__ import main
from fat.history import replay

ROOT = Path(__file__).resolve().parents[1]
PENGUINS = ROOT / "examples/penguins/study.fat"
FATLIB = ROOT / "studies/fatlib.fat"

SIMPLE = r"""
study  # trailing comment
assume "A # and a \"quote\"."
source table
  url "https://example.org/#data"
  file "data.csv" sha256 "digest"
claim heavy
  from table where "label #" = "a"
  share("mass g" >= 4.050) > 50% minimum 2
"""


class LanguageTests(unittest.TestCase):
    def test_guide_examples(self):
        guide = (ROOT / "docs/language.md").read_text(encoding="utf8")
        study, library = re.findall(r"```fat\n(.*?)```", guide, re.DOTALL)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copy(PENGUINS.parent / "penguins.csv", root)
            (root / "cancer").mkdir()
            shutil.copy(FATLIB.parent / "cancer/effects.csv", root / "cancer")
            path = root / "first.fat"
            path.write_text(study, encoding="utf8")
            self.assertEqual(evaluate(path)["results"]["both"]["verdict"], "supported")
            self.assertEqual(
                evaluate(path, ["second"])["results"]["both"]["verdict"], "inconclusive"
            )
            path.write_text(library, encoding="utf8")
            result = evaluate(path)["results"]["majority"]
            self.assertEqual(result["verdict"], "contradicted")
            self.assertEqual(
                result["metrics"], {"count": 42, "total": 97, "percent": 50}
            )

    def test_compilation_matches_both_json_definitions(self):
        for source in [PENGUINS, FATLIB]:
            with self.subTest(source=source):
                expected = json.loads(source.with_suffix(".json").read_bytes())
                compiled = compile_fat(source.read_text(encoding="utf8"))
                self.assertEqual(compiled, expected)
                out = StringIO()
                with redirect_stdout(out):
                    self.assertEqual(main([str(source), "--compile"]), 0)
                self.assertEqual(json.loads(out.getvalue()), expected)

    def test_same_evidence_distinct_source_hashes(self):
        for source, withdrawn in [
            (PENGUINS, "gentoo-2008"),
            (FATLIB, "itp-aca-2009-f"),
        ]:
            with self.subTest(source=source):
                native = evaluate(source, [withdrawn])
                legacy = evaluate(source.with_suffix(".json"), [withdrawn])
                if source == PENGUINS:
                    self.assertEqual(replay(native, "year"), replay(legacy, "year"))
                digest = native.pop("study_sha256")
                self.assertEqual(digest, sha256(source.read_bytes()).hexdigest())
                self.assertNotEqual(digest, legacy.pop("study_sha256"))
                self.assertEqual(native, legacy)

    def test_comments_escapes_and_exact_decimals(self):
        spec = compile_fat(SIMPLE)
        self.assertEqual(spec["assumptions"], ['A # and a "quote".'])
        self.assertEqual(spec["sources"][0]["url"], "https://example.org/#data")
        rule = spec["claims"][0]
        self.assertEqual(rule["where"], {"label #": "a"})
        self.assertEqual(rule["column"], "mass g")
        self.assertEqual(rule["at_least"], "4.050")

    def test_snapshot_literals_forward_references_and_pinning(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "panel" / "observations.json"
            data.parent.mkdir()
            data.write_bytes(b'{"gain":-0.1, "share":3, "2026":1}')
            digest = sha256(data.read_bytes()).hexdigest()
            code = f'''fatlib "pilot"
source panel using snapshot
  url "https://example.org/data"
  file "observations.json" sha256 "{digest}"
  assume "Published observations."
claim both "Both comparisons" all(first,
    second)
claim first "Compare against a negative value" from panel gain > -0.2
claim second "Compare against a named field" from panel 2e0 > "2026"
claim third "Reserved word" from panel "share" > 2.5
'''
            study = root / "demo.fat"
            study.write_text(code, encoding="utf-8-sig")
            results = evaluate(study)["results"]
            self.assertEqual(results["both"]["verdict"], "supported")
            self.assertEqual(results["third"]["metrics"], [3, 2.5])
            data.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                evaluate(study)
            with self.assertRaisesRegex(ValueError, "duplicate file"):
                compile_fat(
                    code.replace(
                        "  assume", '  file "observations.json" sha256 "x" assume'
                    )
                )
            with self.assertRaisesRegex(ValueError, "finite"):
                compile_fat(code.replace("2.5", "1e999"))

    def test_invalid_syntax_reports_location(self):
        for original, bad in [
            ("study", "studies"),
            ('"a"', r'"\q"'),
            ('"a"', '"a" and "label #" = "b"'),
            ('"a"', '"unterminated'),
            ("4.050", "-1"),
            ("4.050", "1e3"),
            ("50%", "50.5%"),
            (">=", ">"),
            ("minimum 2", "minimum"),
            ("minimum 2", "minimum 2 @"),
            ("minimum 2", "minimum 2 garbage"),
            ("claim heavy", "claim BadName"),
            ("from table", "all() from table"),
        ]:
            with (
                self.subTest(bad=bad),
                self.assertRaisesRegex(ValueError, r"^demo.fat:\d+:\d+:"),
            ):
                compile_fat(SIMPLE.replace(original, bad), "demo.fat")

    def test_cli_reports_syntax_error_before_io(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.fat"
            path.write_text("study\n  assume unquoted\n", encoding="utf8")
            err = StringIO()
            with redirect_stderr(err):
                self.assertEqual(main([str(path)]), 2)
            self.assertIn(
                "demo.fat:2:10: expected a double-quoted string", err.getvalue()
            )

    def test_compile_does_not_read_data_or_ignore_requested_checks(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.fat"
            path.write_text(SIMPLE, encoding="utf8")
            with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                self.assertEqual(main([str(path), "--compile"]), 0)
                for arg in [
                    ["--json"],
                    ["--lean"],
                    ["--require", "heavy"],
                    ["--withdraw", "heavy"],
                ]:
                    self.assertEqual(main([str(path), "--compile", *arg]), 2)
                self.assertEqual(
                    main([str(PENGUINS.with_suffix(".json")), "--compile"]), 2
                )

    def test_graph_validation_runs_on_native_input(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "data.csv"
            data.write_bytes(b"label #,mass g\na,4.05\n")
            text = SIMPLE.replace("digest", sha256(data.read_bytes()).hexdigest())
            study = root / "demo.fat"
            for tail, error in [
                ("claim a all(b) claim b all(a)", "cycle"),
                ("claim a all(unknown)", "unknown dependency"),
                ("claim heavy all(a)", "duplicate claim"),
                ("claim a all(heavy, heavy)", "distinct dependencies"),
            ]:
                study.write_text(text + tail, encoding="utf8")
                with self.subTest(tail=tail), self.assertRaisesRegex(ValueError, error):
                    evaluate(study)
