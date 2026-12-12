"""Site-stratified replay of two NIA ITP lifespan cohorts."""

import csv
import io
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from .survival import compare, stratified

SITES = ("tjl", "um", "ut")
SEXES = ("f", "m")
SOURCES = {
    2009: {
        "sha256": "7e56b32849783c0f0225ded8e4c108b6d61cf5c3441ae1dda24883e60b764ba2",
        "paper": "https://pubmed.ncbi.nlm.nih.gov/24245565/",
        "workbook_id": 798,
        "arm": "ACA",
    },
    2013: {
        "sha256": "f8b7a9945b3ca1745d7404bfb289d76cdfd7cec2722c4f537cf8959ca7a1b49c",
        "paper": "https://pubmed.ncbi.nlm.nih.gov/30688027/",
        "workbook_id": 762,
        "arm": "ACA_mid",
    },
}


def _load(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: SHA-256 mismatch")
    arms = defaultdict(list)
    seen = set()
    for row in csv.DictReader(io.StringIO(data.decode("ascii"))):
        if row["id"] in seen:
            raise ValueError(f"{path.name}: duplicate subject")
        seen.add(row["id"])
        key = row["sex"], row["site"], row["arm"]
        arms[key].append((int(row["days"]), {"0": False, "1": True}[row["event"]]))
    expected = {
        (sex, site, arm)
        for sex in SEXES
        for site in SITES
        for arm in ("aca", "control")
    }
    if set(arms) != expected:
        raise ValueError(f"{path.name}: unexpected or incomplete strata")
    return arms


def _support(test):
    return (
        test["p_value"] is not None and test["p_value"] < 0.05 and test["logrank_z"] > 0
    )


def _summary(pairs, tests):
    # Marginal Kaplan-Meier medians describe the combined arms. Only the
    # site-stratified test is used for inference.
    treated = [record for a, _ in pairs.values() for record in a]
    control = [record for _, b in pairs.values() for record in b]
    pooled = compare(treated, control)
    pooled.update(stratified(pairs.values()))
    leave_out = {
        site: stratified(pair for other, pair in pairs.items() if other != site)
        for site in pairs
    }
    strongest = max(
        (site for site, test in tests.items() if test["logrank_z"] is not None),
        key=lambda site: tests[site]["logrank_z"],
        default=None,
    )
    pooled.update(
        {
            "sites_supported": sum(map(_support, tests.values())),
            "leave_one_site_out": leave_out,
            "strongest_site": strongest,
            "robust_to_site_removal": _support(pooled)
            and all(map(_support, leave_out.values())),
        }
    )
    return pooled


def run(study_dir: Path) -> dict:
    """Return four cohort-by-sex tests, twelve site tests, and deletion sensitivity."""
    comparisons = {}
    sources = []
    n = events = 0
    for year, source in SOURCES.items():
        path = Path(study_dir) / f"c{year}.csv"
        arms = _load(path, source["sha256"])
        sources.append({"cohort": year, "file": path.name, **source})
        for sex in SEXES:
            key = f"itp-aca-{year}-{sex}"
            pairs = {
                site: (arms[sex, site, "aca"], arms[sex, site, "control"])
                for site in SITES
            }
            tests = {site: compare(*pair) for site, pair in pairs.items()}
            summary = _summary(pairs, tests)
            n += summary["treated_n"] + summary["control_n"]
            events += summary["treated_events"] + summary["control_events"]
            comparisons[key] = {"cohort": year, "sex": sex, "site": "all", **summary}
            for site, test in tests.items():
                comparisons[f"{key}-{site}"] = {
                    "cohort": year,
                    "sex": sex,
                    "site": site,
                    **test,
                }

    return {
        "sources": sources,
        "subjects": n,
        "events": events,
        "censored": n - events,
        "comparisons": comparisons,
    }
