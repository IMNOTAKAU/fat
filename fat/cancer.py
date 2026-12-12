"""Retrospective, paper-blocked replication benchmark on OSF squy7."""

import csv
import io
import math
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import fmean, median

DATA_SHA256 = "c5d61249045f47cc35faac833d2e23629894c4b2c917d813a6f06610c2af25aa"
SOURCE = "https://osf.io/squy7/"


def _combine(rows, se_column):
    """The authors' fixed-effect aggregation on the common SMD scale."""
    weights = [float(r[se_column]) ** -2 for r in rows]
    estimate = sum(
        float(r["replication_estimate"]) * w for r, w in zip(rows, weights)
    ) / sum(weights)
    p = math.erfc(abs(estimate) * math.sqrt(sum(weights) / 2))
    return estimate, p


def _outcome(rows):
    """Rebuild the endpoint and check it against the authors' effect table."""
    r = rows[0]
    if len(rows) == 1:
        estimate, p = float(r["replication_estimate"]), float(r["replication_p"])
        alternate = estimate > 0 and p < 0.05
    else:
        if r["scale_before_conversion"] not in {"Cohen's d", "Cohen's dz"}:
            raise ValueError("unexpected repeat scale")
        estimate, p = _combine(rows, "replication_se")
        alt_estimate, alt_p = _combine(rows, "unadjusted_se")
        alternate = alt_estimate > 0 and alt_p < 0.05

    # Hazard ratios and correlations are already converted by the authors.
    # Zero is the null value for all eligible standardized estimates.
    if float(r["original_estimate"]) <= 0:
        raise ValueError("expected positive original SMD")
    direction = "positive" if estimate > 0 else "negative"
    published_label = direction.capitalize() if p < 0.05 else "Null-" + direction
    if (
        r["published_direction"] != published_label
        or not math.isclose(estimate, float(r["published_estimate"]), rel_tol=1e-10)
        or not math.isclose(p, float(r["published_p"]), rel_tol=1e-10)
    ):
        raise ValueError("author effect-level audit failed")
    return {
        "status": "nonsignificant"
        if p >= 0.05
        else "significant_same_direction"
        if estimate > 0
        else "significant_opposite_direction",
        "replication_p": p,
        "replication_estimate": estimate,
        "smaller": estimate < float(r["original_estimate"]),
        "unadjusted_se_success": alternate,
    }


def _prepare(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["paper"], row["experiment"], row["effect"])].append(row)
    excluded = Counter()
    effects = []
    for ids, repeats in groups.items():
        row = repeats[0]
        if row["original_claim"] != "Positive":
            excluded["original_null"] += 1
            continue
        if row["representative"] != "No":
            excluded["representative_image"] += 1
            continue
        if any(
            r[k] == "NA"
            for r in repeats
            for k in (
                "original_p",
                "original_estimate",
                "replication_p",
                "replication_estimate",
            )
        ):
            excluded["missing_pair"] += 1
            continue
        for k in (
            "original_claim",
            "original_p",
            "original_n",
            "scale_before_conversion",
            "original_estimate",
        ):
            if any(r[k] != row[k] for r in repeats):
                raise ValueError(f"original metadata disagree for {ids}")
        outcome = _outcome(repeats)
        effects.append(
            {
                "id": ".".join(ids),
                "paper": row["paper"],
                "replicates": len(repeats),
                "scale_before_conversion": row["scale_before_conversion"],
                "original_estimate": float(row["original_estimate"]),
                "original_p": float(row["original_p"]),
                "original_n": int(row["original_n"]),
                "success": int(outcome["status"] == "significant_same_direction"),
                **outcome,
            }
        )
    counts = {
        "replication_rows": len(rows),
        "all_effects": len(groups),
        "all_papers": len({ids[0] for ids in groups}),
        "all_experiments": len({ids[:2] for ids in groups}),
        "papers": len({r["paper"] for r in effects}),
        "positive": len(effects),
        "smaller": sum(r["smaller"] for r in effects),
        "significant_same_direction": sum(r["success"] for r in effects),
        "significant_opposite_direction": sum(
            r["status"] == "significant_opposite_direction" for r in effects
        ),
        "nonsignificant": sum(r["status"] == "nonsignificant" for r in effects),
        "unadjusted_se_same_direction": sum(
            r["unadjusted_se_success"] for r in effects
        ),
    }
    return effects, counts, dict(excluded)


def _features(row):
    # These are the only two inputs allowed from a held-out original.
    return row["original_p"] < 0.005, row["original_n"] >= 10


def _predict(effects):
    # Pre-aggregate within paper and stratum. One vote per training paper
    # represented in each stratum, with a unit pseudocount for each outcome.
    votes = defaultdict(list)
    for row in effects:
        split = _features(row)
        for depth in range(3):
            votes[row["paper"], split[:depth]].append(row["success"])
    totals = defaultdict(dict)
    for (paper, cell), labels in votes.items():
        totals[cell][paper] = fmean(labels)

    predictions = []
    for row in effects:
        split = _features(row)
        prediction = {}
        for depth, method in enumerate(("baseline", "p_only", "model")):
            training = [
                v for paper, v in totals[split[:depth]].items() if paper != row["paper"]
            ]
            prediction[method] = (1 + sum(training)) / (2 + len(training))
        predictions.append({**row, "probabilities": prediction})
    return predictions


def _scores(predictions):
    papers = defaultdict(list)
    for row in predictions:
        papers[row["paper"]].append(row)
    scores = {}
    for method in ("baseline", "p_only", "model"):
        scores[method + "_brier"] = fmean(
            fmean((r["probabilities"][method] - r["success"]) ** 2 for r in rows)
            for rows in papers.values()
        )
    scores["improvement"] = scores["baseline_brier"] - scores["model_brier"]
    return scores


def _jackknife(effects, estimate):
    papers = sorted({row["paper"] for row in effects})
    deleted = [
        _scores(_predict([row for row in effects if row["paper"] != paper]))[
            "improvement"
        ]
        for paper in papers
    ]
    mean = fmean(deleted)
    se = math.sqrt((len(papers) - 1) * fmean((d - mean) ** 2 for d in deleted))
    return [estimate - 1.96 * se, estimate + 1.96 * se]


def run(study_dir: Path) -> dict:
    """Replay a hash-pinned OSF extract and return a JSON-compatible report."""
    raw = (Path(study_dir) / "effects.csv").read_bytes()
    if sha256(raw).hexdigest() != DATA_SHA256:
        raise ValueError("cancer effects.csv SHA-256 mismatch")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"), newline="")))
    effects, counts, excluded = _prepare(rows)
    predictions = _predict(effects)
    scores = _scores(predictions)
    scores["jackknife_95"] = _jackknife(effects, scores["improvement"])
    scores["jackknife_lower"], scores["jackknife_upper"] = scores["jackknife_95"]
    alternate = [{**r, "success": int(r["unadjusted_se_success"])} for r in effects]
    return {
        "source": SOURCE,
        "sha256": DATA_SHA256,
        "counts": counts,
        "excluded": excluded,
        "median_original_smd": median(r["original_estimate"] for r in effects),
        "median_replication_smd": median(r["replication_estimate"] for r in effects),
        "benchmark": scores,
        "unadjusted_se_sensitivity": _scores(_predict(alternate)),
        "predictions": predictions,
    }
