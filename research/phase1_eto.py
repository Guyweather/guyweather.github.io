"""Reconstruct September 2025 ET0 from archived nominal offsets, never issue advice."""

import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zipfile import ZipFile
import numpy as np
import pandas as pd
from eto_daily import daily_eto
from forecast_features import SITES, UNITS
from phase1_replay import PIN

ZIP = Path(__file__).parent / "validation_retained/20261214/eto.zip"
DIGEST = "3e3f7933d50b8f107054ef0a086483890980486fe1121fd18e340759d287d071"
START = datetime(2025, 9, 1, tzinfo=timezone.utc)
TIMES = [START + timedelta(hours=i) for i in range(72)]
LABELS = [t.strftime("%Y-%m-%dT%H:%M") for t in TIMES]
MET = ["temperature_2m", "relative_humidity_2m", "wind_speed_10m"]
SOLAR = "shortwave_radiation"


def response(z, site, kind):
    data = json.loads(z.read(site["name"] + "_" + kind + ".json"))
    params = parse_qs(urlsplit(data["request"]).query)
    if any(
        float(params[k][0]) != site[key]
        for k, key in (("latitude", "lat"), ("longitude", "lon"))
    ):
        raise ValueError("Site mismatch")
    res = data["response"]
    if kind == "elevation":
        return res["elevation"][0]
    model = "era5" if kind == "era5" else "gfs_seamless"
    units = (
        {k: UNITS[k] for k in MET} | {SOLAR: "W/m²"}
        if kind == "era5"
        else {f"{SOLAR}_previous_day{i}": "W/m²" for i in range(1, 8)}
    )
    if (
        params["models"] != [model]
        or res["utc_offset_seconds"] != 0
        or res["timezone"] != "GMT"
        or res["hourly"]["time"] != LABELS
        or res["hourly_units"] != {"time": "iso8601", **units}
    ):
        raise ValueError("Wrong model, UTC hours or units")
    for key in units:
        a = np.asarray(res["hourly"][key], dtype=float)
        if (
            a.shape != (72,)
            or not np.isfinite(a).all()
            or (key.startswith(SOLAR) and (a < 0).any())
        ):
            raise ValueError("Incomplete or invalid data")
    return res


def calculate(pairs):
    if hashlib.sha256(ZIP.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("ET0 archive mismatch")
    if len(pairs) != 3024 or pairs.duplicated(["location", "time", "lead"]).any():
        raise ValueError("Expected 6 sites x 7 offsets x 72 distinct hours")
    output = []
    with ZipFile(ZIP) as z:
        if json.loads(z.read("failures.json")):
            raise ValueError("Acquisition failures")
        for name, site in sorted(SITES.items()):
            elev = response(z, site, "elevation")
            ref = response(z, site, "era5")
            raw = response(z, site, "gfs")
            if (
                not np.isfinite(elev)
                or ref["elevation"] != elev
                or raw["elevation"] != elev
            ):
                raise ValueError("Inconsistent elevation")
            era = ref["hourly"]
            observed = dict(zip(TIMES, zip(*(era[k] for k in MET)), strict=True))
            radiation = dict(zip(TIMES, era[SOLAR], strict=True))
            for lead in range(1, 8):
                g = pairs[(pairs.location == name) & (pairs.lead == lead)].sort_values(
                    "time"
                )
                if (
                    g.time.tolist() != LABELS
                    or not (g.lat == site["lat"]).all()
                    or not (g.lon == site["lon"]).all()
                    or any(not np.array_equal(g[k].values, era[k]) for k in MET)
                ):
                    raise ValueError("Alignment or ERA5 value mismatch")
                forecast = dict(
                    zip(
                        TIMES,
                        g[["f0", "f2", "f3"]].itertuples(index=False, name=None),
                        strict=True,
                    )
                )
                flux = dict(
                    zip(
                        TIMES, raw["hourly"][f"{SOLAR}_previous_day{lead}"], strict=True
                    )
                )
                for i in (0, 1):
                    day = TIMES[24 * i].date()

                    def et(w, r, label):
                        return daily_eto(day, w, r, site["lat"], elev, label)[
                            "eto_mm_day"
                        ]

                    ref_value = et(observed, radiation, "ERA5")
                    raw_value = et(forecast, flux, "GFS nominal previous day")
                    output.append(
                        dict(
                            site=name,
                            date=day.isoformat(),
                            previous_day=lead,
                            elevation_m=elev,
                            era5_mm=ref_value,
                            raw_gfs_mm=raw_value,
                            radiation_only_mm=et(observed, flux, "sensitivity only"),
                            error_mm=raw_value - ref_value,
                            issuance_verified=False,
                            publication_allowed=False,
                        )
                    )
    return pd.DataFrame(output)


def extract(path):
    with Path(path).open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != PIN:
            raise ValueError("Training archive mismatch")
        with ZipFile(f) as z, z.open("paired.parquet") as data:
            df = pd.read_parquet(data)
    return (
        df[df.time.isin(LABELS)]
        .drop(columns=["precipitation", "f1"])
        .sort_values(["location", "lead", "time"])
    )


if __name__ == "__main__":
    pairs = extract(sys.argv[1])
    report = calculate(pairs)
    report.to_csv(sys.argv[2], index=False, float_format="%.8f")
    if len(sys.argv) > 3:
        pairs.to_csv(sys.argv[3], index=False)
    print(
        "ET0 pilot rows",
        len(report),
        "unique site-days",
        report.groupby(["site", "date"]).ngroups,
        "MAE mm/day",
        report.error_mm.abs().mean(),
    )
