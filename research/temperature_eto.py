"""Offline impact of changing only the temperature term in the candidate."""

import hashlib, json, sys
from urllib.parse import parse_qsl, urlsplit, urlencode
from zipfile import ZipFile
import numpy as np
import pandas as pd
from eto_window import DATA, compare, weather, SOLAR, MET
from eto_daily import daily_eto
from temperature_check import (
    calibration,
    december,
    KEYS,
    DAY,
    DEC,
    HOUR,
    NAMES,
    VARIABLES,
    ZIP,
    vector,
    load_models,
)
from forecast_features import SITES

FLUX = DATA / "dec_flux.zip"
PIN = "900f90b5e84a119f086773fd8bae2532567c93599b618f5d3471b5d3a565951c"
ANCHOR = pd.Timestamp("2026-12-01")


def radiation(payload, url, weather_rows, keys):
    parts = urlsplit(url)
    params = dict(parse_qsl(parts.query))
    params["hourly"] = ",".join(keys)
    if (
        payload["url"] != parts._replace(query=urlencode(params)).geturl()
        or hashlib.sha256(payload["body"].encode()).hexdigest() != payload["sha256"]
    ):
        raise ValueError("Wrong radiation source")
    batch = json.loads(payload["body"])
    for x, y in zip(batch, weather_rows, strict=True):
        if (
            any(
                x.get(k) != y.get(k)
                for k in (
                    "location_id",
                    "latitude",
                    "longitude",
                    "elevation",
                    "timezone",
                    "utc_offset_seconds",
                )
            )
            or x["hourly"]["time"] != y["hourly"]["time"]
            or x["hourly_units"] != {"time": "iso8601", **dict.fromkeys(keys, "W/m²")}
        ):
            raise ValueError("Mismatched radiation")
        for k in keys:
            values = x["hourly"][k]
            if len(values) != 192 or any(
                type(v) not in (int, float) or not np.isfinite(v) or v < 0
                for v in values
            ):
                raise ValueError("Bad radiation")
    return [r["hourly"] for r in batch]


def recent(models, offsets, humidity_offsets=None, humidity_rows=None):
    if humidity_offsets is not None and (
        not humidity_offsets.index.is_unique
        or set(humidity_offsets.index)
        != {(site, lead) for site in NAMES for lead in range(1, 8)}
        or not humidity_offsets.between(-100, 100).all()
    ):
        raise ValueError("Invalid humidity calibration")
    era, gfs = december()
    if hashlib.sha256(FLUX.read_bytes()).hexdigest() != PIN:
        raise ValueError("Wrong solar archive")
    with ZipFile(FLUX) as z, ZipFile(ZIP) as w:

        def read(model, rows, keys):
            f = model + ".json"
            return radiation(
                json.loads(z.read(f)), json.loads(w.read(f))["url"], rows, keys
            )

        obs = read("era5", era, [SOLAR])
        forecast = read(
            "gfs_seamless", gfs, [f"{SOLAR}_previous_day{i}" for i in range(1, 8)]
        )
    records = []
    times = [DEC + (i - 24) * HOUR for i in range(192)]
    for site, a, b, sun, flux in zip(NAMES, era, gfs, obs, forecast, strict=True):
        if a["elevation"] != b["elevation"]:
            raise ValueError("Inconsistent elevation")
        ref = {t: tuple(a["hourly"][v][i] for v in MET) for i, t in enumerate(times)}
        measured = dict(zip(times, sun[SOLAR], strict=True))
        for lead in range(1, 8):
            raw = {v: b["hourly"][f"{v}_previous_day{lead}"] for v in VARIABLES}
            rs = dict(zip(times, flux[f"{SOLAR}_previous_day{lead}"], strict=True))
            xs = [vector(raw, i, site, t, lead) for i, t in enumerate(times)]
            baseline, original, adjusted = {}, {}, {}
            for i in range(24, 192):
                t = times[i]
                baseline[t] = (xs[i][0], xs[i][2], xs[i][3])
                seq = xs[i - 23 : i + 1]
                temp, rh = models[0](seq), models[2](seq)
                wind = (
                    xs[i][3]
                    if site == "Karasabai" and lead in (5, 6)
                    else models[3](seq[-1:])
                )
                if not np.isfinite([temp, rh, wind]).all():
                    raise ValueError("Invalid prediction")
                original[t] = (temp, min(100.0, max(0.0, rh)), max(0.0, wind))
                corrected = original[t][1]
                if humidity_offsets is not None:
                    corrected = min(
                        100.0, max(0.0, corrected - humidity_offsets.loc[site, lead])
                    )
                if humidity_rows is not None:
                    humidity_rows.append(
                        (site, lead, t, ref[t][1], xs[i][2], original[t][1], corrected)
                    )
                adjusted[t] = (
                    temp - offsets.loc[site, lead],
                    corrected,
                    original[t][2],
                )
            for n in range(6):
                day = (DEC + n * 24 * HOUR).date()

                def et(m, r):
                    return daily_eto(
                        day, m, r, SITES[site]["lat"], a["elevation"], "research"
                    )["eto_mm_day"]

                records.append(
                    (
                        site,
                        lead,
                        day.isoformat(),
                        et(ref, measured),
                        et(baseline, rs),
                        et(original, rs),
                        et(adjusted, rs),
                    )
                )
    return pd.DataFrame(
        records,
        columns=["site", "lead", "day", "reference", "raw", "original", "adjusted"],
    )


def historical(history, humidity_calibration=None):
    original = compare(history, DATA / "flux.zip")
    changed = history.copy()
    dates = []
    for i in range(1, 22):
        start = ANCHOR - (5 + 7 * i) * DAY
        offsets = calibration(history, start)
        mask = (history.time >= start) & (history.time < start + 7 * DAY)
        subset = history.loc[mask].join(offsets, on=KEYS)
        changed.loc[mask, "a0"] = subset.a0 - subset.offset
        if humidity_calibration is not None:
            bias = humidity_calibration(history, start)
            rh = subset.join(bias.rename("rh_bias"), on=KEYS)
            changed.loc[mask, "a2"] = (rh.a2 - rh.rh_bias).clip(0, 100)
        dates.extend(str((start + j * DAY).date()) for j in range(6))
    adjusted = compare(changed, DATA / "flux.zip")
    keys = ["site", "lead", "day"]
    frame = original.set_index(keys)
    right = adjusted.set_index(keys)
    if not frame[["reference", "raw"]].equals(right[["reference", "raw"]]):
        raise ValueError("Comparators changed")
    frame["adjusted"] = right.wind_fallback
    frame = frame.reset_index().rename(columns={"wind_fallback": "original"})
    return frame[frame.day.isin(dates)][
        keys + ["reference", "raw", "original", "adjusted"]
    ]


def evaluate(frame, days):
    if (
        len(frame) != 42 * days
        or frame.duplicated(["day", "site", "lead"]).any()
        or set(frame.site) != set(NAMES)
        or set(frame.lead) != set(range(1, 8))
        or frame.day.nunique() != days
        or frame.groupby(["site", "day"]).reference.nunique().max() != 1
    ):
        raise ValueError("Incomplete comparison")
    values = frame[["reference", "raw", "original", "adjusted"]].to_numpy()
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Invalid ET0")
    rows = []
    for (site, lead), g in frame.groupby(["site", "lead"]):
        for key in ("raw", "original", "adjusted"):
            error = g[key] - g.reference
            rows.append(
                dict(
                    site=site,
                    lead=lead,
                    method=key,
                    n=len(error),
                    mae=error.abs().mean(),
                    bias=error.mean(),
                    mse=(error**2).mean(),
                )
            )
    return pd.DataFrame(rows)


def run(history, models, target):
    output = []
    for period, data, days in [
        ("december", recent(models, calibration(history, ANCHOR)), 6),
        ("historical", historical(history), 126),
    ]:
        table = evaluate(data, days)
        print(period, table.groupby("method")[["mae", "bias", "mse"]].mean())
        output.append(table.assign(period=period))
    pd.concat(output).to_csv(target, index=False, float_format="%.5f")


if __name__ == "__main__":
    run(weather(sys.argv[1]), load_models(sys.argv[1]), sys.argv[2])
