# Does the acarbose survival finding persist across sites and cohorts?

Two published cohorts of genetically heterogeneous UM-HET3 mice from the National Institute on Aging Interventions Testing Program (ITP) provide 1,778 subjects, 1,682 observed deaths and 96 right-censored removals. We compare the original acarbose arm with its concurrent controls, then repeat the comparison for the corresponding middle arm in the follow-up. Each of the three sites contributes both sexes in both years.

## What reproduces?

| Cohort | Sex | Control → treated median days | Change | Site-stratified p | Sites with positive p < .05 result | Largest p after omitting one site |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2009 | Female | 891 → 939 | +5.4% | .00481 | 1/3 | .05834 |
| 2009 | Male | 807 → 984 | +21.9% | 1.08 × 10⁻¹¹ | 2/3 | .0000892 |
| 2013 | Female | 889 → 933 | +4.9% | .00271 | 1/3 | .04362 |
| 2013 | Male | 832 → 975 | +17.2% | 6.45 × 10⁻⁹ | 3/3 | .0000312 |

All four pooled tests favor the intervention at nominal p < .05. The 2009 female result becomes inconclusive if the Texas site is omitted. The other three retain support under every one-site deletion. Withdrawing a site reduces sample size, so this sensitivity alone cannot identify site bias. Differences in significance between females and males do not establish a sex interaction.

## Replay

Run from the repository root with Python 3.11+. This uses only the bundled extracts and the standard library.

```sh
python -c "import json, pathlib, biowitness.longevity as l; print(json.dumps(l.run(pathlib.Path('studies/longevity')), indent=2))"
```

Each pooled ID has the form `itp-aca-2009-f`. Append `-tjl`, `-um` or `-ut` for The Jackson Laboratory, University of Michigan or University of Texas, respectively. The pooled record includes every two-site recomputation under `leave_one_site_out`. The strongest site has the highest signed log-rank statistic. Results use unrounded values.

The [survival calculations](../../biowitness/survival.py) count each mouse from birth to death or removal. The Kaplan–Meier median is the first day estimated survival reaches or drops below 0.5. Percent changes use the concurrent control median as denominator. Pooled medians are descriptive measures of the combined arms. The pooled test sums site-specific log-rank scores and tie-corrected variances before standardization. Positive Z means fewer observed treated deaths than expected. All tests are two-sided. Support requires positive Z and p < .05. No correction for multiple comparisons was applied.

This is an exploratory reanalysis. The survival estimates assume independent subjects and noninformative censoring within groups. Shared housing, differing removals, selection of a published intervention and protocol changes limit interpretation. Sex, year and site comparisons are descriptive. The analysis addresses mouse survival only.

## Where the published summaries differ

- [Harrison et al. (2014), Table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC3954939/) reports 896 → 939 days and p = .0101 for females in the 2009 cohort. Our extraction gives 891 → 939 and p = .00481. For Jackson females specifically the reported comparison is 918 → 911, while our calculation gives 908 → 911. Even the direction of this small median difference changes. The extract has 36 censored observations among 96 Jackson female controls. The paper reports some removals for a separate investigation. We cannot resolve the discrepancy from the public records alone.
- [Harrison et al. (2019), Tables 1–2](https://pmc.ncbi.nlm.nih.gov/articles/PMC6413665/) reports 830 → 975 days for 2013 males. Our reconstruction gives 832 → 975. Several site medians differ too. The follow-up paper describes a later start than the original, whereas the mirrored cohort files give identical start ages. We retain the published cohort labels and evaluate consistency across cohorts without assuming identical conditions.

## Provenance and reuse

The [Mouse Phenome Database, MPD:ITP1](https://phenome.jax.org/projects/ITP1) (The Jackson Laboratory, RRID:SCR_003212) provides the [2009 workbook](https://phenome.jax.org/getcurationfile?id=798&mode=download) and [2013 workbook](https://phenome.jax.org/getcurationfile?id=762&mode=download). Its [terms of use](https://phenome.jax.org/about/termsofuse) state that contributors waive copyright and related rights to the data and require scholarly citation. Cite the database and both papers when reusing these extracts.

We used the normalized CSV data from matthost/lifespancharts archived by [Rika321/itp-atlas at b9577c7](https://github.com/Rika321/itp-atlas/tree/b9577c7f901030dbc0af2a726a4f64a3a47d85c1/data/raw/lifespancharts) ([archive manifest](https://github.com/Rika321/itp-atlas/blob/b9577c7f901030dbc0af2a726a4f64a3a47d85c1/data/meta/itp_dataset_manifest.json)). This release pins the mirror as its input. We did not independently establish row-level equality with both Excel workbooks.

[rebuild.py](rebuild.py) contains the source SHA-256 hashes. Running `python studies/longevity/rebuild.py` downloads those two historical CSVs and regenerates the extracts. It keeps every row in 2009 ACA and Control, and 2013 ACA_mid and Control, retains subject ID, site, sex and age in days, and maps observed deaths to event 1 and removals to event 0. No outcomes were imputed. [The study loader](../../biowitness/longevity.py) verifies both resulting hashes before analysis.
