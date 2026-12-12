"""Commands for local projects and the public findings registry."""

import argparse
import csv
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from . import __version__, certificate, evaluate
from .registry import ATLAS, lookup, prepare, reproduce


def scaffold(root):
    root.mkdir()
    data = b"value\n" + b"1\n" * 18 + b"0\n" * 2
    (root / "observations.csv").write_bytes(data)
    (root / ".gitattributes").write_bytes(
        b"*.csv -text\n*.json -text\n*.fat text eol=lf\n"
    )
    (root / "study.fat").write_text(
        f'''study
assume "These are synthetic, independent binary observations."

source demo
  url "https://github.com/IMNOTAKAU/fat"
  file "observations.csv" sha256 "{sha256(data).hexdigest()}"

claim majority
  from demo
  share(value >= 1) > 50% minimum 15
''',
        encoding="utf-8",
        newline="\n",
    )


def dispatch(argv):
    command = argv[0]
    parser = argparse.ArgumentParser(prog="fat " + command)
    if command == "init":
        parser.add_argument("directory", type=Path)
    if command == "publish":
        parser.add_argument("study", nargs="?", default="study.fat", type=Path)
        parser.add_argument("--title", help="short public research question")
        parser.add_argument("--focus", help="primary claim ID (optional for one claim)")
        parser.add_argument(
            "--submit",
            action="store_true",
            help="open a public submission with GitHub CLI",
        )
    if command == "reproduce":
        parser.add_argument("id", help="Atlas ID, e.g. FAT-000003")
        parser.add_argument("--local", type=Path, help="read inputs from this checkout")
        parser.add_argument(
            "--record",
            type=Path,
            help="use an offline Atlas record instead of the network",
        )
        parser.add_argument("--json", action="store_true")
    if command in ("reproduce", "doctor"):
        parser.add_argument("--lean", action="store_true", help="require a Lean check")
    args = parser.parse_args(argv[1:])
    try:
        if command == "init":
            scaffold(args.directory)
            print(
                f'Created {args.directory}. Run fat run "{args.directory / "study.fat"}"'
            )
            return 0
        if command == "publish":
            path = args.study
            focus = args.focus
            if not focus:
                claims = evaluate(path)["results"]
                if len(claims) != 1:
                    raise ValueError("select a primary claim with --focus ID")
                focus = next(iter(claims))
            record = prepare(path, args.title or path.resolve().parent.name, focus)
            payload = json.dumps(record, indent=2)
            if args.submit:
                reproduce(record)
                subprocess.run(
                    [
                        "gh",
                        "issue",
                        "create",
                        "--repo",
                        ATLAS,
                        "--title",
                        "Submission · " + record["title"],
                        "--body-file",
                        "-",
                    ],
                    input=("```json\n" + payload + "\n```\n").encode(),
                    check=True,
                )
            else:
                print(payload)
            return 0
        from .__main__ import display, verify

        if command == "doctor":
            with TemporaryDirectory() as tmp:
                path = Path(tmp) / "example"
                scaffold(path)
                report = evaluate(path / "study.fat")
                if report["results"]["majority"]["verdict"] != "supported":
                    raise RuntimeError("unexpected self-test result")
                print(
                    f"Fat {__version__} | Python {sys.version.split()[0]} | 18/20 supported | OK"
                )
        else:
            record = (
                json.loads(args.record.read_bytes()) if args.record else lookup(args.id)
            )
            if not isinstance(record, dict) or record.get("id") != args.id:
                raise ValueError("Atlas ID mismatch")
            report = reproduce(record, args.local)
            print(f"{args.id} · study and report hashes match", file=sys.stderr)
        if args.lean:
            verify(certificate(report))
            print("Lean checked the verdicts.", file=sys.stderr)
        if command == "reproduce":
            if args.json:
                print(json.dumps(report, indent=2, allow_nan=False))
            else:
                display(report)
        return 0
    except (
        ValueError,
        OSError,
        csv.Error,
        RuntimeError,
        subprocess.SubprocessError,
    ) as exc:
        print(f"fat: {exc}", file=sys.stderr)
        return 2
