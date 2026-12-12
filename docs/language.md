# Writing a .fat file

Fat has two kinds of document. Use `study` to ask a question about a proportion in a CSV. Use `fatlib` to compare published numbers or combine claims from several analyses. Both support `all(...)`, withdrawals, JSON reports and Lean certificates.

## Study

Save this as `examples/penguins/first.fat` beside [penguins.csv](../examples/penguins/penguins.csv).

```fat
study
assume "Each measured bird counts once. Birds within a cohort are independent."

source palmer
  url "https://github.com/allisonhorst/palmerpenguins/blob/8957207b78d6ccd1b4654a9dd9c9041b657478ab/inst/extdata/penguins.csv"
  file "penguins.csv" sha256 "f204db2c753b0937caac3cb35258562c14f073e4bbc76be24b4c51ce22767a93"

# Ask the same question in two years.
claim first
  from palmer where species = "Gentoo" and year = "2007"
  share(body_mass_g >= 4000) > 50% minimum 15

claim second
  from palmer where species = "Gentoo" and year = "2008"
  share(body_mass_g >= 4000) > 50% minimum 15

claim both
  all(first, second)
```

From the repository root, run these commands with Python 3.11 or newer.

```sh
python -m fat examples/penguins/first.fat --require both
python -m fat examples/penguins/first.fat --withdraw second
python -m fat examples/penguins/first.fat --compile
```

The first run supports both years (34/34 and 45/46). The second leaves `first` supported and makes `second` and `both` inconclusive. The third prints the definition that the verifier receives.

Declare one or more assumptions, then one or more sources, then one or more claims. Each source has an HTTPS provenance URL and one CSV pinned by its lowercase SHA-256 digest. Fat reads the local bytes offline.

- Omit `where` to include all rows. Each filter compares exact strings, including years. Join filters with `and`.
- `>=` includes measurements equal to the cutoff. Use an unsigned decimal with up to 12 integer and 6 fractional digits. Fat preserves the decimal scale.
- `>` sets a strict target percentage from 1 to 99. The [score rule](format.md#rate-claims) accounts for sampling uncertainty. A raw majority can still be inconclusive.
- `minimum` counts usable measurements. Empty cells and `NA` are excluded and recorded. Below the minimum the result is inconclusive.

See the [full study](../examples/penguins/study.fat) for three species, three years and nested claims.

## Fatlib

The [small count example](../examples/counts/study.fat) is ready to run.

```fat
fatlib "demo-1"

source sample using snapshot
  url "https://github.com/IMNOTAKAU/fat/tree/main/examples/counts"
  file "metrics.json" sha256 "c311e5d1998bf30e280823b02bc10f3d0b4438f5115efccb8e12d85e36c001bd"
  assume "Synthetic counts illustrate a descriptive comparison."

claim majority "More than half of these observations qualify."
  from sample
  share observed / total > 50%
```

The observed share is 12/20. This rule compares counts directly.

The header names the evidence release. Each source declares its adapter, URL, one or more pinned files and one or more assumptions, in that order. Use `snapshot` for one JSON file of measurements. For additional methods, install [Fatlib 0.1.0](https://github.com/IMNOTAKAU/fatlib) separately. Place `import Fatlib.Statistics` before the header to use `source sample using statistics` with a CSV headed `value`. The metrics are `mean`, `median`, `n`, `min`, `max` and `sample_sd`. Use `import Fatlib.Survival` for `using survival` with CSV columns `group,time,event`, group treated or control and event 0 or 1. Test the result with `survival comparison`. Each claim has a quoted statement followed by `from SOURCE` and one comparison, or by `all(...)` alone.

| Expression | Question |
| --- | --- |
| `share hits / total > 50%` | Does the observed fraction strictly exceed the target (0–100%)? |
| `baseline.loss > model.loss` | Is the first number larger? Either side can be a finite numeric literal if the other is a metric. |
| `interval estimate.bounds above 0` | Is the entire interval positive? Touching or crossing zero is inconclusive. |
| `survival comparisons.group` | Does the named result meet the [signed log-rank rule](fatlib.md#rules)? |
| `all(first, second)` | Do both named claims hold? |

A dot in a metric path selects a nested key. Quote names containing spaces or starting with digits, and names such as `"share"` that would otherwise start a rule. Quoted operands denote paths. Numeric literals follow JSON number syntax and use the same integer or floating-point representation as the JSON evaluator.

## Shared syntax and checks

- Use UTF-8. Indentation and line breaks are for readability. A `#` outside a string starts a comment through the end of the line. Double-quoted strings use JSON escapes.
- IDs start with a lowercase ASCII letter and may contain lowercase ASCII letters, digits, hyphens and underscores, up to 64 characters total. Dependencies can point forward. Each `all(...)` takes one or more distinct claim IDs. Cycles and unknown references are errors.
- `--compile` checks syntax and emits a JSON definition without reading evidence. To run the exported definition, save it beside the original source. The original [v1](format.md) and [v2](fatlib.md) JSON formats remain valid inputs.
- Run the file without `--compile` to check sources, resolve references and evaluate rules. Add `--json` for a report or `--lean` to check the decisions. The report hashes the exact source bytes, including comments and whitespace. A change of format changes this hash even when all results agree.
- Syntax errors include a filename, line and column. The CLI exits with 2 on invalid input and 1 when a `--require` claim lacks support.

In Python, `fat.compile_fat(text)` returns the definition as a dictionary and `fat.evaluate(path)` runs the study. The parser accepts only the declarations and rules above. See the [formal boundary](format.md#formal-boundary) for the scope of the Lean proof.
