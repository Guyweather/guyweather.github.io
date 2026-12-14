"""Compare nominal previous-day features to three explicit native GFS cycles.

A matching value cannot authenticate a cycle. Never issue receipts here.
"""

from datetime import datetime, timedelta
from hashlib import file_digest
import json
import math
from pathlib import Path
import sys
from zipfile import ZipFile

import pandas as pd
from forecast_features import SITES
from phase1_replay import PIN

ROOT = Path(__file__).parent / "validation_retained"
ISSUES = {"2026-01-01T00:00:00Z", "2026-02-01T06:00:00Z", "2026-03-01T12:00:00Z"}
UNITS = {
    ":TMP:2 m above ground:": "K",
    ":RH:2 m above ground:": "%",
    ":UGRD:10 m above ground:": "m s**-1",
    ":VGRD:10 m above ground:": "m s**-1",
}


def verified(path, expect):
    with Path(path).open("rb") as f:
        if file_digest(f, "sha256").hexdigest() != expect:
            raise ValueError("Source checksum mismatch")


def sources():
    first = ROOT / "20261211/gfs-era5-pairs.json"
    rest = ROOT / "20261213/expansion.zip"
    verified(first, "59becac2eabc72bee58e69dd9473e6bda5c6eb4cf203166fcc279f6a6a3121d4")
    verified(rest, "bb21798f9d7939f7bf9eb50dd9d2a41061018fd03c1423bc045ee1af1219b1e2")
    with ZipFile(rest) as z:
        return json.loads(first.read_bytes()) + json.loads(
            z.read("gfs-era5-expansion-pairs.json")
        )


def points(records):
    groups = {}
    for r in records:
        lead = r["lead_hours"]
        if lead > 168 or r["field"].startswith(":APCP:"):
            continue
        issue = datetime.fromisoformat(r["issue"])
        valid = datetime.fromisoformat(r["valid"])
        code = r["field"]
        if (
            r["issue"] not in ISSUES
            or r["site"] not in SITES
            or lead not in range(24, 169, 24)
            or valid != issue + timedelta(hours=lead)
            or r["start_step"] != lead
            or r["end_step"] != lead
            or r["units"] != UNITS.get(code)
            or not math.isfinite(r["value"])
            or f"d={issue:%Y%m%d%H}:" not in r["index"]
            or not r["source"].endswith(
                f"/gfs.{issue:%Y%m%d}/{issue:%H}/atmos/gfs.t{issue:%H}z.pgrb2.0p25.f{lead:03d}"
            )
        ):
            raise ValueError("Invalid source metadata")
        key = (r["site"], valid.strftime("%Y-%m-%dT%H:%M"), lead // 24)
        values = groups.setdefault(
            key, dict(issue=r["issue"], grid=(r["grid_lat"], r["grid_lon"]))
        )
        if code in values or values["grid"] != (r["grid_lat"], r["grid_lon"]):
            raise ValueError("Duplicate or spatial mismatch")
        values[code] = r["value"]
    if len(groups) != 126 or any(
        set(x) != set(UNITS) | {"issue", "grid"} for x in groups.values()
    ):
        raise ValueError("Incomplete native coverage")
    return groups


def crosscheck(native, df):
    paired = df.set_index(["location", "time", "lead"], verify_integrity=True)
    output = []
    for (site, valid, lead), x in sorted(native.items()):
        row = paired.loc[(site, valid, lead)]
        if (row.lat, row.lon) != (SITES[site]["lat"], SITES[site]["lon"]):
            raise ValueError("Incorrect target location")
        u, v = x[":UGRD:10 m above ground:"], x[":VGRD:10 m above ground:"]
        record = dict(
            site=site,
            native_issue=x["issue"],
            valid_utc=valid,
            nominal_day=lead,
            grid_lat=x["grid"][0],
            grid_lon=x["grid"][1] - 360 if x["grid"][1] > 180 else x["grid"][1],
            issuance_verified=False,
        )
        for label, a, b, resolution in [
            ("temperature_c", x[":TMP:2 m above ground:"] - 273.15, row.f0, 0.1),
            ("humidity_pct", x[":RH:2 m above ground:"], row.f2, 1),
            ("wind_kmh", math.hypot(u, v) * 3.6, row.f3, 0.1),
        ]:
            if not math.isfinite(b):
                raise ValueError("Missing forecast")
            record["native_" + label] = a
            record["training_" + label] = b
            record["within_half_step_" + label] = abs(a - b) <= resolution / 2 + 1e-10
        output.append(record)
    return pd.DataFrame(output)


if __name__ == "__main__":
    verified(sys.argv[1], PIN)
    with ZipFile(sys.argv[1]) as z, z.open("paired.parquet") as f:
        frame = pd.read_parquet(f)
    report = crosscheck(points(sources()), frame)
    report.to_csv(sys.argv[2], index=False, float_format="%.9f")
    flags = report.filter(like="within_half_step")
    print(flags.sum(), "all three", flags.all(axis=1).sum(), "of", len(report))
