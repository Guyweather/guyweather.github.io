"""Frozen secondary temperature analysis. Reuse the original scoring response."""

import sys, hashlib, json
from datetime import datetime
from pathlib import Path
import pandas as pd
from prospective_check import forecasts, seal, LOCK
from score_cohort import references, URL, START, HOUR, UTC
from temperature_check import HERE, VARIABLES, KEYS, NAMES

FILE = HERE / "temperature_results/offsets.csv"
PIN = "842084380f3172487ebb0a0eeffedb853b4731fabe3cf01971b2a28d3fa9296e"
SHADOW = HERE / "temperature_results/shadow.json"


def adjusted(rows):
    if seal(rows) != json.loads(LOCK.read_text()):
        raise ValueError("Original forecast changed")
    if hashlib.sha256(FILE.read_bytes()).hexdigest() != PIN:
        raise ValueError("Wrong offsets")
    offsets = pd.read_csv(FILE).set_index(KEYS, verify_integrity=True).offset
    if set(offsets.index) != {(site, d) for site in NAMES for d in range(1, 8)}:
        raise ValueError("Missing group")
    result = []
    for row in rows:
        if row["variable"] != VARIABLES[0]:
            continue
        lead = row["nominal_day"]
        if row["model"] != ("raw" if lead == 1 else "lstm"):
            raise ValueError("Wrong scope")
        v = row["value"]
        if lead != 1:
            v = round(v - float(offsets.loc[row["site"], lead]), 4)
        if not -80 < v < 65:
            raise ValueError("Invalid temperature")
        result.append(dict(**row, adjusted=v))
    return result


def digest(rows):
    return dict(
        sha256=hashlib.sha256(
            json.dumps(
                rows, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode()
        ).hexdigest(),
        offset_sha256=PIN,
        original_sha256=json.loads(LOCK.read_text())["sha256"],
        adjusted=sum(r["model"] == "lstm" for r in rows),
        raw=sum(r["model"] == "raw" for r in rows),
        publication_allowed=False,
    )


def score(rows, folder):
    if digest(rows) != json.loads(SHADOW.read_text()):
        raise ValueError("Shadow mismatch")
    if datetime.now(UTC) < START + 96 * HOUR:
        raise ValueError("Window still open")
    source, stamp = (folder / "source.txt").read_text().splitlines()
    if source != URL or not START + 96 * HOUR <= datetime.fromisoformat(
        stamp
    ) <= datetime.now(UTC):
        raise ValueError("Wrong reference source or time")
    ref = references(json.loads((folder / "era5.json").read_bytes()))
    errors = []
    for r in rows:
        y = ref[r["site"], r["valid"], r["variable"]]
        for k in ("raw", "value", "adjusted"):
            delta = r[k] - y
            errors.append((r["nominal_day"], k, abs(delta), delta, delta**2))
    data = pd.DataFrame(errors, columns=["day", "arm", "abs", "error", "square"])
    table = data.groupby(["day", "arm"]).agg(
        n=("error", "size"),
        mae=("abs", "mean"),
        bias=("error", "mean"),
        rmse=("square", "mean"),
    )
    table.rmse = table.rmse**0.5
    if len(table) != 12 or not table.n.eq(36).all():
        raise ValueError("Incomplete score")
    return table


if __name__ == "__main__":
    rows = adjusted(forecasts(sys.argv[1]))
    if sys.argv[2] == "freeze":
        if datetime.now(UTC) >= START:
            raise ValueError("Too late")
        with SHADOW.open("x") as f:
            json.dump(digest(rows), f, indent=2)
    elif sys.argv[2] == "score":
        print(score(rows, Path(sys.argv[3])).to_csv())
    elif sys.argv[2] != "verify":
        raise ValueError("Unknown mode")
    if digest(rows) != json.loads(SHADOW.read_text()):
        raise ValueError("Mismatch")
    if sys.argv[2] != "score":
        print(digest(rows))
