"""Score the preregistered December window after ERA5 becomes available."""

import json, math, sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from single_collect import NAMES, UTC, SITES, HOUR, VARIABLES
from forecast_features import UNITS
from prospective_check import LOCK, forecasts, score, seal

START = datetime(2026, 12, 15, tzinfo=UTC)
URL = "https://archive-api.open-meteo.com/v1/archive?" + urlencode(
    dict(
        latitude=",".join(str(SITES[n]["lat"]) for n in NAMES),
        longitude=",".join(str(SITES[n]["lon"]) for n in NAMES),
        hourly=",".join(VARIABLES),
        wind_speed_unit="kmh",
        timezone="GMT",
        models="era5",
        start_date="2026-12-15",
        end_date="2026-12-18",
    )
)


def references(batch, start=START):
    result = {}
    gaps = {}
    hours = [start + i * HOUR for i in range(96)]
    for i, (name, x) in enumerate(zip(NAMES, batch, strict=True)):
        if (
            x.get("location_id", 0) != i
            or x["utc_offset_seconds"] != 0
            or x["timezone"] != "GMT"
            or not abs(x["latitude"] - SITES[name]["lat"]) <= 0.26
            or not abs(x["longitude"] - SITES[name]["lon"]) <= 0.26
            or x["hourly_units"] != {"time": "iso8601", **UNITS}
            or x["hourly"]["time"] != [t.strftime("%Y-%m-%dT%H:%M") for t in hours]
        ):
            raise ValueError("ERA5 site, UTC window or units mismatch")
        for k in VARIABLES:
            for t, v in zip(hours, x["hourly"][k], strict=True):
                if (
                    type(v) not in (int, float)
                    or not math.isfinite(v)
                    or (
                        not -80 < v < 65
                        if k == VARIABLES[0]
                        else v < 0 or (k == VARIABLES[2] and v > 100)
                    )
                ):
                    reason = "missing" if v is None else "invalid"
                    key = f"{t.date()} {name} {k} {reason}"
                    gaps[key] = gaps.get(key, 0) + 1
                    continue
                result[name, t.isoformat(), k] = v
    if gaps:
        raise Incomplete(len(result), gaps)
    return result


class Incomplete(ValueError):
    def __init__(self, valid, gaps):
        super().__init__("ERA5 incomplete or invalid")
        self.valid = valid
        self.gaps = gaps


def main(archive, target, *, probe=False):
    if datetime.now(UTC) < START + 96 * HOUR:
        raise ValueError("Observation window has not closed")
    predictions = forecasts(archive)
    if seal(predictions) != json.loads(LOCK.read_text()):
        raise ValueError("Lock mismatch")
    with urlopen(URL, timeout=90) as r:
        if r.url != URL or r.status != 200:
            raise ValueError("Unexpected response")
        body = r.read()
    import hashlib
    print("ERA5 response SHA256", hashlib.sha256(body).hexdigest())
    try:
        matched = references(json.loads(body))
    except Incomplete as err:
        print("ERA5 valid cells", err.valid, "of", len(NAMES)*96*len(VARIABLES))
        print("ERA5 gaps by UTC date, site, variable and reason", json.dumps(err.gaps,sort_keys=True))
        raise
    if probe:
        print("Complete ERA5 reference available. Probe only, no score.")
        return
    scores = score(predictions, matched)
    if len(scores) != 16 or not (scores.n == 36).all():
        raise ValueError("Unpaired report")
    folder = Path(target)
    folder.mkdir(exist_ok=False)
    (folder / "era5.json").write_bytes(body)
    (folder / "source.txt").write_text(
        URL + "\n" + datetime.now(UTC).isoformat() + "\n"
    )
    scores.to_csv(folder / "diagnostic.csv")


if __name__ == "__main__":
    main(*sys.argv[1:])
