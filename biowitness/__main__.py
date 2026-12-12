"""Command-line replay and Lean checking."""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from . import certificate, evaluate
from .history import replay


def verify(code):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "Replay.lean"
        path.write_text(code, encoding="utf-8")
        proc = subprocess.run(
            ["lean", str(path)],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        expected = code.count("#print axioms claim")
        checked = sum(
            line.startswith("'claim")
            and line.endswith(
                ("does not depend on any axioms", "depends on axioms: [propext]")
            )
            for line in proc.stdout.splitlines()
        )
        if (
            proc.returncode
            or not expected
            or checked != expected
            or "sorryAx" in proc.stdout
        ):
            raise RuntimeError(
                f"Lean rejected the certificate\n{proc.stdout}{proc.stderr}"
            )


def display(report):
    for assumption in report["assumptions"]:
        print("Assumption:", assumption)
    for key, result in report["results"].items():
        rule = result["rule"]
        if "all_of" in rule:
            detail = "all of " + ", ".join(rule["all_of"])
            if result["mixed"]:
                detail += " (mixed evidence)"
        else:
            detail = f"{result['hits']}/{result['n']}  "
            if result["interval"]:
                lo, hi = result["interval"]
                detail += f"[{lo:.1%}, {hi:.1%}]  "
            detail += (
                f"{rule['column']} >= {rule['at_least']}, share > {rule['above_pct']}%"
            )
            if result["missing"]:
                detail += f"  excluded {len(result['missing'])} missing"
            if result["n"] < rule["min_n"]:
                detail += "  below minimum sample"
        if key in report["withdrawn"]:
            detail = "withdrawn | " + detail
        print(f"{result['verdict']:14} {key}  {detail}")
    if "history" in report:
        history = report["history"]
        print(
            f"\nHistorical replay: {len(history['pairs'])} pairs, "
            f"{history['unresolved']} unresolved later outcomes"
        )
        for method, counts in history["summary"].items():
            print(method, " | ".join(f"{v} {k}" for k, v in counts.items()))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Replay a BioWitness v1 study.")
    parser.add_argument("study", type=Path)
    parser.add_argument(
        "--json", action="store_true", help="emit a full machine-readable report"
    )
    parser.add_argument(
        "--lean", action="store_true", help="run Lean on the generated certificate"
    )
    parser.add_argument(
        "--replay-by",
        metavar="YEAR_COLUMN",
        help="compare matched cohorts in consecutive observed years",
    )
    parser.add_argument(
        "--save-lean", type=Path, metavar="NEW_FILE", help="save standalone Lean source"
    )
    parser.add_argument(
        "--withdraw",
        action="append",
        default=[],
        metavar="ID",
        help="treat a claim as inconclusive and propagate the change",
    )
    parser.add_argument(
        "--require",
        action="append",
        default=[],
        metavar="ID",
        help="exit 1 unless this claim is supported",
    )
    args = parser.parse_args(argv)
    try:
        report = evaluate(args.study, args.withdraw)
        if args.replay_by:
            report["history"] = replay(report, args.replay_by)
        for key in args.require:
            if key not in report["results"]:
                raise ValueError(f"unknown required claim: {key}")
        if args.lean or args.save_lean:
            code = certificate(report)
            if args.lean:
                verify(code)
                print("Lean checked the claim verdicts.", file=sys.stderr)
            if args.save_lean:
                with args.save_lean.open("x", encoding="utf-8", newline="\n") as f:
                    f.write(code)
        if args.json:
            print(json.dumps(report, indent=2, allow_nan=False))
        else:
            display(report)
        return int(
            any(report["results"][k]["verdict"] != "supported" for k in args.require)
        )
    except (ValueError, OSError, csv.Error, RuntimeError) as error:
        print(f"biowitness: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
