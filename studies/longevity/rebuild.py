"""Rebuild the two extracts from frozen public MPD mirrors. No network at analysis time."""

import csv
import hashlib
import io
from pathlib import Path
from urllib.request import urlopen

BASE = (
    "https://raw.githubusercontent.com/Rika321/itp-atlas/"
    "b9577c7f901030dbc0af2a726a4f64a3a47d85c1/data/raw/lifespancharts/"
)
COHORTS = {
    2009: ("ACA", "233b7c109ad084d519637304d3404e876833c4086a6c22d7b4a2c03400480e16"),
    2013: (
        "ACA_mid",
        "e4f2faa8286db0a9b9503f5a753164a31e7475dd4ed0f8dc0ed417e7844bad27",
    ),
}


def extract(year, arm, expected):
    with urlopen(f"{BASE}ITP_C{year}_Lifespan.csv", timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Changed source for {year}")
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["id", "site", "sex", "arm", "days", "event"])
    for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))):
        if row["group"] not in ("Control", arm):
            continue
        if row["population"] != "UM-HET3" or row["cohort"] != f"C{year}":
            raise ValueError("unexpected source cohort")
        event = {("dead", "True"): 1, ("removed", "False"): 0}[
            row["status"], row["dead"]
        ]
        writer.writerow(
            [
                row["id"],
                row["site"].lower(),
                row["sex"],
                "aca" if row["group"] == arm else "control",
                row["age(days)"],
                event,
            ]
        )
    return out.getvalue().encode("ascii")


if __name__ == "__main__":
    for cohort, (group, digest) in COHORTS.items():
        raw = extract(cohort, group, digest)
        target = Path(__file__).with_name(f"c{cohort}.csv")
        target.write_bytes(raw)
        print(target.name, hashlib.sha256(raw).hexdigest())
