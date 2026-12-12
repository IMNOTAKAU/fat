"""Paired control survival across ITP sites, with frozen historical baselines."""

import csv
import math
import random
from collections import Counter, defaultdict
from statistics import mean

from .engine import require

SITES = ("TJL", "UM", "UT")
SEXES = ("f", "m")
HISTORY = tuple(y for y in range(2004, 2021) if y != 2008)
TEST = (2021, 2022)


def restricted_mean(records, horizon=1000):
    """Integrate the right-continuous Kaplan–Meier curve through horizon."""
    risk = len(records)
    require(risk > 0, "empty survival cell")
    counts = Counter(records)
    area, survival, last = 0.0, 1.0, 0
    for day in sorted({age for age, _ in records}):
        area += survival * (min(day, horizon) - last)
        if day >= horizon:
            return area
        deaths = counts[day, True]
        survival *= 1 - deaths / risk
        risk -= deaths + counts[day, False]
        last = day
    require(survival == 0, "follow-up ends before day 1000")
    return area


def read(path):
    groups = defaultdict(list)
    ids = set()
    with path.open(encoding="ascii", newline="") as f:
        reader = csv.reader(f, strict=True)
        require(
            next(reader, []) == ["year", "site", "sex", "id", "days", "status"],
            "bad control header",
        )
        for year, site, sex, key, days, status in reader:
            year, days = int(year), int(days)
            require(
                year in HISTORY + TEST and site in SITES and sex in SEXES,
                "unknown group",
            )
            require(key and (year, site, key) not in ids, "missing or duplicate mouse")
            ids.add((year, site, key))
            require(
                days >= 0 and status in ("dead", "removed"), "invalid survival record"
            )
            groups[year, site, sex].append((days, status == "dead"))
    return groups


def baseline(values, years, sites):
    return {(s, x): mean(values[y, s, x] for y in years) for s in sites for x in SEXES}


def deviations(values, base, year, sites):
    differences = {
        (s, x): values[year, s, x] - base[s, x] for s in sites for x in SEXES
    }
    shift = {x: mean(differences[s, x] for s in sites) for x in SEXES}
    return [tuple(differences[s, x] - shift[x] for x in SEXES) for s in sites]


def score(pairs):
    product = math.fsum(f * m for f, m in pairs)
    norm = math.sqrt(
        math.fsum(f * f for f, _ in pairs) * math.fsum(m * m for _, m in pairs)
    )
    return {"product": product, "r": product / norm if norm else None}


def history(values, years=HISTORY, sites=SITES):
    base = baseline(values, years, sites)
    return [pair for y in years for pair in deviations(values, base, y, sites)]


def permutation(pairs, draws=99999):
    """Preserve the three-site pattern for each sex when shuffling cohort years."""
    chunks = [pairs[i : i + 3] for i in range(0, len(pairs), 3)]
    cross = [
        [sum(a[0] * b[1] for a, b in zip(left, right)) for right in chunks]
        for left in chunks
    ]
    rng = random.Random(271210)
    order = list(range(len(chunks)))
    observed = abs(score(pairs)["product"])
    extreme = 0
    for _ in range(draws):
        rng.shuffle(order)
        value = abs(math.fsum(row[j] for row, j in zip(cross, order)))
        extreme += value >= observed or math.isclose(value, observed, rel_tol=1e-12)
    return {
        "draws": draws,
        "extreme": extreme,
        "two_sided_p": (extreme + 1) / (draws + 1),
    }


def run(folder):
    groups = read(folder / "controls.csv")
    values = {key: restricted_mean(records) for key, records in groups.items()}
    present = {y for y, _, _ in values}
    require(set(HISTORY) <= present, "incomplete history")
    require(len(values) == len(present) * 6, "incomplete site or sex coverage")
    base = baseline(values, HISTORY, SITES)
    pairs = history(values)
    tests, combined = {}, []
    for year in TEST:
        if year not in present:
            tests[str(year)] = {"product": None, "r": None, "status": "missing"}
            continue
        later = deviations(values, base, year, SITES)
        combined.extend(later)
        tests[str(year)] = {
            **score(later),
            "status": "observed",
            "deviations": dict(zip(SITES, map(list, later))),
        }
    return {
        "mice": sum(map(len, groups.values())),
        "years": {
            str(y): sum(len(groups[y, s, x]) for s in SITES for x in SEXES)
            for y in sorted(present)
        },
        "baseline_days": {s: {x: base[s, x] for x in SEXES} for s in SITES},
        "cell_means": {
            str(y): {s: {x: values[y, s, x] for x in SEXES} for s in SITES}
            for y in sorted(present)
        },
        "history": {
            **score(pairs),
            "agree": sum(f * m > 0 for f, m in pairs),
            "pairs": len(pairs),
            "permutation": permutation(pairs),
            "omit_year": {
                str(y): score(history(values, tuple(i for i in HISTORY if i != y)))["r"]
                for y in HISTORY
            },
            "omit_site": {
                s: score(history(values, sites=tuple(i for i in SITES if i != s)))["r"]
                for s in SITES
            },
            "omit_2018_2020": score(
                history(values, tuple(i for i in HISTORY if i not in (2018, 2020)))
            )["r"],
        },
        "test": tests,
        "pooled_test_r": score(combined)["r"] if set(TEST) <= present else None,
    }
