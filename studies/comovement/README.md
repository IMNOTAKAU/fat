# Do male and female control mice have unusually long lives in the same labs and years?

**The first later cohort failed the prediction.** The historical correlation was +0.369 across 48 site-year pairs. We [fixed a directional test](https://github.com/IMNOTAKAU/fat/blob/40cf31faf555927dad171c9a6ceb59107aaa4bb3/studies/comovement/plan.md) before computing the later endpoints. It required a positive sum of paired deviations in both 2021 and 2022. The 2021 sum was −40.09 days². That alone contradicts the conjunction. A complete two-year estimate still needs the 2022 individual records.

Run from the repository root. The first command works offline with Python 3.11+. The second also requires Lean.

```sh
python -m fat studies/comovement.fat --json
python -m fat studies/comovement.fat --lean
```

## What changed in 2021?

Of 594 untreated mice, 584 died during observation and 10 were censored. Each entry below shows days above or below the expected survival for that sex and laboratory after removing the 2021 shift common to all three laboratories.

| Laboratory | Female deviation, days | Male deviation, days | Same direction |
| --- | ---: | ---: | --- |
| Jackson | +0.23 | −45.27 | No |
| Michigan | +3.13 | +18.90 | Yes |
| Texas | −3.37 | +26.37 | No |

The correlation is −0.156 across **three** points. This does not establish a negative population relationship. Female deviations were small at all three sites, and modest sampling changes could reverse the sign. This is a retrospective test with known published summaries. The [plan](plan.md) records that prior exposure.

## Historical calculation

The [adapter](../../fat/comovement.py) uses 9,591 controls in 16 cohort years from 2004 through 2020, with no 2008 cohort. It integrates the Kaplan–Meier survival curve from birth through 1,000 days in each sex, site and year. Deaths at a given age count before removals at that age. The calculation assumes independent, non-informative censoring within each group.

Within each sex, subtract the site's 16-year average and then subtract the average residual across the three sites in that year. Correlate the resulting female and male deviations, weighting each lab-year equally. For later years, keep all six historical baselines fixed. Report the sign of each year's sum of products separately. The normalized sum across both later years remains null until both are present.

- 31 of 48 historical pairs agreed in direction. Dropping any one year gives correlations from +0.301 to +0.445. Dropping any one lab gives +0.316 to +0.441.
- Removing 2018 and 2020 together, selected after inspecting their contributions, reduced the correlation to +0.199.
- An exploratory two-sided permutation check gives approximately 0.049. It shuffles whole male cohort years against female years, preserving each three-site vector. The replay uses 99,999 shuffles, Python seed 271210 and a plus-one correction. This assumes exchangeability across years. Lab-specific trends can violate it. The original exploratory calculation with two million shuffles gave 0.04859.

Lab-year pairs share baselines. Individual mouse counts do not measure the number of independent replications. [Maeyens et al.](https://doi.org/10.64898/2026.10.21.760720) modeled sex-specific site-year variation with a diagonal covariance structure. This analysis asks about paired deviations in restricted means. Its results do not establish that a common laboratory exposure caused the pattern.

## Data and verification

[Mouse Phenome Database, MPD:ITP1](https://phenome.jax.org/projects/ITP1), The Jackson Laboratory, RRID:SCR_003212. See [Strong et al. for C2021](https://doi.org/10.1007/s11357-025-01881-6), the [cohort bibliography](https://github.com/QuantCell/body-weight-geroprotector-efficacy/blob/97a655660de7aaf6a25e3f5e7e3802d20762fe19/data/inputs/itp_experiment_references.csv), [MPD terms](https://phenome.jax.org/about/termsofuse) and [QuantCell data terms](https://github.com/QuantCell/body-weight-geroprotector-efficacy/blob/97a655660de7aaf6a25e3f5e7e3802d20762fe19/DATA_LICENSE.md).

[Rebuild](rebuild.py) with `python studies/comovement/rebuild.py` and optional `openpyxl` installed. This downloads two hash-pinned mirrors, filters untreated UM-HET3 controls and regenerates [controls.csv](controls.csv). The 9,591 historical records match between [ITP Atlas](https://github.com/Rika321/itp-atlas/blob/b9577c7f901030dbc0af2a726a4f64a3a47d85c1/data/processed/itp_lifespan_all.csv) and the [QuantCell workbook](https://github.com/QuantCell/body-weight-geroprotector-efficacy/blob/97a655660de7aaf6a25e3f5e7e3802d20762fe19/data/inputs/ITP_bodyweight_all_cohorts.xlsx) on year, site, sex, mouse ID, age and outcome. These are mirrors of the same underlying observations. The 594 additional records come from QuantCell alone.

The [2022 paper](https://doi.org/10.1007/s11357-026-02201-2) reports summary outcomes. Medians alone cannot reconstruct the area under the survival curve. The 2022 claim is inconclusive because this dataset ends in 2021.

Python computes survival estimates, deviations, correlations and sensitivity checks. Lean checks the comparisons of computed metrics and the conjunction in [the study](../comovement.fat). Source accuracy and statistical assumptions remain outside the proof.
