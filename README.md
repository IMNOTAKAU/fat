# Fat

**Fat : Biology :: Lean : Mathematics**

I've been wondering since I was 14, why do we have to die?

How is it that we can manipulate singular silicon atoms, yet remain so blind when it comes to carbon?

I find it a colossal embarrassment for our species.

Maths got slaughtered in 2026 and I fucking loved it.

It's time to kill biology the same way.

---

[![Verify](https://github.com/IMNOTAKAU/fat/actions/workflows/check.yml/badge.svg)](https://github.com/IMNOTAKAU/fat/actions/workflows/check.yml) · [Atlas](https://imnotakau.github.io/fat-atlas/) · [Language](docs/language.md) · [Fatlib](https://github.com/IMNOTAKAU/fatlib) · [Labs](https://github.com/IMNOTAKAU/fat-labs)

Write a claim, pin its evidence, and check which conclusions survive a change in assumptions. Runs offline on Python 3.11+ with zero runtime dependencies. Install the wheel to get just the verifier and CLI.

```sh
python -m pip install https://github.com/IMNOTAKAU/fat/releases/download/v0.6.0/fat_bio-0.6.0-py3-none-any.whl
fat doctor
fat init my-experiment
cd my-experiment
fat run study.fat
```

The starter uses 20 synthetic observations. 18 qualify, so the score rule supports the claim. Change the target to 90% and run it again. The verdict becomes inconclusive.

```fat
claim majority
  from demo
  share(value >= 1) > 50% minimum 15
```

## Work locally

Each experiment lives in its own folder or repository. Keep an HTTPS provenance URL, assumptions, a relative data path and the SHA-256 of each file in the study. [Write your first study](docs/language.md). You can also run `fat study.fat` or call `fat.evaluate(path)` from Python.

| Command | Result |
| --- | --- |
| `fat study.fat --compile` | Inspect the JSON definition without reading evidence |
| `fat study.fat --json` | Emit a machine-readable report with source hashes |
| `fat study.fat --withdraw majority` | Recalculate with one claim withheld |
| `fat study.fat --lean --save-lean proof.lean` | Verify the decisions and export the certificate |

[Lean](https://lean-lang.org/install/) is optional. We test Lean 4.35.0. Run `fat doctor --lean` to include it. Lean checks the decision rules applied to the supplied numerical inputs. The measurements, statistical estimates and scientific interpretation require separate review. See [proof scope](docs/format.md#formal-boundary).

## Publish and reproduce

```sh
fat reproduce FAT-000003 --json
fat publish study.fat --focus majority --title "My research question"
```

The first command retrieves the pinned definition and inputs for one [Atlas](https://imnotakau.github.io/fat-atlas/) finding. It recomputes the report and checks its hash. It never downloads or runs analysis scripts. For a snapshot this verifies the supplied numbers against the rules. To recompute estimates from raw records, follow the linked study instructions separately.

The second command prints a **local submission draft** for a study committed to a GitHub repository with an origin remote. Use exact bytes in Git, including line endings. Push your public inputs before adding `--submit`. That flag fetches and verifies the published files, then opens a public review issue via the authenticated GitHub CLI. Keep private data local. [Submission and replay details](docs/projects.md).

## What lives where

- **Fat** contains the compiler, verifier, CLI and two small [penguin](examples/penguins/README.md) and [count](examples/counts/study.fat) examples.
- **[Fatlib](https://github.com/IMNOTAKAU/fatlib)** provides optional reusable scientific methods. The `fatlib` header denotes the [collection schema](docs/fatlib.md). Plain collections using snapshots need no extra package.
- **[Fat Labs](https://github.com/IMNOTAKAU/fat-labs)** holds our raw inputs, analyses, failed predictions and reports. The research adapters from 0.5 now live there. Use its portable .fat files with this release. To replay the unmodified 0.5 definitions, use the [archived release](https://github.com/IMNOTAKAU/fat/releases/tag/v0.5.0).
- **[Fat Atlas](https://github.com/IMNOTAKAU/fat-atlas)** indexes findings from independent repositories. You control where your research lives.

[Contribute](CONTRIBUTING.md) · [Apache 2.0](LICENSE) · [Penguin attribution](examples/penguins/README.md#source)
