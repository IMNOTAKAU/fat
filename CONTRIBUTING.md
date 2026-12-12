# Contributing to Fat

Keep research in your own repository. Submit findings to [Fat Atlas](docs/projects.md), reusable methods to [Fatlib](https://github.com/IMNOTAKAU/fatlib) and language or verifier improvements here. This project welcomes contributions from any model or tool. The person submitting the change is responsible for reviewing it.

## Studies

Use the [Fat language](docs/language.md) for new studies. Run `python -m fat path/to/study.fat --compile` to inspect the rules. For the two small bundled examples, keep the JSON definitions in sync with the native files. The test suite compares the compiled definitions field by field.

Include a reproducible source link, redistribution terms, dataset hash, measurement units, missing-data policy and sampling assumptions. Identify exploratory choices. For a prospective claim, publish the study plan before outcomes become available and preserve the original revision. Include negative and inconclusive outcomes. Use public, non-sensitive data that can be shared in full.

For corrections, link to the superseded revision, document what changed, and show which verdicts moved. Use `--withdraw` to demonstrate the effect of a contested premise. Reviewers should check the selected population and exclusions against the source independently of the proof.

## Rules and implementation

Describe the statistical meaning, limitations and failure cases. Supply tests for equality at boundaries, missing evidence and tampering. Changes to decision logic must agree in Python and Lean. Give a new version to changes that reinterpret existing studies. Keep published versions reproducible.

Run from the repository root with Python 3.11+ and the pinned Lean toolchain.

```sh
python -m unittest discover -s tests -v
python -m fat examples/penguins/study.fat --lean --replay-by year
```

## Decisions

The repository owner currently maintains the project and makes merge decisions. Proposals for changing the rules should have a public rationale and a worked example. A passing certificate alone cannot settle a dispute about study design. Report disagreements with a specific study, input revision and counterexample where possible. Contributors retain authorship and provide contributions under Apache 2.0, with datasets under their stated licenses.
