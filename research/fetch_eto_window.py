"""One-time acquisition for offline research. No credentials or paid endpoints."""

from pathlib import Path
import json
import sys
import time
from urllib.parse import urlencode
from urllib.request import urlopen
from forecast_features import SITES


def acquire(folder):
    folder.mkdir(exist_ok=True)
    for name, site in sorted(SITES.items()):
        for label, endpoint, model, fields in [
            (
                "era5",
                "archive-api.open-meteo.com/v1/archive",
                "era5",
                ["shortwave_radiation"],
            ),
            (
                "gfs",
                "previous-runs-api.open-meteo.com/v1/forecast",
                "gfs_seamless",
                [f"shortwave_radiation_previous_day{i}" for i in range(1, 8)],
            ),
        ]:
            path = folder / f"{name}_{label}.json"
            if path.exists():
                continue
            url = (
                "https://"
                + endpoint
                + "?"
                + urlencode(
                    dict(
                        latitude=site["lat"],
                        longitude=site["lon"],
                        start_date="2026-06-01",
                        end_date="2026-11-25",
                        timezone="GMT",
                        models=model,
                        hourly=",".join(fields),
                    )
                )
            )
            for attempt in range(3):
                try:
                    with urlopen(url, timeout=60) as response:
                        data = json.load(response)
                    if data.get("error") or len(data["hourly"]["time"]) != 4272:
                        raise ValueError("Window incomplete")
                    path.write_text(
                        json.dumps(
                            dict(request=url, response=data), separators=(",", ":")
                        )
                    )
                    print(name, label, path.stat().st_size, flush=True)
                    break
                except Exception as exc:
                    print(name, label, exc, flush=True)
                    if attempt == 2:
                        raise
                    time.sleep(3 * (attempt + 1))
            time.sleep(1)


if __name__ == "__main__":
    acquire(Path(sys.argv[1]))
