"""Run from repository root. Supply a new scratch directory outside the repository."""

import hashlib
import json
import math
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

GY = ZoneInfo("America/Guyana")
SITES = json.loads(Path("research/locations.json").read_text())
UNITS = dict(
    temperature_2m="°C",
    precipitation="mm",
    wind_speed_10m="km/h",
    relative_humidity_2m="%",
)
BASE = "https://api.open-meteo.com/v1/forecast?"


def url(site):
    return BASE + urlencode(
        dict(
            latitude=site["lat"],
            longitude=site["lon"],
            hourly=",".join(UNITS),
            models="gfs_seamless",
            timezone="America/Guyana",
            forecast_days=10,
            past_days=1,
            wind_speed_unit="kmh",
        )
    )


def validate(data, received):
    if data["utc_offset_seconds"] != -14400 or data["timezone"] != "America/Guyana":
        raise ValueError("timezone")
    start = received.astimezone(GY).replace(hour=0, minute=0, second=0, microsecond=0)
    h = data["hourly"]
    expected = [
        (start + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(-24, 240)
    ]
    if h["time"] != expected:
        raise ValueError("local window")
    for key, unit in UNITS.items():
        if data["hourly_units"][key] != unit or len(h[key]) != 264:
            raise ValueError("unit or length")
        for x in h[key]:
            if type(x) not in (int, float) or not math.isfinite(x):
                raise ValueError("missing or invalid sample")
            if (key != "temperature_2m" and x < 0) or (
                key == "relative_humidity_2m" and x > 100
            ):
                raise ValueError("physical bounds")
    return expected[24][:10]


def request(item):
    i, site, folder = item
    target = folder / f"{i:02}.json"
    result = dict(site=site["name"], passed=False)
    # No automatic retries. Keep failures visible and avoid duplicating requests.
    r = subprocess.run(
        [
            "curl",
            "-q",
            "--silent",
            "--max-time",
            "20",
            "--output",
            str(target),
            "--write-out",
            "%{response_code}|%header{date}|%header{age}",
            url(site),
        ],
        capture_output=True,
        text=True,
    )
    received = datetime.now(timezone.utc)
    result.update(utc=received.isoformat(timespec="seconds"), curl=r.returncode)
    code, date, age = (r.stdout.split("|") + ["", "", ""])[:3]
    result.update(http=code, http_date=date, age=age)
    if r.returncode or code != "200":
        result["error"] = "transport" if r.returncode else "HTTP"
    else:
        raw = target.read_bytes()
        result["sha256"] = hashlib.sha256(raw).hexdigest()
        try:
            data = json.loads(raw)
            result["local_day"] = validate(data, received)
            result["passed"] = True
        except (KeyError, ValueError, TypeError, OverflowError):
            result["error"] = "invalid payload, units, values or local dates"
    print(site["name"], code, r.returncode, result["passed"], flush=True)
    return result


def main(folder):
    if Path.cwd().resolve() in folder.resolve().parents:
        raise SystemExit("Use an external scratch directory")
    if len(SITES) != 40 or len({s["name"] for s in SITES}) != 40:
        raise SystemExit("Expected 40 distinct locations")
    folder.mkdir()
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(request, [(i, s, folder) for i, s in enumerate(SITES)]))
    (folder / "results.json").write_text(json.dumps(rows, indent=2) + "\n")
    if not all(x["passed"] for x in rows):
        raise SystemExit("At least one live check failed. See results.json.")
    if len({x["local_day"] for x in rows}) != 1:
        raise SystemExit("Crossed Guyana midnight. Do not combine responses.")
    data = [json.loads((folder / f"{i:02}.json").read_bytes()) for i in range(40)]
    (folder / "capture.json").write_text(json.dumps(data))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
