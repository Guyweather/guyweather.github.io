"""Research bridge from explicitly dated, normalized GFS point records.

Each record is a mapping for one UTC valid hour. Rain is accumulated mm and
shortwave is mean W/m², each with its own start lead (hours from issuance) and
end lead (the valid hour). Instantaneous weather is C, %, km/h. Supply actual
source availability, never retrieval time inferred from the forecast date.
The caller must independently verify upstream metadata and grid extraction.
"""

from datetime import datetime, timedelta, timezone
from math import isfinite

from field_diagnostic import evaluate
from forecast_features import SITES, UNITS

HOUR = timedelta(hours=1)
POINT_UNITS = {**UNITS, "shortwave_radiation": "W/m²"}


def _utc(value):
    if not isinstance(value, datetime) or value.utcoffset() != timedelta(0):
        raise ValueError("Explicit UTC timestamps required")
    return value


def _number(value):
    if type(value) not in (float, int) or not isfinite(value):
        raise ValueError("Missing or invalid point value")
    return value


def _interval(row, previous, lead, name, start_key, mean=False):
    start = row[start_key]
    if type(start) is not int or not 0 <= start < lead:
        raise ValueError("Invalid interval start")
    value = _number(row[name])
    if value < 0:
        raise ValueError("Negative input")
    duration = lead - start
    if duration == 1:
        return value
    if previous is None or previous[start_key] != start:
        raise ValueError("Cannot recover hourly interval from supplied records")
    # Subtract adjacent totals sharing an origin. Never divide coarse rain evenly.
    prior = previous[name]
    result = (duration * value - (duration - 1) * prior) if mean else value - prior
    if _number(result) < 0:
        raise ValueError("Negative recovered interval")
    return result


def point_cycle(records, as_of):
    """Return one strict cycle for field_diagnostic.evaluate, or reject the batch."""
    _utc(as_of)
    previous = None
    weather, radiation, rain = {}, {}, {}
    for row in records:
        issue, available, valid = map(
            _utc, (row["issued"], row["available"], row["valid"])
        )
        if (
            issue.hour % 6
            or issue.minute
            or issue.second
            or issue.microsecond
            or not issue <= available <= as_of
            or not issue < valid <= issue + 240 * HOUR
            or (valid - issue) % HOUR
        ):
            raise ValueError("Invalid cycle, availability or valid hour")
        site = SITES.get(row["location"])
        if (
            not site
            or row["source"] != "NOAA GFS"
            or row["units"] != POINT_UNITS
            or (row["latitude"], row["longitude"]) != (site["lat"], site["lon"])
        ):
            raise ValueError("Expected normalized GFS at registered target coordinates")
        if previous is not None and (
            valid - previous["valid"] != HOUR
            or any(row[k] != previous[k] for k in ("issued", "location", "elevation"))
        ):
            raise ValueError("Mixed, duplicate or incomplete cycle")
        _number(row["elevation"])
        t, rh, wind = (
            _number(row[k])
            for k in ("temperature_2m", "relative_humidity_2m", "wind_speed_10m")
        )
        if not (-80 < t < 65 and 0 <= rh <= 100 and wind >= 0):
            raise ValueError("Invalid weather")
        weather[valid] = (t, rh, wind)
        lead = (valid - issue) // HOUR
        rain[valid] = _interval(row, previous, lead, "precipitation", "rain_start")
        radiation[valid] = _interval(
            row, previous, lead, "shortwave_radiation", "solar_start", mean=True
        )
        previous = dict(row)
    if previous is None:
        raise ValueError("No point records")
    return dict(
        location=previous["location"],
        latitude=previous["latitude"],
        elevation=previous["elevation"],
        source=previous["source"],
        issue=issue,
        weather=weather,
        radiation=radiation,
        raw_rain=rain,
    )


def diagnose(field, crop, records, as_of, scenarios):
    """Only complete future Guyana days. No advisory or production model."""
    cycle = point_cycle(records, as_of)
    days = list(scenarios)
    if not days or datetime.fromisoformat(days[0]["date"] + "T00:00:00-04:00") <= as_of:
        raise ValueError("First day must start after the decision time")
    results = evaluate(field, crop, cycle, days)
    for result in results:
        result["as_of_utc"] = as_of.astimezone(timezone.utc).isoformat()
    return results
