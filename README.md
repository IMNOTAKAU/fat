# Fat

**Fat : Biology :: Lean : Mathematics**

[![Verify](https://github.com/IMNOTAKAU/fat/actions/workflows/check.yml/badge.svg)](https://github.com/IMNOTAKAU/fat/actions/workflows/check.yml)
[![License](https://img.shields.io/badge/license-Apache_2.0-blue.svg)](LICENSE)

**Which biological claims still hold when the evidence changes?**

Fat checks a claim against a pinned dataset, reports the uncertainty, and tracks which other claims rely on it. You can export a standalone Lean 4 certificate that checks the decision from the selected measurements.

Write claims in [`.fat`](docs/language.md). This one asks whether more than half the Gentoo penguins in 2007 weighed at least 4 kg.

```fat
claim gentoo-2007
  from palmer where species = "Gentoo" and year = "2007"
  share(body_mass_g >= 4000) > 50% minimum 15
```

All 34 measured birds met the cutoff. The score rule supports the claim. Change the filters in the [complete study](examples/penguins/study.fat) to ask the same question about another cohort.

## A prediction that failed

Do unusually long-lived male and female control mice appear at the same labs in the same years? Across 9,591 mice in 16 cohorts, the adjusted correlation was +0.369. We [froze a test](studies/comovement/plan.md) for two later cohorts. The first 594 additional mice gave **−0.156 across three labs**. The prediction required both years to be positive. The 2022 endpoint remains unavailable in this release.

```sh
python -m fat studies/comovement.fat
```

The [analysis](studies/comovement/README.md) includes the control records, assumptions and sensitivity checks. The [five claims](studies/comovement.fat) are a separate collection so the original Fatlib replay stays reproducible.

## Fatlib · v0.3

Fatlib is the evidence library for Fat. It includes two research replays with pinned datasets and [48 linked claims](studies/fatlib.fat). Each study has a source record, explicit assumptions and a reproducible statistical analysis. The [Fatlib guide](docs/fatlib.md) explains how to add evidence and compare revisions.

| Study | Question | What we found |
| --- | --- | --- |
| [Cancer replication](studies/cancer/README.md) | Can information from the original paper predict replication? | 42 of 97 effects replicated by direction and significance. The predictor's advantage over baseline is uncertain. |
| [Mouse longevity](studies/longevity/README.md) | Does the pooled survival result survive removal of any single site? | Three of four cohort-by-sex comparisons retained support. Omitting Texas changed the 2009 female result to inconclusive. |

The two studies use public records from published experiments. Lean checks the verdicts derived from numerical inputs. It does not certify the underlying measurements or statistical estimates.

## Try it

Fat runs on Python 3.11+ with no runtime dependencies. The repository includes the datasets.

```sh
git clone https://github.com/IMNOTAKAU/fat.git
cd fat
python -m fat examples/penguins/study.fat
python -m fat studies/fatlib.fat
python -m fat studies/fatlib.fat --json > fatlib.json
python -m fat studies/fatlib.fat --withdraw itp-aca-2009-f --against fatlib.json
```

### Start with a simple proportion

```sh
python -m fat examples/penguins/study.fat --replay-by year
```

**Do more than half the birds weigh at least 4 kg?** Our [worked example](examples/penguins/README.md) uses 342 measured penguins from the Palmer Archipelago. We ask this separately for three species across three years.

| Species | 2007 | 2008 | 2009 | Supported every year? |
| --- | --- | --- | --- | --- |
| Gentoo | 34/34 | 45/46 | 43/43 | Supported |
| Adélie | 10/49 | 16/50 | 13/52 | Contradicted |
| Chinstrap | 5/26 | **5/18** | 6/24 | Contradicted |

The Chinstrap sample in 2008 is **inconclusive**. Only five birds cleared the cutoff, but the score interval reaches 51.3%. The other two years contradict the claim that a majority cleared it every year.

### Withdraw one observation set

```sh
python -m fat examples/penguins/study.fat --withdraw gentoo-2008
```

The Gentoo claim for all three years becomes inconclusive. The other species keep their original verdicts. The report retains the calculation behind the withdrawn decision.

### Check the reasoning with Lean

Install [Lean via elan](https://lean-lang.org/install/). The repository pins Lean 4.35.0. The first run may download the toolchain.

```sh
python -m fat examples/penguins/study.fat --lean --save-lean replay.lean
lean replay.lean
python -m fat studies/fatlib.fat --lean --save-lean Fatlib.lean
lean Fatlib.lean
```

Anyone with the same Lean toolchain can check the exported file offline. It includes the [kernel](fat/Kernel.lean), numerical inputs and a theorem for each verdict. Use a new filename for each export. The CLI refuses to overwrite existing files.

**What the certificate establishes.** Given the selected measurements, cutoffs and withdrawal choices, the recorded decisions follow from the declared rule. Lean recomputes the counts and the exact integer comparisons. Choosing the right population, trusting the measurements and interpreting the result remain scientific judgments. See the [formal boundary](docs/format.md#formal-boundary).

## Use from an agent or another project

```sh
python -m pip install .
fat examples/penguins/study.fat --compile
fat examples/penguins/study.fat --json --require gentoo-every-year
```

`--compile` prints the study definition as JSON without running the study. `--json` runs the study and prints its report. The evaluator accepts both `.fat` and the original JSON definitions.

JSON output includes source hashes, included and missing record indices, assumptions, counts, intervals, dependency edges and withdrawals. The CLI exits with 0 after a successful run, 1 when a required claim lacks support, and 2 on invalid inputs or failed verification. A contradicted claim is a valid result.

```python
from fat import evaluate

report = evaluate("examples/penguins/study.fat", withdraw=["gentoo-2008"])
assert report["results"]["gentoo-every-year"]["verdict"] == "inconclusive"
```

## What the penguin example tells us

The public example has six adjacent-year comparisons. One later outcome was inconclusive. A simple raw-share baseline agreed with all five resolved outcomes. The score rule agreed with four and abstained on one. This small retrospective demonstration supplies **no evidence of an advantage** over the baseline.

## Contribute

- [Write a .fat file](docs/language.md)
- [Fatlib format and revision history](docs/fatlib.md)
- [Proportion study specification](docs/format.md)
- [Contribution guidelines and governance](CONTRIBUTING.md)
- Run `python -m unittest discover -s tests -v`. Lean integration tests run when Lean is installed. CI requires Lean.

[Apache 2.0](LICENSE) covers the code and documentation. Separate terms apply to the [cancer extract](studies/cancer/README.md), [mouse records](studies/longevity/README.md) and [penguin data](examples/penguins/README.md#source).
