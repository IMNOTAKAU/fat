# Palmer penguins

This retrospective example asks whether more than half of each species in a given study year weighed at least 4,000 grams. We require 15 measured birds per group and use the [v1 score rule](../../docs/format.md#rate-claims). The threshold was chosen while exploring the dataset. The analysis has no preregistration.

The source contains 344 rows. Two have no recorded mass, one Adélie in 2007 and one Gentoo in 2009. The nine cohorts use 342 observations. Sex, island and other differences in sampling may influence the estimates. This study makes no claim of a causal species effect or independent replication.

## Read a result

For the 2008 Chinstrap cohort, 5 of 18 birds meet the threshold. With a target of 50%, the squared difference is (500 − 900)² = 160,000. The decision threshold is 4 × 18 × 50 × 50 = 180,000. The observed gap falls inside that bound, so the result is inconclusive. In 2009, 6 of 24 meet the threshold and 360,000 exceeds 240,000. The result contradicts the proposed majority.

Run from the repository root.

```sh
python -m biowitness examples/penguins/study.json --json --replay-by year
```

Each species contributes 2007 → 2008 and 2008 → 2009. Chinstrap contributes the one unresolved later outcome followed by the one abstention of the score rule. These pairs share observations, so interpreting them as independent trials would overstate the evidence.

## Source

Allison Marie Horst, Alison Presmanes Hill and Kristen B. Gorman, [palmerpenguins](https://doi.org/10.5281/zenodo.3960218). Field data by Kristen Gorman and Palmer Station Antarctica LTER. See [Gorman, Williams and Fraser (2014)](https://doi.org/10.1371/journal.pone.0090081).

The file [penguins.csv](penguins.csv) is copied byte-for-byte from [upstream commit 8957207](https://github.com/allisonhorst/palmerpenguins/blob/8957207b78d6ccd1b4654a9dd9c9041b657478ab/inst/extdata/penguins.csv) under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). [study.json](study.json) records its SHA-256 digest.
