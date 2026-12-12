"""Optional online rebuild. Requires openpyxl. Run from any directory."""

import csv
import hashlib
import io
from pathlib import Path
from urllib.request import urlopen

import openpyxl


def fetch(url, digest):
    with urlopen(url, timeout=60) as response:
        raw = response.read()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"input changed: {url}")
    return io.BytesIO(raw)


def extract():
    historical = fetch(
        "https://raw.githubusercontent.com/Rika321/itp-atlas/b9577c7f901030dbc0af2a726a4f64a3a47d85c1/data/processed/itp_lifespan_all.csv",
        "68350484bf02a6a16cd866aa7d7f8761bc0ec96467c2d33d3de0d6b22547baea",
    )
    first = [
        (
            int(r["cohort"][1:]),
            r["site"],
            r["sex"],
            r["id"],
            int(r["age(days)"]),
            r["status"],
        )
        for r in csv.DictReader(io.TextIOWrapper(historical, encoding="utf-8"))
        if r["group"] == "Control" and r["population"] == "UM-HET3"
    ]
    workbook = fetch(
        "https://raw.githubusercontent.com/QuantCell/body-weight-geroprotector-efficacy/97a655660de7aaf6a25e3f5e7e3802d20762fe19/data/inputs/ITP_bodyweight_all_cohorts.xlsx",
        "bad1d2113547c2b69296be90717145ef4fbc0edd56e0b51fc8e2046cd58a7e9e",
    )
    book = openpyxl.load_workbook(workbook, read_only=True, data_only=True)
    entries = iter(book["Sheet1"].values)
    headers = next(entries)
    rows = []
    for values in entries:
        r = dict(zip(headers, values, strict=True))
        if r["group"] != "Control" or r["population"] != "UM-HET3":
            continue
        if (r["status"], r["dead"]) not in (("dead", 1), ("removed", 0)):
            raise ValueError("unexpected outcome")
        rows.append(
            (
                int(r["cohort"][1:]),
                r["site"],
                r["sex"],
                r["id"],
                r["lifespan_days"],
                r["status"],
            )
        )
    book.close()
    if len(first) != 9591 or sorted(first) != sorted(r for r in rows if r[0] <= 2020):
        raise ValueError("historical records disagree across mirrors")
    if len(rows) != 10185:
        raise ValueError("unexpected control count")
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["year", "site", "sex", "id", "days", "status"])
    writer.writerows(sorted(rows))
    return output.getvalue().encode("ascii")


if __name__ == "__main__":
    data = extract()
    Path(__file__).with_name("controls.csv").write_bytes(data)
    print(hashlib.sha256(data).hexdigest())
