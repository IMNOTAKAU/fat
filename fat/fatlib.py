"""Versioned claims over pinned statistical studies and published measurements."""

import json
import math
import re
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

from .engine import (
    NO,
    UNKNOWN,
    YES,
    fields,
    identifier,
    require,
    resolve,
    strings,
    unique,
)


def _study(root, source):
    fields(source, "id kind url files assumptions")
    key = identifier(source["id"])
    link = source["url"]
    require(
        type(link) is str
        and urlsplit(link).scheme == "https"
        and urlsplit(link).hostname,
        f"{key}: expected a provenance URL",
    )
    require(strings(source["assumptions"]), f"{key}: missing assumptions")
    folder = (root / key).resolve()
    require(folder.parent == root, f"{key}: expected a local directory")
    files = source["files"]
    require(type(files) is dict and files, f"{key}: expected input hashes")
    for name, digest in files.items():
        require(
            re.fullmatch(r"[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)+", name),
            f"{key}: invalid filename",
        )
        path = (folder / name).resolve()
        require(path.parent == folder, f"{key}: file outside study")
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == digest, f"{key}/{name}: SHA-256 mismatch")
    if source["kind"] == "snapshot":
        require(len(files) == 1, f"{key}: expected one JSON snapshot")
        return json.loads(
            raw.decode(), object_pairs_hook=unique, parse_constant=_reject
        )
    if source["kind"] == "comovement":
        require(set(files) == {"controls.csv"}, "expected controls.csv")
        from .comovement import run
    elif source["kind"] == "cancer":
        require(set(files) == {"effects.csv"}, "expected cancer effects.csv")
        from .cancer import run
    elif source["kind"] == "longevity":
        require(set(files) == {"c2009.csv", "c2013.csv"}, "expected both ITP cohorts")
        from .longevity import run
    else:
        raise ValueError(f"{key}: unknown study kind")
    return run(folder)


def _reject(token):
    raise ValueError(f"invalid JSON number: {token}")


def _get(obj, path):
    require(type(path) is str and path, "expected a metric path")
    for part in path.split("."):
        require(type(obj) is dict and part in obj, f"unknown metric: {path}")
        obj = obj[part]
    return obj


def _number(v):
    require(type(v) is int or (type(v) is float and math.isfinite(v)), "invalid metric")
    return Fraction(str(v))


def _measure(rule, reports):
    src = identifier(rule.get("source"))
    require(src in reports, f"unknown study: {src}")
    data = reports[src]
    if "share_above_pct" in rule:
        fields(rule, "id source share_above_pct")
        parts = rule["share_above_pct"]
        require(
            type(parts) is list and len(parts) == 3, "expected count, total and percent"
        )
        k, n, p = _get(data, parts[0]), _get(data, parts[1]), parts[2]
        require(
            all(type(v) is int for v in (k, n, p))
            and 0 <= k <= n
            and n > 0
            and 0 <= p <= 100,
            "invalid count or percentage",
        )
        values = {"count": k, "total": n, "percent": p}
        terms = [100 * k, n * p]
        state = YES if terms[0] > terms[1] else NO
    elif "interval_above_zero" in rule:
        fields(rule, "id source interval_above_zero")
        values = _get(data, rule["interval_above_zero"])
        require(type(values) is list and len(values) == 2, "expected a pair of bounds")
        lower, upper = map(_number, values)
        require(lower <= upper, "inverted interval")
        terms = [lower.numerator, upper.numerator]
        state = YES if lower > 0 else NO if upper < 0 else UNKNOWN
    elif "survival" in rule:
        fields(rule, "id source survival")
        pair = _get(data, rule["survival"])
        z, p = _get(pair, "logrank_z"), _get(pair, "p_value")
        values = {"logrank_z": z, "p_value": p}
        if p is None and z is None:
            return {"verdict": UNKNOWN, "terms": None, "metrics": values}
        z, p = _number(z), _number(p)
        require(0 <= p <= 1, "invalid probability")
        state = UNKNOWN if p >= Fraction(1, 20) or not z else YES if z > 0 else NO
        terms = [z.numerator, p.numerator, p.denominator]
    else:
        fields(rule, "id source greater")
        operands = rule["greater"]
        require(
            type(operands) is list
            and len(operands) == 2
            and any(type(x) is str for x in operands),
            "expected two operands including a path",
        )
        values = [_get(data, x) if type(x) is str else x for x in operands]
        if None in values:
            for v in values:
                if v is not None:
                    _number(v)
            return {"verdict": UNKNOWN, "terms": None, "metrics": values}
        a, b = map(_number, values)
        terms = [a.numerator * b.denominator, b.numerator * a.denominator]
        state = YES if a > b else NO
    return {"verdict": state, "terms": terms, "metrics": values}


def evaluate_fatlib(root, spec, digest, withdraw=()):
    fields(spec, "version release sources claims")
    require(
        type(spec["version"]) is int and spec["version"] == 2, "unsupported version"
    )
    require(type(spec["sources"]) is list and spec["sources"], "expected studies")
    require(type(spec["release"]) is str and spec["release"].strip(), "missing release")
    reports, titles, rules = {}, {}, []
    for source in spec["sources"]:
        report = _study(root, source)
        require(source["id"] not in reports, "duplicate study")
        reports[source["id"]] = report
    require(type(spec["claims"]) is list, "expected claims")
    for entry in spec["claims"]:
        require(type(entry) is dict and "id" in entry, "expected claim id")
        rule = entry.copy()
        title = rule.pop("statement", None)
        require(type(title) is str and title.strip(), "missing statement")
        titles[identifier(rule["id"])] = title
        rules.append(rule)
    graph = resolve(rules, withdraw, lambda rule: _measure(rule, reports))
    for key, result in graph["results"].items():
        result["statement"] = titles[key]
    return {
        "version": 2,
        "release": spec["release"],
        "study_sha256": digest,
        "sources": spec["sources"],
        "studies": reports,
        **graph,
    }


def changes(prior_path, current):
    """Compare historical reports, including edits that leave a verdict unchanged."""
    prior = json.loads(
        Path(prior_path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique
    )
    require(
        type(prior) is dict
        and prior.get("version") == 2
        and type(prior.get("results")) is dict,
        "expected a v2 report",
    )
    before, after = prior["results"], current["results"]
    diff = {}
    for key in sorted(before.keys() | after.keys()):
        old, new = before.get(key, {}), after.get(key, {})
        require(type(old) is dict, "invalid previous result")
        if old != new:
            diff[key] = {
                "from": old.get("verdict"),
                "to": new.get("verdict"),
                "definition_changed": old.get("rule") != new.get("rule")
                or old.get("statement") != new.get("statement"),
            }

    def index(report):
        sources = report.get("sources")
        require(
            isinstance(sources, list)
            and all(
                isinstance(s, dict) and isinstance(s.get("id"), str) for s in sources
            ),
            "invalid source list",
        )
        return {s["id"]: s for s in sources}

    old_sources, new_sources = index(prior), index(current)
    source_changes = sorted(
        k
        for k in old_sources.keys() | new_sources.keys()
        if old_sources.get(k) != new_sources.get(k)
    )
    return {
        "previous_sha256": prior.get("study_sha256"),
        "previous_release": prior.get("release"),
        "changed_sources": source_changes,
        "changed": diff,
    }
