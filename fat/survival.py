"""Right-censored Kaplan-Meier medians and two-sided, unweighted log-rank tests."""

import math
from collections import Counter
from fractions import Fraction


def _risk_table(records):
    table = Counter()
    for age, event in records:
        if (
            type(age) not in (int, float)
            or not math.isfinite(age)
            or age < 0
            or type(event) is not bool
        ):
            raise ValueError("expected (finite nonnegative time, bool event)")
        table[age, event] += 1
    if not table:
        raise ValueError("empty survival arm")
    return table


def _summary(table):
    n = at_risk = sum(table.values())
    probability = Fraction(1)
    median = None
    events = 0
    for age in sorted({t for t, _ in table}):
        died = table[age, True]
        events += died
        if median is None:
            probability *= Fraction(at_risk - died, at_risk)
            if probability <= Fraction(1, 2):
                median = age
        # At ties, subjects censored at this age remain at risk for the events.
        at_risk -= died + table[age, False]
    return n, events, median


def _terms(a, b):
    """Expected minus observed deaths in arm a, with tie-corrected variance."""
    na, nb = sum(a.values()), sum(b.values())
    scores, variances = [], []
    for age in sorted({t for t, _ in a} | {t for t, _ in b}):
        n = na + nb
        da, db = a[age, True], b[age, True]
        d = da + db
        if d and na and nb:
            scores.append((na * db - nb * da) / n)
            variances.append(na * nb * d * (n - d) / (n * n * (n - 1)))
        na -= da + a[age, False]
        nb -= db + b[age, False]
    return math.fsum(scores), math.fsum(variances)


def _test(score, variance):
    if variance == 0:
        return {"logrank_z": None, "p_value": None}
    z = score / math.sqrt(variance)
    return {"logrank_z": z, "p_value": math.erfc(abs(z) / math.sqrt(2))}


def compare(treatment, control):
    """Compare two arms. Positive Z means fewer treated deaths than expected."""
    a, b = _risk_table(treatment), _risk_table(control)
    na, ea, ma = _summary(a)
    nb, eb, mb = _summary(b)
    return {
        "treated_n": na,
        "control_n": nb,
        "treated_events": ea,
        "control_events": eb,
        "treated_median": ma,
        "control_median": mb,
        "delta_pct": 100 * (ma - mb) / mb if ma is not None and mb else None,
        **_test(*_terms(a, b)),
    }


def stratified(pairs):
    """Sum scores and variances across disjoint strata before standardizing."""
    terms = [_terms(_risk_table(a), _risk_table(b)) for a, b in pairs]
    if not terms:
        raise ValueError("no strata")
    scores, variances = zip(*terms)
    return {"strata": len(terms), **_test(math.fsum(scores), math.fsum(variances))}
