# BioWitness

[![Verify](https://github.com/IMNOTAKAU/biowitness/actions/workflows/check.yml/badge.svg)](https://github.com/IMNOTAKAU/biowitness/actions/workflows/check.yml)
[![License](https://img.shields.io/badge/license-Apache_2.0-blue.svg)](LICENSE)

**Which biological claims still hold when the evidence changes?**

BioWitness checks a claim against a pinned dataset, reports the uncertainty, and tracks which other claims rely on it. You can export a standalone Lean 4 certificate that checks the decision from the selected measurements.

## Evidence library · v0.2

Two research replays ship with pinned datasets and [48 linked claims](studies/library.json). Each study has a source record, explicit assumptions and a reproducible statistical analysis. The [library guide](docs/library.md) explains how to add evidence and compare revisions.

| Study | Question | What we found |
| --- | --- | --- |
| [Cancer replication](studies/cancer/README.md) | Can information from the original paper predict replication? | 42 of 97 effects replicated by direction and significance. The predictor's advantage over baseline is uncertain. |
| [Mouse longevity](studies/longevity/README.md) | Does the pooled survival result survive removal of any single site? | Three of four cohort-by-sex comparisons retained support. Omitting Texas changed the 2009 female result to inconclusive. |

The two studies use public records from published experiments. Lean checks the verdicts derived from numerical inputs. It does not certify the underlying measurements or statistical estimates.

## Try it

Python 3.11+ with no runtime dependencies. The public dataset is included.

```sh
git clone https://github.com/IMNOTAKAU/biowitness.git
cd biowitness
python -m biowitness studies/library.json
python -m biowitness studies/library.json --json > library.json
python -m biowitness studies/library.json --withdraw itp-aca-2009-f --against library.json
```

### Start with a simple proportion

```sh
python -m biowitness examples/penguins/study.json --replay-by year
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
python -m biowitness examples/penguins/study.json --withdraw gentoo-2008
```

The Gentoo claim for all three years becomes inconclusive. The other species keep their original verdicts. The report retains the calculation behind the withdrawn decision.

### Check the reasoning with Lean

Install [Lean via elan](https://lean-lang.org/install/). The repository pins Lean 4.35.0. The first run may download the toolchain.

```sh
python -m biowitness examples/penguins/study.json --lean --save-lean replay.lean
lean replay.lean
python -m biowitness studies/library.json --lean --save-lean library.lean
```

Anyone with the same Lean toolchain can check the exported file offline. It includes the [kernel](biowitness/Kernel.lean), numerical inputs and a theorem for each verdict. Use a new filename for each export. The CLI refuses to overwrite existing files.

**What the certificate establishes.** Given the selected measurements, cutoffs and withdrawal choices, the recorded decisions follow from the declared rule. Lean recomputes the counts and the exact integer comparisons. Choosing the right population, trusting the measurements and interpreting the result remain scientific judgments. See the [formal boundary](docs/format.md#formal-boundary).

## Use from an agent or another project

```sh
python -m pip install .
biowitness examples/penguins/study.json --json --require gentoo-every-year
```

JSON output includes source hashes, included and missing record indices, assumptions, counts, intervals, dependency edges and withdrawals. The CLI exits with 0 after a successful run, 1 when a required claim lacks support, and 2 on invalid inputs or failed verification. A contradicted claim is a valid result.

```python
from biowitness import evaluate

report = evaluate("examples/penguins/study.json", withdraw=["gentoo-2008"])
assert report["results"]["gentoo-every-year"]["verdict"] == "inconclusive"
```

## What the penguin example tells us

The public example has six adjacent-year comparisons. One later outcome was inconclusive. A simple raw-share baseline agreed with all five resolved outcomes. The score rule agreed with four and abstained on one. This small retrospective demonstration supplies **no evidence of an advantage** over the baseline.

## Contribute

- [Library format and revision history](docs/library.md)
- [Proportion study specification](docs/format.md)
- [Contribution guidelines and governance](CONTRIBUTING.md)
- Run `python -m unittest discover -s tests -v`. Lean integration tests run when Lean is installed. CI requires Lean.

[Apache 2.0](LICENSE) covers the code and documentation. Separate terms apply to the [cancer extract](studies/cancer/README.md), [mouse records](studies/longevity/README.md) and [penguin data](examples/penguins/README.md#source).
