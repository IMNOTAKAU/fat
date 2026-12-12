# Can original study statistics predict a cancer biology replication?

**The benchmark is inconclusive.** A rule using the original p-value and sample size scored better on this historical sample than the training-set base rate. With only 19 eligible papers, the estimated gain is compatible with either improvement or harm.

## What reproduced

BioWitness uses the authors’ machine-readable statistical tables to reconstruct the numerical positive subset of Table 1 in [Errington et al., eLife 71601](https://doi.org/10.7554/eLife.71601). The complete study reports 188 outcomes from 158 effects in 50 experiments across 23 papers. We group internal repeats by paper, experiment and effect. We exclude 22 originally null claims, 35 positive claims based on representative images and 4 remaining effects with incomplete numerical pairs. This leaves **97 original positive effects** with 112 replication outcomes in 19 papers.

An original positive claim is the authors’ interpretation. Seven of the eligible original p-values exceed 0.05. A replication counts as successful for this specific endpoint when its estimate points in the original direction with a two-sided p-value below 0.05.

| Replication result | Effects |
| --- | ---: |
| Significant in the original direction | 42 |
| Nonsignificant | 48 |
| Significant in the opposite direction | 7 |

The signed estimate decreased for **94 of 97** effects. Median standardized mean difference (SMD) fell from **2.96 to 0.43**. A nonsignificant outcome alone cannot establish that the original claim was false.

## Reproduce the analysis

Run from the repository root with Python 3.11 or later. The benchmark works offline.

```python
from pathlib import Path
from biowitness.cancer import run

report = run(Path("studies/cancer"))
print(report["counts"])
print(report["benchmark"])
print(report["predictions"][0])
```

The input SHA-256 is checked on every run. To independently compare the included extract with the two original OSF files, run the following command with network access. It holds the downloads in memory.

```sh
python -c "import subprocess,sys,pathlib; p=pathlib.Path('studies/cancer'); data=subprocess.check_output([sys.executable,p/'extract.py']); sys.exit(data!=(p/'effects.csv').read_bytes())"
```

### Reconstructing the endpoint

The authors already converted the estimates onto their common SMD scale, including hazard ratios and correlations. Zero is the null on this scale. The extract preserves the original scale name separately. The reanalysis begins after those transformations.

For the 87 single-outcome effects, use the provided replication estimate and p-value. For the 10 effects with multiple outcomes, apply fixed-effect inverse-variance pooling with the transformed standard errors (`repSE3`). With weights 1/SE², the pooled estimate is the weighted mean, and its z-score is the mean multiplied by the square root of the sum of weights. The code checks the estimates and p-values to relative tolerance 1e−10 and verifies every direction label against the authors’ effect-level table. All 97 agree.

The report also includes an alternate calculation using the earlier standard error column for repeated effects. This sensitivity analysis changes IDs 9.2.4 and 48.1.1, leaving 40 successes. It illustrates how a different choice of standard errors affects the conclusions.

### Predicting outcomes

Each fold holds out an entire paper. The prediction for each held-out effect uses only the original sample size and the project’s p-value computed from original data. Replication estimates, significance labels and other effects in the same paper are excluded from training for that prediction. Tests flip all held-out outcomes and check that the probabilities remain unchanged.

| Predictor | Grouping of remaining papers' effects | Mean Brier score |
| --- | --- | ---: |
| Base rate | All eligible effects | 0.2694 |
| Original p-value | p < 0.005 versus p ≥ 0.005 | 0.2509 |
| Original p-value and sample size | Same p-value split, then n < 10 versus n ≥ 10 | 0.2423 |

For each group, average the binary outcomes within each training paper and give each represented paper one vote. Add one success and one failure for smoothing. The resulting forecast is (1 + sum of paper rates) / (2 + number of represented papers), with a 0.5 fallback for an empty group.

Brier loss is squared error between a probability and the observed binary endpoint. Lower is better. We average losses within each held-out paper before averaging across papers. The improvement over the base rate is **0.0271**. Deleting each paper in turn and refitting all remaining folds gives a normal-approximation jackknife 95% interval of **−0.0404 to 0.0945**. The estimated standard error is the square root of (m−1) times the population variance of the m delete-one differences. This small-sample interval is exploratory.

Under the earlier standard errors, the two-feature score becomes 0.2551 versus 0.2535 with the p-value alone. That reverses their ranking. The cutoffs were chosen retrospectively. Selection into this corpus, data availability, clustering and the definition of success all limit interpretation. Prospective evidence requires a new cohort and rules committed in advance. These data do not support a forecast for a clinical outcome.

## Data credit and provenance

Timothy M. Errington, Maya Mathur, Courtney K. Soderberg, Alexandria Denis, Nicole Perfito, Elizabeth Iorns and Brian A. Nosek, [Investigating the replicability of preclinical cancer biology](https://doi.org/10.7554/eLife.71601), eLife (2021), and the Reproducibility Project: Cancer Biology, [Meta-analysis paper figures and tables](https://osf.io/squy7/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

[extract.py](extract.py) selects statistical columns, renames them, joins audit values by effect ID, and normalizes encoding and line endings. [effects.csv](effects.csv) is an adaptation distributed under the same CC BY 4.0 license. The repository code uses Apache 2.0.

- [Transformed all-outcome CSV](https://osf.io/download/a27y9/) · SHA-256 `44a532e70d34aa59f2972ccf05103f03b6bf8fd6f82ef855f792980f439cc4ca`
- [Transformed effect-level CSV](https://osf.io/download/dgjyv/) · SHA-256 `c0ef5cd7e780e84e6c7fa645571afa241e5a87cfe486e2058499fc076622ab11`
- [Authors’ pooling script](https://osf.io/download/r3uwf/) and [analysis script](https://osf.io/download/czypn/).
- [Reduced extract](effects.csv) · SHA-256 `c5d61249045f47cc35faac833d2e23629894c4b2c917d813a6f06610c2af25aa`
