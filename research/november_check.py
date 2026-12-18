"""Fixed post-archive replay. No issuance attribution, training or promotion."""

from datetime import datetime
import json, hashlib, sys, math
from urllib.parse import urlencode
from zipfile import ZipFile
import pandas as pd
from single_audit import SITES, NAMES, VARIABLES, UNITS, UTC, HOUR, HERE
from prospective_check import vector, load_models

ZIP = HERE / "validation_retained/20261214/november.zip"
DIGEST = "7ad7556f05952da9432b804d62049e030288a623114af38be5d02e34ad8e0967"
START = datetime(2026, 11, 26, tzinfo=UTC)
HOURS = [START + i * HOUR for i in range(120)]
LABELS = [t.strftime("%Y-%m-%dT%H:%M") for t in HOURS]


def batch(record, model, control=False):
    start = START - 120 * HOUR if control else START
    return validated_batch(record, model, start, 120)


def validated_batch(record, model, start, count):
    if model not in ("era5", "gfs_seamless"):
        raise ValueError("Unknown model")
    labels = [(start + i * HOUR).strftime("%Y-%m-%dT%H:%M") for i in range(count)]
    era = model == "era5"
    host = (
        "archive-api.open-meteo.com/v1/archive"
        if era
        else "previous-runs-api.open-meteo.com/v1/forecast"
    )
    units = (
        UNITS
        if era
        else {f"{v}_previous_day{d}": UNITS[v] for d in range(1, 8) for v in VARIABLES}
    )
    url = (
        "https://"
        + host
        + "?"
        + urlencode(
            dict(
                latitude=",".join(str(SITES[n]["lat"]) for n in NAMES),
                longitude=",".join(str(SITES[n]["lon"]) for n in NAMES),
                hourly=",".join(units),
                models=model,
                timezone="GMT",
                wind_speed_unit="kmh",
                start_date=str(start.date()),
                end_date=str((start + (count - 1) * HOUR).date()),
            )
        )
    )
    if (
        record["url"] != url
        or hashlib.sha256(record["body"].encode()).hexdigest() != record["sha256"]
    ):
        raise ValueError("Unexpected source")
    data = json.loads(record["body"])
    for i, (n, x) in enumerate(zip(NAMES, data, strict=True)):
        if (
            x.get("location_id", 0) != i
            or x["utc_offset_seconds"] != 0
            or x["timezone"] != "GMT"
            or not abs(x["latitude"] - SITES[n]["lat"]) <= (0.26 if era else 0.10)
            or not abs(x["longitude"] - SITES[n]["lon"]) <= (0.26 if era else 0.10)
            or x["hourly_units"] != {"time": "iso8601", **units}
            or x["hourly"]["time"] != labels
        ):
            raise ValueError("Site, units or time mismatch")
        for key in units:
            vals = x["hourly"][key]
            if len(vals) != count or any(
                type(v) not in (int, float) or not math.isfinite(v) for v in vals
            ):
                raise ValueError("Invalid series")
            if key.startswith(VARIABLES[0]):
                if not -80 < min(vals) <= max(vals) < 65:
                    raise ValueError("Temperature")
            elif min(vals) < 0 or (key.startswith(VARIABLES[2]) and max(vals) > 100):
                raise ValueError("Physical bounds")
    return data


def inputs(control=False):
    prefix = "control_" if control else ""
    if hashlib.sha256(ZIP.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Wrong bundle")
    with ZipFile(ZIP) as z:
        return [
            batch(json.loads(z.read(prefix + m + ".json")), m, control)
            for m in ("era5", "gfs_seamless")
        ]


def check_control(frame):
    era, gfs = inputs(True)
    d = (
        frame[frame.time >= "2026-11-21"]
        .set_index(["location", "lead", "time"], verify_integrity=True)
        .sort_index()
    )
    if len(d) != 5040:
        raise ValueError("Unexpected overlap")
    counts = [0, 0]
    for site, a, b in zip(NAMES, era, gfs, strict=True):
        for lead in range(1, 8):
            rows = d.loc[(site, lead), :].loc[a["hourly"]["time"]]
            for j, v in enumerate(VARIABLES):
                counts[0] += int((rows[v] != a["hourly"][v]).sum())
                counts[1] += int(
                    (rows["f" + str(j)] != b["hourly"][f"{v}_previous_day{lead}"]).sum()
                )
    print("ERA5 and GFS mismatches across 20,160 paired entries each", counts)
    if any(counts):
        raise ValueError("Control mismatch")


def replay(models):
    era, gfs = inputs()
    rows = []
    for site, a, b in zip(NAMES, era, gfs, strict=True):
        if a["elevation"] != b["elevation"]:
            raise ValueError("Elevation mismatch")
        for lead in range(1, 8):
            raw = {v: b["hourly"][f"{v}_previous_day{lead}"] for v in VARIABLES}
            xs = [vector(raw, i, site, t, lead) for i, t in enumerate(HOURS)]
            for i, x in enumerate(xs):
                for j, v in enumerate(VARIABLES):
                    model = "raw"
                    value = x[j]
                    if j in (0, 2) and i >= 23:
                        value = models[j](xs[i - 23 : i + 1])
                        model = "lstm"
                    elif j == 3 and not (site == "Karasabai" and lead in (5, 6)):
                        value = models[j]([x])
                        model = "mlp"
                    if not math.isfinite(value) or (j == 0 and not -80 < value < 65):
                        raise ValueError("Invalid model output")
                    if j == 2:
                        value = max(0.0, min(100.0, value))
                    if j == 3:
                        value = max(0.0, value)
                    target = a["hourly"][v][i]
                    rows.append(
                        (
                            site,
                            lead,
                            LABELS[i],
                            v,
                            model,
                            abs(x[j] - target),
                            abs(value - target),
                            x[j] - target,
                            value - target,
                            (HOURS[i].hour - 4) % 24,
                        )
                    )
    return pd.DataFrame(
        rows,
        columns=[
            "site",
            "lead",
            "time",
            "variable",
            "model",
            "raw",
            "candidate",
            "raw_delta",
            "delta",
            "local_hour",
        ],
    )


def summary(frame, keys):
    return (
        frame.groupby(keys)
        .agg(
            n=("raw", "size"),
            raw_mae=("raw", "mean"),
            candidate_mae=("candidate", "mean"),
            raw_bias=("raw_delta", "mean"),
            candidate_bias=("delta", "mean"),
        )
        .round(5)
    )


if __name__ == "__main__":
    models = load_models(sys.argv[1])
    with ZipFile(sys.argv[1]) as z, z.open("paired.parquet") as f:
        history = pd.read_parquet(f)
        if pd.to_datetime(history.time, utc=True).max() >= START:
            raise ValueError("Overlapping training archive")
        check_control(history)
    frame = replay(models)
    print(summary(frame, ["variable", "model"]))
    print(summary(frame, ["variable"]))
    summary(frame, ["variable", "site", "lead", "model"]).to_csv(sys.argv[2])
    summary(frame[frame.variable == VARIABLES[0]], ["local_hour", "model"]).to_csv(
        sys.argv[3]
    )
