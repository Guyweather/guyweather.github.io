"""Test the three-hour alignment hypothesis on two additional dates."""

import sys, json, hashlib
from zipfile import ZipFile
from datetime import datetime
from single_audit import HERE, UTC, validate, compare, VARIABLES

EXTRA = HERE / "validation_retained/20261214/late_runs.zip"
SHA = "1c22ce8fd2a0f787ae116828d632d5c5ee8f1b9faf94035253737ddfc47d80c8"


def extra_runs():
    issues = [
        datetime(2026, m, d, h, tzinfo=UTC)
        for m, d in [(8, 15), (11, 10)]
        for h in range(0, 24, 6)
    ]
    if hashlib.sha256(EXTRA.read_bytes()).hexdigest() != SHA:
        raise ValueError("Wrong replication bundle")
    with ZipFile(EXTRA) as z:
        return {
            i: validate(json.loads(z.read(i.strftime("%Y%m%dT%HZ.json"))), i)
            for i in issues
        }


def report(path):
    frame = compare(path, extra_runs())
    sample = frame[frame.delta.between(0, 5)]
    grouped = sample.groupby(["lead", sample.delta.mod(3).rename("hour_mod_3")])
    scores = grouped[["exact", "within", *VARIABLES]].sum()
    scores.insert(0, "checks", grouped.size())
    return scores


if __name__ == "__main__":
    table = report(sys.argv[1])
    print(table.to_string())
    table.to_csv(sys.argv[2])
