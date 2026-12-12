"""Load Fat or JSON, evaluate v1 studies and resolve claim dependencies."""

import csv
import io
import json
import math
import re
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

from .language import compile_fat

YES = "supported"
NO = "contradicted"
UNKNOWN = "inconclusive"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = {}
    for k, v in pairs:
        require(k not in obj, f"duplicate JSON key: {k}")
        obj[k] = v
    return obj


def fields(obj, names):
    require(
        type(obj) is dict and set(obj) == set(names.split()),
        f"expected fields: {names}",
    )


def identifier(value):
    require(
        type(value) is str and re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", value),
        f"invalid identifier: {value!r}",
    )
    return value


def strings(items):
    return (
        type(items) is list
        and items
        and all(type(x) is str and x.strip() for x in items)
    )


def read_sources(root, sources):
    require(type(sources) is list and sources, "expected nonempty sources")
    tables = {}
    for source in sources:
        fields(source, "id file sha256 url")
        key = identifier(source["id"])
        require(key not in tables, f"duplicate source: {key}")
        url = source["url"]
        require(
            type(url) is str
            and urlsplit(url).scheme == "https"
            and urlsplit(url).hostname,
            f"{key}: expected HTTPS provenance URL",
        )
        filename = source["file"]
        require(
            type(filename) is str and re.fullmatch(r"[A-Za-z0-9_-]+\.csv", filename),
            f"{key}: expected a local CSV filename",
        )
        path = (root / filename).resolve()
        require(path.parent == root, f"{key}: file outside study directory")
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == source["sha256"], f"{key}: SHA-256 mismatch")
        reader = csv.reader(
            io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True
        )
        header = next(reader, [])
        require(
            strings(header) and len(set(header)) == len(header),
            f"{key}: invalid CSV header",
        )
        rows = []
        for i, row in enumerate(reader, start=1):
            require(len(row) == len(header), f"{key}: malformed record {i}")
            rows.append(dict(zip(header, row)))
        tables[key] = header, rows
    return tables


def decimal_places(s):
    require(
        type(s) is str and re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,6})?", s),
        f"expected unsigned decimal string, got {s!r}",
    )
    return len(s.partition(".")[2])


def classify(k, n, p, minimum):
    delta = 100 * k - p * n
    if n < minimum or delta**2 <= 4 * n * p * (100 - p):
        return UNKNOWN
    return YES if delta > 0 else NO


def interval(k, n):
    """Wilson score interval, z = 2. Rounded values are for display only."""
    if n == 0:
        return None
    width = 2 * math.sqrt(k * (n - k) / n + 1)
    return [round((k + 2 + sign * width) / (n + 4), 6) for sign in (-1, 1)]


def measure(rule, tables):
    fields(rule, "id source where column at_least above_pct min_n")
    key = identifier(rule["source"])
    require(key in tables, f"unknown source: {key}")
    header, rows = tables[key]
    where, column = rule["where"], rule["column"]
    require(
        type(where) is dict
        and all(k in header and type(v) is str for k, v in where.items()),
        f"{key}: invalid filter",
    )
    require(
        column in header and column not in where, f"{key}: invalid measurement column"
    )
    p, minimum = rule["above_pct"], rule["min_n"]
    require(type(p) is int and 1 <= p <= 99, "above_pct must be an integer in 1..99")
    require(type(minimum) is int and minimum > 0, "min_n must be a positive integer")
    cut = rule["at_least"]
    digits = decimal_places(cut)
    values, indices, missing = [], [], []
    for index, row in enumerate(rows, start=1):
        if any(row[k] != v for k, v in where.items()):
            continue
        value = row[column]
        if value in ("", "NA"):
            missing.append(index)
            continue
        digits = max(digits, decimal_places(value))
        values.append(value)
        indices.append(index)

    def scale(value):
        return int(value.replace(".", "")) * 10 ** (digits - decimal_places(value))

    xs, cutoff = list(map(scale, values)), scale(cut)
    k, n = sum(v >= cutoff for v in xs), len(xs)
    return {
        "verdict": classify(k, n, p, minimum),
        "hits": k,
        "n": n,
        "interval": interval(k, n),
        "records": indices,
        "missing": missing,
        "scale": 10**digits,
        "cutoff": cutoff,
        "values": xs,
    }


def evaluate(path, withdraw=()):
    """Return an auditable report, with dependencies ordered before their consumers."""
    path = Path(path).resolve()
    raw = path.read_bytes()
    if path.suffix.lower() == ".fat":
        spec = compile_fat(raw.decode("utf-8-sig"), str(path))
    else:
        spec = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    if isinstance(spec, dict) and spec.get("version") == 2:
        from .fatlib import evaluate_fatlib

        return evaluate_fatlib(path.parent, spec, sha256(raw).hexdigest(), withdraw)
    fields(spec, "version assumptions sources claims")
    require(
        type(spec["version"]) is int and spec["version"] == 1, "unsupported version"
    )
    require(strings(spec["assumptions"]), "expected explicit assumptions")
    tables = read_sources(path.parent, spec["sources"])
    return {
        "version": 1,
        "study_sha256": sha256(raw).hexdigest(),
        "sources": spec["sources"],
        "assumptions": spec["assumptions"],
        **resolve(spec["claims"], withdraw, lambda rule: measure(rule, tables)),
    }


def resolve(claims, withdraw, leaf):
    """Common DAG evaluator. Validate and visit inputs even for withdrawn claims."""
    require(type(claims) is list and claims, "expected nonempty claims")
    rules = {}
    for rule in claims:
        require(type(rule) is dict and "id" in rule, "missing claim id")
        key = identifier(rule["id"])
        require(key not in rules, f"duplicate claim: {key}")
        rules[key] = rule
    withdrawn = set(withdraw)
    require(withdrawn <= rules.keys(), "unknown withdrawal")
    checked, active = {}, set()

    def visit(key):
        require(key in rules, f"unknown dependency: {key}")
        require(key not in active, f"cycle at {key}")
        if key in checked:
            return checked[key]["verdict"]
        active.add(key)
        rule = rules[key]
        if "all_of" in rule:
            fields(rule, "id all_of")
            children = rule["all_of"]
            require(
                strings(children) and len(set(children)) == len(children),
                f"{key}: expected distinct dependencies",
            )
            states = [visit(dep) for dep in children]
            state = NO if NO in states else UNKNOWN if UNKNOWN in states else YES
            result = {"verdict": state, "mixed": YES in states and NO in states}
        else:
            result = leaf(rule)
        if key in withdrawn:
            result["before_withdrawal"] = result["verdict"]
            result["verdict"] = UNKNOWN
        result["rule"] = rule
        checked[key] = result
        active.remove(key)
        return result["verdict"]

    for key in rules:
        visit(key)
    return {
        "withdrawn": sorted(withdrawn),
        "results": checked,
    }
