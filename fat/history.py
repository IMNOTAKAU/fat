"""Retrospective checks, restricted to matching cohorts in distinct years."""

import itertools
import json

from .engine import NO, UNKNOWN, YES, require


def replay(report, year_column):
    """Compare each cohort with the next recorded year under identical rules."""
    series = {}
    for key, result in report["results"].items():
        rule = result["rule"]
        if "all_of" in rule:
            continue
        where = rule["where"].copy()
        year = where.pop(year_column, "")
        require(
            year.isascii() and year.isdigit() and len(year) == 4,
            f"{key}: expected a four-digit {year_column} filter",
        )
        group = {**rule, "where": where}
        del group["id"]
        timeline = series.setdefault(json.dumps(group, sort_keys=True), {})
        require(year not in timeline, f"{key}: duplicate cohort for {year}")
        timeline[year] = key

    pairs = []
    for timeline in series.values():
        keys = [timeline[y] for y in sorted(timeline)]
        for a, b in itertools.pairwise(keys):
            first, later = report["results"][a], report["results"][b]
            delta = 100 * first["hits"] - first["rule"]["above_pct"] * first["n"]
            naive = YES if delta > 0 else NO if delta < 0 else UNKNOWN
            if a in report["withdrawn"]:
                naive = UNKNOWN
            pairs.append(
                {
                    "earlier": a,
                    "later": b,
                    "score_rule": first["verdict"],
                    "raw_share": naive,
                    "observed": later["verdict"],
                }
            )
    require(pairs, "no comparable cohorts across years")
    resolved = [row for row in pairs if row["observed"] != UNKNOWN]
    summary = {}
    for method in ("score_rule", "raw_share"):
        calls = [row for row in resolved if row[method] != UNKNOWN]
        matches = sum(row[method] == row["observed"] for row in calls)
        summary[method] = {
            "matches": matches,
            "disagreements": len(calls) - matches,
            "abstentions": len(resolved) - len(calls),
        }
    return {
        "pairs": pairs,
        "unresolved": len(pairs) - len(resolved),
        "summary": summary,
    }
