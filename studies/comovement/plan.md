# Later-cohort test of paired control survival

This is a retrospective test. Published summaries already identify unusual cohorts, including Jackson females in 2022, and describe a sensitivity result for Michigan males in 2021 ([Maeyens et al.](https://doi.org/10.64898/2026.10.21.760720)). We have not calculated the paired endpoint for either year. The first 16 cohort years (2004–2020, excluding 2008) motivated this question.

## Frozen test

Use individual untreated UM-HET3 control records in the [ITP](https://phenome.jax.org/projects/ITP1) for 2021 and 2022. Include all three sites. Within each site, year and sex, integrate Kaplan–Meier survival from birth to day 1,000. Censor removals at their recorded age. Keep ties at risk for deaths at that time. Require follow-up to the horizon or zero remaining survival. Use an equal weight for each site-year.

1. Estimate separate male and female baselines for each site by averaging its 16 historical restricted means. Freeze these six values.
2. For each test year and sex, subtract each site's baseline, then subtract the mean of the three differences. This removes a common shift across sites.
3. For each year compute the sum across sites of the male deviation times the female deviation. Predict a strictly positive sum in **both years**. Report each sign and the pooled normalized sum (sum of products divided by the product of the two Euclidean norms). A positive pooled value cannot rescue a failed year.
4. Report the outcome as incomplete if either cohort lacks usable individual ages, censoring or site labels. Keep any alternative endpoints separate. Two years can test direction but cannot establish a mechanism or provide precise inference. Do not refit on later outcomes.

The historical input is the [frozen ITP Atlas mirror](https://github.com/Rika321/itp-atlas/blob/b9577c7f901030dbc0af2a726a4f64a3a47d85c1/data/processed/itp_lifespan_all.csv), SHA-256 `68350484bf02a6a16cd866aa7d7f8761bc0ec96467c2d33d3de0d6b22547baea`.
