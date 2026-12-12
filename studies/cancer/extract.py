"""Emit a reduced extract of the two CC BY 4.0 author tables on stdout."""

import csv
import hashlib
import io
import sys
from urllib.request import urlopen

SOURCES = {
    "a27y9": "44a532e70d34aa59f2972ccf05103f03b6bf8fd6f82ef855f792980f439cc4ca",
    "dgjyv": "c0ef5cd7e780e84e6c7fa645571afa241e5a87cfe486e2058499fc076622ab11",
}
# Zero-based columns in the hash-pinned OSF transformed all-outcome CSV.
COLUMNS = {
    "paper": 0,
    "experiment": 1,
    "effect": 2,
    "repeat": 3,
    "original_claim": 5,
    "original_n": 7,
    "representative": 23,
    "original_p": 49,
    "replication_p": 55,
    "scale_before_conversion": 61,
    "original_estimate": 88,
    "replication_estimate": 91,
    "replication_se": 95,
    "unadjusted_se": 67,
}
# Author-pooled effect-level values used only as cross-checks.
AUDIT = {"published_p": 117, "published_estimate": 118, "published_direction": 104}


def read(key, raw):
    if hashlib.sha256(raw).hexdigest() != SOURCES[key]:
        raise ValueError(f"OSF hash mismatch for {key}")
    reader = csv.reader(io.StringIO(raw.decode("cp1252"), newline=""), strict=True)
    next(reader)
    return list(reader)


def extract(outcomes, effects):
    checks = {tuple(row[:3]): row for row in read("dgjyv", effects)}
    buf = io.StringIO(newline="")
    out = csv.writer(buf, lineterminator="\n")
    out.writerow([*COLUMNS, *AUDIT])
    for row in read("a27y9", outcomes):
        ref = checks[tuple(row[:3])]
        out.writerow(
            [row[i] for i in COLUMNS.values()] + [ref[i] for i in AUDIT.values()]
        )
    return buf.getvalue().encode("utf-8")


if __name__ == "__main__":

    def download(key):
        with urlopen(f"https://osf.io/download/{key}/", timeout=60) as response:
            return response.read()

    sys.stdout.buffer.write(extract(download("a27y9"), download("dgjyv")))
