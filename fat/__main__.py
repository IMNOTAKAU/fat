"""Command-line replay and Lean checking."""

import argparse
import csv
import json
import sys
from pathlib import Path

from . import certificate, compile_fat, evaluate


def verify(code):
    import subprocess
    import tempfile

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
    if report["version"] == 2:
        print("Fatlib", report["release"], "|", len(report["results"]), "claims")
        for key, row in report["results"].items():
            flag = " [withdrawn]" if key in report["withdrawn"] else ""
            detail = row["statement"]
            if "metrics" in row:
                detail += f"  {row['metrics']}"
            print(f"{row['verdict']:14} {key}{flag}\n  {detail}")
        if "diff" in report:
            print("Changes since", report["diff"]["previous_release"])
            for source in report["diff"]["changed_sources"]:
                print("Source changed:", source)
            for key, change in report["diff"]["changed"].items():
                print(f"{key}: {change['from']} -> {change['to']}")
        return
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
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("init", "doctor", "publish", "reproduce"):
        from .commands import dispatch

        return dispatch(argv)
    if argv and argv[0] == "run":
        argv = argv[1:]
    parser = argparse.ArgumentParser(
        prog="fat",
        epilog="Commands: fat init DIR | doctor | run FILE | publish | reproduce ID. See fat COMMAND --help.",
        description="Replay a Fat study or a Fatlib collection.",
    )
    parser.add_argument("--version", action="version", version="fat 0.6.0")
    parser.add_argument("study", type=Path, help="a .fat source file or a JSON study")
    parser.add_argument(
        "--compile",
        action="store_true",
        help="print the JSON definition of a .fat file without evaluating it",
    )
    parser.add_argument(
        "--against",
        type=Path,
        metavar="REPORT",
        help="compare a Fatlib v2 collection with an earlier JSON report",
    )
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
        if args.compile:
            if args.study.suffix.lower() != ".fat":
                raise ValueError("--compile expects a .fat source file")
            if any(
                (
                    args.against,
                    args.json,
                    args.lean,
                    args.replay_by,
                    args.save_lean,
                    args.withdraw,
                    args.require,
                )
            ):
                raise ValueError("--compile cannot be combined with evaluation options")
            spec = compile_fat(
                args.study.read_bytes().decode("utf-8-sig"), str(args.study)
            )
            print(json.dumps(spec, indent=2, allow_nan=False))
            return 0
        report = evaluate(args.study, args.withdraw)
        if args.against:
            if report["version"] != 2:
                raise ValueError("--against needs a Fatlib v2 collection")
            from .fatlib import changes

            report["diff"] = changes(args.against, report)
        if args.replay_by:
            if report["version"] != 1:
                raise ValueError("--replay-by needs a v1 study")
            from .history import replay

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
        print(f"fat: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
