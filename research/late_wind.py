"""Offline wind-only extension, never used for publishing forecasts."""

from datetime import datetime
import hashlib, json, math, sys, tempfile
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
from zipfile import ZipFile
import pandas as pd
from prospective_check import vector, seal, paired_errors, AS_OF
from single_audit import (
    ORIGIN,
    UTC,
    HOUR,
    HERE,
    read_runs,
    NAMES,
    SITES,
    VARIABLES,
    PIN,
)
from phase1_inference import _load

LOCK = HERE / "late_wind_lock.json"
WIND = VARIABLES[3]
START = datetime(2026, 12, 19, tzinfo=UTC)
URL = "https://archive-api.open-meteo.com/v1/archive?" + urlencode(
    dict(
        latitude=",".join(str(SITES[n]["lat"]) for n in NAMES),
        longitude=",".join(str(SITES[n]["lon"]) for n in NAMES),
        hourly=WIND,
        wind_speed_unit="kmh",
        timezone="GMT",
        models="era5",
        start_date="2026-12-19",
        end_date="2026-12-21",
    )
)


def build(run, predict, *, origin=ORIGIN, cutoff=AS_OF):
    received, group = run
    if not origin <= received <= cutoff < origin + 120 * HOUR:
        raise ValueError("Unavailable cycle")
    rows = []
    for site in NAMES:
        row = group[site]
        for lead in (5, 6, 7):
            for offset in (0, 3):
                i = lead * 24 + offset
                valid = origin + i * HOUR
                if row["time"][i] != valid.strftime("%Y-%m-%dT%H:%M"):
                    raise ValueError("Wrong valid time")
                raw = row[WIND][i]
                fallback = site == "Karasabai" and lead in (5, 6)
                y = raw if fallback else predict([vector(row, i, site, valid, lead)])
                if not math.isfinite(y):
                    raise ValueError("Invalid wind")
                rows.append(
                    dict(
                        site=site,
                        valid=valid.isoformat(),
                        nominal_day=lead,
                        variable=WIND,
                        raw=raw,
                        model="raw" if fallback else "mlp",
                        value=round(max(0.0, y), 4),
                    )
                )
    return rows


def wind_model(archive):
    filename = WIND + "_mlp.joblib"
    pin = (
        pd.read_csv(HERE / "phase1_replay.csv")
        .set_index(["variable", "model"])
        .sha256.loc[(WIND, "mlp")]
    )
    with Path(archive).open("rb") as f, tempfile.TemporaryDirectory() as tmp:
        if hashlib.file_digest(f, "sha256").hexdigest() != PIN:
            raise ValueError("Wrong training archive")
        with ZipFile(f) as z:
            (Path(tmp) / filename).write_bytes(z.read(filename))
        return _load(tmp, WIND, "mlp", pin)


def forecasts(archive):
    return build(read_runs([ORIGIN])[ORIGIN], wind_model(archive))


def references(batch, start=START):
    ref = {}
    hours = [start + i * HOUR for i in range(72)]
    for i, (name, x) in enumerate(zip(NAMES, batch, strict=True)):
        if (
            x.get("location_id", 0) != i
            or x["utc_offset_seconds"] != 0
            or x["timezone"] != "GMT"
            or not abs(x["latitude"] - SITES[name]["lat"]) <= 0.26
            or not abs(x["longitude"] - SITES[name]["lon"]) <= 0.26
            or x["hourly_units"] != {"time": "iso8601", WIND: "km/h"}
            or x["hourly"]["time"] != [t.strftime("%Y-%m-%dT%H:%M") for t in hours]
        ):
            raise ValueError("ERA5 reference mismatch")
        for t, v in zip(hours, x["hourly"][WIND], strict=True):
            if type(v) not in (int, float) or not math.isfinite(v) or v < 0:
                raise ValueError("Invalid ERA5 wind")
            ref[name, t.isoformat(), WIND] = v
    return ref


def verify(rows):
    if seal(rows) != json.loads(LOCK.read_text()):
        raise ValueError("Wind lock mismatch")


def score(rows, target):
    verify(rows)
    if datetime.now(UTC) < START + 72 * HOUR:
        raise ValueError("Window still open")
    with urlopen(URL, timeout=90) as r:
        if r.url != URL or r.status != 200:
            raise ValueError("Unexpected response")
        body = r.read()
    table = paired_errors(rows, references(json.loads(body)))
    if table.n.to_dict() != {
        (WIND, "mlp", 5): 10,
        (WIND, "mlp", 6): 10,
        (WIND, "mlp", 7): 12,
        (WIND, "raw", 5): 2,
        (WIND, "raw", 6): 2,
    }:
        raise ValueError("Incomplete comparison")
    folder = Path(target)
    folder.mkdir(exist_ok=False)
    (folder / "era5.json").write_bytes(body)
    (folder / "source.txt").write_text(
        URL + "\n" + datetime.now(UTC).isoformat() + "\n"
    )
    table.to_csv(folder / "diagnostic.csv")


if __name__ == "__main__":
    rows = forecasts(sys.argv[1])
    if sys.argv[2] == "freeze":
        if datetime.now(UTC) >= START:
            raise ValueError("Too late")
        with LOCK.open("x") as f:
            json.dump(seal(rows), f, indent=2)
    elif sys.argv[2] == "score":
        score(rows, sys.argv[3])
    elif sys.argv[2] != "verify":
        raise ValueError("Unknown mode")
    verify(rows)
    print(seal(rows))
