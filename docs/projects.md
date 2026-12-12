# Independent experiments

Start with `fat init my-experiment`. This creates a new directory with a study, 20 synthetic observations and Git line-ending settings. Replace the observations, source URL, assumptions, digest and rule together. Compute a digest with `python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('observations.csv').read_bytes()).hexdigest())"`.

No registry account is needed to run a local study. Keep your scripts and raw data under your own control. To share a finding, commit its portable inputs to a public GitHub repository. Publish only records that you have rights to share. Certificates can contain selected values in plain text.

## Submit a finding

In a public checkout with a GitHub origin, choose a primary claim, then review the local draft.

```sh
fat publish study.fat --focus majority --title "Is the observed share above half?"
fat publish study.fat --focus majority --title "Is the observed share above half?" --submit
```

Only the second command contacts GitHub. It verifies the pinned public source files, then uses `gh` to create an issue in [Fat Atlas](https://github.com/IMNOTAKAU/fat-atlas). The public receipt includes the title, repository, full commit, study path, primary claim, Fat version and two digests. GitHub identity and scientific provenance are reviewed before indexing. Never attach private observations.

For a public snapshot keep the small summary in Git. Link large datasets and their hashes from the research repository. Archive stable versions with persistent identifiers when possible. One portable study can reference up to 32 distinct inputs, each at most 16 MiB. Filenames use ASCII letters, digits, hyphens, underscores and periods. Relative paths are checked. Exact, case-sensitive file names and consistent LF text avoid checkout differences.

## Reproduce a revision

```sh
fat reproduce FAT-000003
fat reproduce FAT-000003 --lean
fat reproduce FAT-000003 --record records/FAT-000003.json --local ../fat-labs
```

The last form runs offline with a matching Atlas record and study checkout. Pin the Fat version in that record. For an imported method install the pinned [Fatlib release](https://github.com/IMNOTAKAU/fatlib/releases/tag/v0.1.0). The verifier compares the hash of the original study bytes, every referenced file, and the canonical JSON report. It refuses a mismatch. GitHub must retain public access to upstream inputs for online replay.

A changed scientific question gets a new ID. A corrected study is also a new record with a link to its predecessor. Formal verification, reproduction from the underlying observations and independent empirical replication require distinct evidence. The [registry](https://github.com/IMNOTAKAU/fat-atlas) documents review.
