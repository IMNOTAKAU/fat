# Study format v1

Write a [native study](../examples/penguins/study.fat) in the [Fat language](language.md) or supply its [JSON equivalent](../examples/penguins/study.json). This page describes the compiled v1 schema. The evaluator rejects unknown fields, duplicate keys, missing references, repeated claim IDs, and dependency cycles.

| Field | Meaning |
| --- | --- |
| `version` | Integer 1 |
| `assumptions` | Nonempty list of explicit assumptions about sampling and measurement |
| `sources` | Nonempty list of pinned CSV sources |
| `claims` | Nonempty list of rate checks and conjunctions, in any order |

IDs match `[a-z][a-z0-9_-]{0,63}`. Source IDs and claim IDs have separate namespaces.

## Sources

Each has an `id`, a provenance `url` (HTTPS), a local `file` beside the study, and the lowercase `sha256` of its exact bytes. File names use ASCII letters, digits, hyphens and underscores followed by `.csv`. A study can declare multiple sources. Fat works offline and trusts whoever pinned those bytes to the URL. Review provenance separately.

Use comma-separated UTF-8 CSV with unique column names. Encode units in column names. In v1 each record is one observation. Check for duplicate subjects and overlapping cohorts before interpreting results. JSON record indices start at 1 after the header, counting CSV records, including excluded records.

## Rate claims

```json
{
  "id": "gentoo-2007",
  "source": "palmer",
  "where": {"species": "Gentoo", "year": "2007"},
  "column": "body_mass_g",
  "at_least": "4000",
  "above_pct": 50,
  "min_n": 15
}
```

This asks whether the share of sampled Gentoo penguins weighing at least 4000 g in 2007 supports a population share strictly above 50%, with a minimum of 15 observations. Filters are exact string matches combined by AND. An empty filter selects all rows. The measurement column cannot also be a filter. Empty measurements and `NA` are counted separately and excluded. Other measurements and the threshold must be unsigned decimal strings with 1–12 integer digits and up to 6 fractional digits. Fat converts them to a common integer scale, preserving equality at the cutoff.

Let *n* be the number of usable records, *k* the number meeting the cutoff, and *p* the target percentage (integer 1–99). The rule inverts a two-sided binomial score test at z = 2. This corresponds to a nominal 95.45% Wilson interval under a normal approximation. Coverage varies for discrete samples.

```text
d = 100k − np
if n < min_n or d² ≤ 4np(100 − p)   → inconclusive
otherwise if d > 0                  → supported
otherwise                           → contradicted
```

All decisions use integer arithmetic. The display rounds interval endpoints. Equality at the interval boundary is inconclusive. The interpretation assumes independent observations from a stable population with a common success probability. Sample selection, clustering, missingness and multiple comparisons can invalidate that interpretation. The rule supplies neither a posterior probability nor a causal conclusion.

## Dependent claims

```json
{"id": "gentoo-every-year", "all_of": ["gentoo-2007", "gentoo-2008", "gentoo-2009"]}
```

A nonempty list of distinct IDs asserts that **each** constituent claim holds. Any contradiction defeats the conjunction. Support requires unanimous support. Otherwise the result is inconclusive. A mix of supporting and contradicting children also sets `mixed`. This is a logical summary of decisions. It carries no joint confidence level. Repeated evidence does not increase confidence.

`--withdraw ID` overrides the verdict for that node with inconclusive for one run. The report keeps its original calculation under `before_withdrawal` and recomputes downstream decisions. Repeated flags can withdraw several nodes. The original files never change.

## Historical replay

`--replay-by year` groups rate claims that are identical except for their IDs and the specified four-digit year filter. It pairs each with the next available year. A withdrawn or inconclusive later decision leaves the outcome unresolved. For resolved outcomes it counts agreements, disagreements, and abstentions from the earlier score decision and from the earlier raw share compared with the target (ties and withdrawals abstain). The raw baseline deliberately ignores sample size and uncertainty. Use `--json` to see every comparison.

The exercise measures agreement with later decisions under the same rule. It cannot establish independent replication, calibrate a predictor, or exclude hindsight bias. A prospective evaluation needs questions, thresholds and splits committed before outcomes become available.

## Formal boundary

A certificate imports only Lean's standard library. It includes the selected, scaled measurements, cutoff, target and minimum for each active leaf. Lean recomputes hits and decisions and checks conjunctions. The general theorems in [Kernel.lean](../fat/Kernel.lean) establish the direction of support and the condition for support of a conjunction. Withdrawals are explicit inputs. The generated theorem for a withdrawn node checks the declared override only.

Python compiles .fat syntax and performs CSV parsing, cohort selection, hashing, scaling, interval display and historical scoring. Lean does not verify those operations, the sampling assumptions, or correspondence with the world. To compare a certificate against observations, regenerate it from the same checkout, flags and pinned data and compare the files. The SHA-256 comments identify the exact input bytes (.fat or JSON) and the canonical report (Python JSON with sorted keys, ASCII escaping and compact separators). Use signed commits if you need to authenticate a release.

Certificates contain the selected values in plain text. Publish only data cleared for redistribution.
