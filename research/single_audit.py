"""Same-provider cycle diagnostics. Never assigns retrospective availability."""

from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from zipfile import ZipFile
import hashlib, json, sys
import numpy as np
import pandas as pd
from single_collect import url, NAMES, UTC, HOUR, SITES, VARIABLES, SOLAR
from forecast_features import UNITS
from phase1_replay import PIN

HERE = Path(__file__).parent
HISTORY = [
    datetime(2026, m, 1, h, tzinfo=UTC) for m in (7, 10) for h in range(0, 24, 6)
]
ORIGIN = datetime(2026, 12, 14, 12, tzinfo=UTC)
PROSPECTIVE = [ORIGIN - i * 6 * HOUR for i in range(4, -1, -1)]
BUNDLE = HERE / "validation_retained/20261214/single_runs.zip"


def validate(record, issue):
    requested, received = [
        datetime.fromisoformat(record[k]) for k in ("requested", "received")
    ]
    if (
        not issue <= requested <= received
        or record["url"] != url(issue)
        or abs(
            (parsedate_to_datetime(record["server_date"]) - received).total_seconds()
        )
        > 120
        or hashlib.sha256(record["body"].encode()).hexdigest() != record["sha256"]
    ):
        raise ValueError("Source or receipt mismatch")
    data = json.loads(record["body"])
    expected = [(issue + i * HOUR).strftime("%Y-%m-%dT%H:%M") for i in range(240)]
    output = {}
    for i, (name, x) in enumerate(zip(NAMES, data, strict=True)):
        s = SITES[name]
        if (
            x.get("location_id", 0) != i
            or not abs(x["latitude"] - s["lat"]) <= 0.10
            or not abs(x["longitude"] - s["lon"]) <= 0.10
            or x["utc_offset_seconds"] != 0
            or x["timezone"] != "GMT"
            or x["hourly_units"] != {"time": "iso8601", **UNITS, SOLAR: "W/m²"}
            or x["hourly"]["time"] != expected
        ):
            raise ValueError("Unexpected site, time or units")
        for k in VARIABLES:
            vals = x["hourly"][k]
            if len(vals)!=240:
                raise ValueError("Truncated series")
            # Only these 24 hourly predictors enter the four archived lead windows.
            used = [d*24+h for d in range(1,5) for h in range(6)]
            vals = [vals[j] for j in used]
            start = 0
            if len(vals) != 24 or any(
                type(v) not in (int, float) or not np.isfinite(v) for v in vals[start:]
            ):
                raise ValueError(f"Missing or invalid predictor {name} {k} {vals}")
            lo, hi = min(vals[start:]), max(vals[start:])
            if (
                (k == VARIABLES[0] and not -80 < lo <= hi < 65)
                or (k != VARIABLES[0] and lo < 0)
                or (k == VARIABLES[2] and hi > 100)
            ):
                raise ValueError("Invalid physical value")
        output[name] = x["hourly"]
    return received, output


def read_runs(issues):
    if (
        hashlib.sha256(BUNDLE.read_bytes()).hexdigest()
        != "8b4b18d4c473524404f6cd3c7ca07a9c0c52580fa0d6fe6169fe34a8da6c249f"
    ):
        raise ValueError("Wrong single-run archive")
    with ZipFile(BUNDLE) as z:
        return {
            issue: validate(
                json.loads(z.read(issue.strftime("%Y%m%dT%HZ.json"))), issue
            )
            for issue in issues
        }


def compare(archive, runs=None):
    with Path(archive).open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != PIN:
            raise ValueError("Unexpected ZIP")
        with ZipFile(f) as z, z.open("paired.parquet") as parquet:
            df = pd.read_parquet(parquet).set_index(
                ["location", "time", "lead"], verify_integrity=True
            )
    out = []
    for issue, (_, group) in (read_runs(HISTORY) if runs is None else runs).items():
        for site, h in group.items():
            for lead in range(1, 8):
                for delta in range(-6, 12):
                    i = lead * 24 + delta
                    r = df.loc[(site, h["time"][i], lead)]
                    if (r.lat, r.lon) != (SITES[site]["lat"], SITES[site]["lon"]):
                        raise ValueError("Location mismatch")
                    diff = np.abs(
                        np.asarray([h[k][i] for k in VARIABLES])
                        - np.array([r.f0, r.f1, r.f2, r.f3])
                    )
                    if not np.isfinite(diff).all():
                        raise ValueError("Unpaired forecast")
                    matches = diff <= np.asarray([0.05, 0.05, 0.5, 0.05]) + 1e-9
                    out.append(
                        dict(
                            issue=issue.isoformat(),
                            site=site,
                            lead=lead,
                            delta=delta,
                            exact=int(np.all(diff == 0)),
                            within=int(matches.all()),
                            **dict(zip(VARIABLES, matches.astype(int)))
                        )
                    )
    return pd.DataFrame(out)


if __name__ == "__main__":
    frame = compare(sys.argv[1])
    scores = frame.groupby("delta")[["exact", "within", *VARIABLES]].sum()
    scores.insert(0, "checks", frame.groupby("delta").size())
    scores.to_csv(sys.argv[2])
    print(scores.to_string())
    if len(sys.argv) > 3:
        sample = frame[frame.delta.between(0, 5)]
        sample.groupby(["lead", "delta"])[["exact", "within", *VARIABLES]].sum().to_csv(
            sys.argv[3]
        )
