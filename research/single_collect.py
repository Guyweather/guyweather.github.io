"""Explicit Open-Meteo GFS Seamless cycles. No substitution for missing runs."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import hashlib, json, sys, time, tempfile
from urllib.parse import urlencode
from urllib.request import urlopen
from forecast_features import SITES, VARIABLES

NAMES = sorted(SITES)
UTC = timezone.utc
HOUR = timedelta(hours=1)
SOLAR = "shortwave_radiation"


def url(issue):
    if (
        issue.utcoffset() != timedelta(0)
        or issue.hour % 6
        or issue.minute
        or issue.second
        or issue.microsecond
    ):
        raise ValueError("Require UTC 00, 06, 12 or 18 cycle")
    coords = lambda key: ",".join(str(SITES[name][key]) for name in NAMES)
    return "https://single-runs-api.open-meteo.com/v1/forecast?" + urlencode(
        dict(
            latitude=coords("lat"),
            longitude=coords("lon"),
            models="gfs_seamless",
            run=issue.strftime("%Y-%m-%dT%H:%M"),
            hourly=",".join(VARIABLES + [SOLAR]),
            timezone="GMT",
            wind_speed_unit="kmh",
            forecast_days=10,
        )
    )


def fetch(issue, folder):
    from single_audit import validate
    request = url(issue)
    target = folder / issue.strftime("%Y%m%dT%HZ.json")
    if target.exists():
        validate(json.loads(target.read_bytes()), issue)
        return
    started = datetime.now(UTC)
    if started <= issue:
        raise ValueError("Future issue")
    with urlopen(request, timeout=70) as r:
        if r.status != 200 or r.url != request:
            raise ValueError("Unexpected response")
        raw = r.read()
        received = datetime.now(UTC)
        stamp = r.headers.get("Date")
    batch = json.loads(raw)
    if not isinstance(batch, list) or len(batch) != 6:
        raise ValueError("Six sites required")
    data = dict(
        url=request,
        requested=started.isoformat(),
        received=received.isoformat(),
        server_date=stamp,
        sha256=hashlib.sha256(raw).hexdigest(),
        body=raw.decode(),
    )
    validate(data, issue)
    # Link a complete record atomically, preserving any competing receipt.
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        candidate = Path(scratch) / target.name
        candidate.write_text(json.dumps(data, separators=(",", ":")))
        try:
            target.hardlink_to(candidate)
        except FileExistsError:
            validate(json.loads(target.read_bytes()), issue)
            return
    print(
        target.name,
        received.isoformat(),
        [x["hourly"]["time"][0] for x in batch],
        flush=True,
    )


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True)
    for arg in sys.argv[2:]:
        fetch(datetime.fromisoformat(arg), out)
        time.sleep(1)
