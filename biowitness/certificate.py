"""Compile the evaluator's selected observations to a standalone Lean file."""

import json
from hashlib import sha256
from importlib.resources import files


def certificate(report):
    """Generate from a trusted evaluate() result. Only integers and fixed names enter terms."""
    kernel = files("biowitness").joinpath("Kernel.lean").read_text(encoding="utf-8")
    digest = sha256(
        json.dumps(report, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    lines = [
        kernel,
        f"-- Study SHA-256: {report['study_sha256']}",
        f"-- Report SHA-256 (canonical JSON): {digest}",
        "open BioWitness BioWitness.Verdict",
        "set_option maxRecDepth 10000",
        "set_option maxHeartbeats 2000000",
        "",
    ]
    names = {}
    for i, (key, result) in enumerate(report["results"].items()):
        rule = result["rule"]
        name = f"claim{i}"
        lines.append(f"-- {key}")
        if "all_of" in rule:
            deps = [names[k] for k in rule["all_of"]]
            term = f"every [{', '.join(deps)}]"
            proof = f"simp only [{name}, {', '.join(d + '_result' for d in deps)}]\n  decide"
        elif "terms" in result:
            terms = result["terms"]
            if terms is None:
                term = "inconclusive -- unavailable estimate"
            elif "interval_above_zero" in rule:
                lo, hi = terms
                term = f"positiveInterval ({lo}) ({hi})"
            elif "survival" in rule:
                z, p, denom = terms
                term = f"survival ({z}) {p} {denom}"
            else:
                a, b = terms
                term = f"exceeds ({a}) ({b})"
            proof = "decide +kernel"
        else:
            term = f"check {result['values']} {result['cutoff']} {rule['above_pct']} {rule['min_n']}"
            proof = "decide +kernel"
        if key in report["withdrawn"]:
            term, proof = "inconclusive -- withdrawn", "rfl"
        lines.extend(
            [
                f"def {name} : Verdict := {term}",
                f"theorem {name}_result : {name} = {result['verdict']} := by",
                "  " + proof,
                f"#print axioms {name}_result",
                "",
            ]
        )
        names[key] = name
    return "\n".join(lines)
