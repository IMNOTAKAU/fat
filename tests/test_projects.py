import json
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fat import compile_fat
from fat.__main__ import main
from fat.commands import scaffold
from fat.registry import prepare, reproduce


class Projects(unittest.TestCase):
    def test_cli(self):
        with (
            TemporaryDirectory() as tmp,
            redirect_stdout(StringIO()),
            redirect_stderr(StringIO()),
        ):
            root = Path(tmp) / "demo"
            self.assertEqual(main(["doctor"]), 0)
            self.assertEqual(main(["init", str(root)]), 0)
            self.assertEqual(main(["init", str(root)]), 2)
            self.assertEqual(
                main(["run", str(root / "study.fat"), "--require", "majority"]), 0
            )

    def test_portable_record(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "demo"

            def git(*args):
                subprocess.run(
                    ["git", "-C", tmp, *args], check=True, capture_output=True
                )

            scaffold(root)
            git("init", "-q")
            git("remote", "add", "origin", "https://github.com/owner/demo.git")
            git("add", ".")
            git(
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.com",
                "commit",
                "-qm",
                "demo",
            )
            path = root / "study.fat"
            output = StringIO()
            with (
                redirect_stdout(output),
                patch("fat.registry.fetch", side_effect=AssertionError),
            ):
                self.assertEqual(main(["publish", str(path)]), 0)
            record = json.loads(output.getvalue())
            self.assertEqual(record["study"], "demo/study.fat")
            self.assertEqual(record["repo"], "owner/demo")
            local = reproduce(record, tmp)
            with patch(
                "fat.registry.fetch",
                side_effect=lambda url: (root / url.split("/")[-1]).read_bytes(),
            ):
                self.assertEqual(reproduce(record), local)
            for field, value in [
                ("study", "../study.fat"),
                ("report_sha256", "0" * 64),
                ("revision", "main"),
                ("study_sha256", "a" * 64),
            ]:
                with self.subTest(field=field), self.assertRaises(ValueError):
                    reproduce({**record, field: value}, tmp)
            path.write_bytes(path.read_bytes() + b"# changed")
            with self.assertRaisesRegex(ValueError, "commit exact bytes"):
                prepare(path, "new", "majority")

    def test_optional_methods(self):
        spec = (
            Path(__file__).resolve().parents[1] / "examples/counts/study.fat"
        ).read_text()
        for module in ("Statistics", "Survival"):
            code = spec.replace("using snapshot", "using " + module.lower())
            with self.assertRaisesRegex(ValueError, "missing import"):
                compile_fat(code)
            self.assertEqual(
                compile_fat(f"import Fatlib.{module}\n" + code)["sources"][0]["kind"],
                module.lower(),
            )
        with self.assertRaises(ValueError):
            compile_fat("import random\n" + spec)
