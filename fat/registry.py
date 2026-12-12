"""Portable findings. Network replay downloads pinned inputs, never repository code."""

import json
import re
import subprocess
from hashlib import sha256
from pathlib import Path

from . import __version__, compile_fat, evaluate
from .engine import require, unique

ATLAS = "IMNOTAKAU/fat-atlas"
MAX_BYTES = 16 * 1024 * 1024


def digest(report):
    canonical = json.dumps(
        report, sort_keys=True, separators=(",", ":"), allow_nan=False
    )
    return sha256(canonical.encode()).hexdigest()


def check_path(path):
    require(
        isinstance(path, str) and 0 < len(path) < 220, "expected a short relative path"
    )
    for part in path.split("/"):
        require(
            re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", part)
            and not part.endswith("."),
            "unsafe input path",
        )
        require(
            not re.fullmatch(
                r"(?i:con|nul|prn|aux|com[0-9]|lpt[0-9])", part.split(".")[0]
            ),
            "reserved path",
        )
    return path


def validate(record):
    require(type(record) is dict, "invalid record")
    for key in (
        "repo",
        "revision",
        "study",
        "study_sha256",
        "report_sha256",
        "title",
        "focus",
        "fat",
    ):
        require(
            isinstance(record.get(key), str) and record[key].strip(), f"missing {key}"
        )
    require(
        len(record["title"]) <= 160 and record["title"].isprintable(), "invalid title"
    )
    require(
        re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", record["repo"]),
        "expected GitHub owner/repo",
    )
    require(
        re.fullmatch(r"[0-9a-f]{40}", record["revision"]), "expected full Git commit"
    )
    require(check_path(record["study"]).endswith(".fat"), "expected a .fat file")
    for field in ("study_sha256", "report_sha256"):
        require(re.fullmatch("[0-9a-f]{64}", record[field]), "expected SHA-256")
    require(record["fat"] == __version__, f"requires fat-bio {record['fat']}")


def inputs(raw):
    spec = compile_fat(raw.decode("utf-8-sig"))
    files = {}
    for source in spec["sources"]:
        if spec["version"] == 1:
            path = check_path(source["file"])
            require("/" not in path and path.endswith(".csv"), "expected a local CSV")
            pin = source["sha256"]
        else:
            require(
                source["kind"] in ("snapshot", "survival", "statistics"),
                "unsupported source",
            )
            require(len(source["files"]) == 1, "expected one file per source")
            name, pin = next(iter(source["files"].items()))
            path = check_path(source["id"] + "/" + name)
            require(path.count("/") == 1, "expected a local filename")
        require(re.fullmatch(r"[0-9a-f]{64}", pin), "invalid input digest")
        require(path not in files or files[path] == pin, "conflicting source digests")
        files[path] = pin
    require(
        len(files) <= 32 and len({k.casefold() for k in files}) == len(files),
        "invalid or ambiguous file set",
    )
    return files


def prepare(path, title, focus):
    path = Path(path).resolve()

    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(path.parent), *args], stderr=subprocess.PIPE
        )

    rel = path.relative_to(
        Path(git("rev-parse", "--show-toplevel").decode().strip())
    ).as_posix()
    check_path(rel)
    url = git("remote", "get-url", "origin").decode().strip().removesuffix(".git")
    repo = re.fullmatch(
        r"(?:git@github.com:|https://github.com/)([\w.-]+/[\w.-]+)", url
    )
    require(repo, "expected GitHub origin")
    revision = git("rev-parse", "HEAD").decode().strip()
    body = path.read_bytes()
    files = inputs(body)
    for filename in [rel] + [(Path(rel).parent / f).as_posix() for f in files]:
        local = path.parent / Path(filename).relative_to(Path(rel).parent)
        require(
            local.resolve().is_relative_to(path.parent)
            and local.stat().st_size <= MAX_BYTES,
            "invalid local input",
        )
        require(
            git("show", f"{revision}:{filename}") == local.read_bytes(),
            f"commit exact bytes first: {filename}",
        )
    report = evaluate(path)
    require(focus in report["results"], "choose a claim using --focus")
    record = {
        "repo": repo[1],
        "revision": revision,
        "study": rel,
        "study_sha256": report["study_sha256"],
        "report_sha256": digest(report),
        "title": title,
        "focus": focus,
        "fat": __version__,
    }
    validate(record)
    return record


def fetch(url):
    from urllib.request import urlopen

    with urlopen(url, timeout=25) as response:
        data = response.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, "file exceeds the 16 MiB replay limit")
    return data


def lookup(identifier):
    require(re.fullmatch(r"FAT-[0-9]{6}", identifier), "expected FAT-000001 style ID")
    data = fetch(
        f"https://raw.githubusercontent.com/{ATLAS}/main/records/{identifier}.json"
    )
    record = json.loads(data, object_pairs_hook=unique)
    require(
        type(record) is dict and record.get("id") == identifier, "registry ID mismatch"
    )
    return record


def reproduce(record, local=None):
    """Verify both the study digest and the canonical result. No code is fetched."""
    from tempfile import TemporaryDirectory

    validate(record)
    with TemporaryDirectory() as tmp:
        if local:
            root = Path(local).resolve()
            path = (root / record["study"]).resolve()
            require(path.is_relative_to(root), "path outside project")
            raw = path.read_bytes()
        else:
            url = f"https://raw.githubusercontent.com/{record['repo']}/{record['revision']}/{record['study']}"
            raw = fetch(url)
            path = Path(tmp) / "study.fat"
            path.write_bytes(raw)
        require(
            sha256(raw).hexdigest() == record["study_sha256"], "study SHA-256 mismatch"
        )
        pins = inputs(raw)
        if not local:
            from concurrent.futures import ThreadPoolExecutor

            def download(item):
                name, pin = item
                data = fetch(url.rsplit("/", 1)[0] + "/" + name)
                require(sha256(data).hexdigest() == pin, f"{name}: SHA-256 mismatch")
                target = path.parent / name
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(data)

            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(download, pins.items()))
        report = evaluate(path)
        require(record["focus"] in report["results"], "missing focus claim")
        require(digest(report) == record["report_sha256"], "report SHA-256 mismatch")
        return report
