# Fatlib (schema v2)

An entry is a claim with a stable ID, a statement, a rule and a path back to the source. Findings that disagree can coexist. Fatlib recalculates every result from local files on each run. The Git revision records the rule and input history. A frozen release includes a JSON report and a standalone Lean certificate.

## Follow a claim

[Fatlib](../studies/fatlib.fat) asks whether both pooled acarbose comparisons support longer survival for each sex, across two cohorts. For example:

```fat
claim itp-f-both "Female mice — the two pooled cohort tests both support longer survival."
  all(itp-aca-2009-f, itp-aca-2013-f)
```

Each child points to a test in [the longevity replay](../studies/longevity/README.md). To see how the conclusion depends on the 2009 result, save an unchanged report, then withhold that result:

```sh
python -m fat studies/fatlib.fat --json > fatlib.json
python -m fat studies/fatlib.fat --withdraw itp-aca-2009-f --against fatlib.json
```

Both the female summary and the two-sex summary become inconclusive. The male summary retains support. Withdrawal represents distrust of a single decision. For the separate question of what happens when records from one site are excluded, the longevity adapter actually repeats the analysis for each possible omission.

## Revisions

Save the previous JSON report before changing inputs. Add or correct evidence, bump the library release, and use `--against` to compare the new run to the old. `diff.changed_sources` records changes in source declarations. `diff.changed` includes new, removed, and altered results, including changes in the numerical evidence that leave a verdict unchanged. The JSON flags edits to the rule or statement. Review such edits before interpreting a difference as new evidence. Use a fresh ID when the underlying scientific question changes.

## Add a source without writing code

Write a [`fatlib` declaration](language.md#fatlib) or use the compiled JSON format. The JSON object contains integer `version` 2, a nonempty `release` string, `sources` and `claims`. Store each source in a sibling folder named after the source ID. The source has five fields.

| Field | Meaning |
| --- | --- |
| id | Stable lower-case identifier starting with a letter. Follow with letters, digits, hyphens or underscores. Maximum 64 characters. |
| kind | `cancer`, `longevity` and [`comovement`](../studies/comovement/README.md) run the bundled analyses. `snapshot` reads a single JSON object of published measurements. |
| url | Public HTTPS provenance link |
| files | Mapping of local filenames to lowercase SHA-256 digests of their exact bytes |
| assumptions | Nonempty list of sampling, interpretation and uncertainty assumptions |

Compute the digest from the original file bytes.

```sh
python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('observations.json').read_bytes()).hexdigest())"
```

A snapshot can contain a nested object such as `{"counts":{"observed":12,"total":20}}`. A claim can reference it with `"source":"example"` and `"share_above_pct":["counts.observed","counts.total",50]`. Snapshot numbers are supplied by the contributor. Record the publication, table, selection criteria and exclusions. For a computed analysis add a reviewed adapter and tests in Python. The manifest cannot load arbitrary code.

## Rules

Each claim requires `id`, `statement`, and one rule. Every rule except `all_of` requires `source`. Paths use dot-separated dictionary keys.

| Rule | Input | Meaning of support |
| --- | --- | --- |
| `greater` | Two operands, numeric constants or metric paths, with at least one path | The first strictly exceeds the second. Null measurements are inconclusive. |
| `share_above_pct` | Count path, total path, integer percentage | The observed fraction exceeds that percentage. This is a statement about a finite sample. |
| `interval_above_zero` | Path to a lower and upper bound | Both bounds are strictly positive. A wholly negative interval contradicts. An interval touching or spanning zero is inconclusive. |
| `survival` | Path to a signed log-rank statistic and p-value | Positive Z with two-sided p below 0.05. A significant negative Z contradicts. All other outcomes, including an undefined test, are inconclusive. |
| `all_of` | Distinct claim IDs | All have support. One contradiction defeats the conjunction. Otherwise an unresolved child leaves it inconclusive. |

Claims can link across sources. A conjunction combines decisions only and has no joint significance level. The [original v1 rate test](format.md) evaluates a population proportion with uncertainty and remains available unchanged.

## What gets checked

The evaluator verifies hashes, runs study code and resolves dependencies. Python calculates statistical estimates, interval endpoints and the historical predictions. For a v2 result, Lean receives integer comparisons or the relevant signs and rational p-value derived from the decimal representation of the computed inputs. Lean checks threshold decisions and conjunctions. It does not rerun the statistical estimators, audit the training split, interpret free text or attest to the source. `--against` is a reporting feature outside the proof.

Run `python -m fat studies/fatlib.fat --lean --save-lean Fatlib.lean` and then `lean Fatlib.lean` to check the decisions. The JSON report contains the full evidence. Hashes identify exact files. Different numerical libraries or Python versions may differ in the final digits of estimates, so compare evidence and decisions before treating a changed report digest as a scientific change.
