"""Strict Guyana local-day aggregation; radiation is preceding-hour mean W/m²."""
from datetime import datetime, timedelta, timezone
from math import isfinite

GUYANA = timezone(timedelta(hours=-4))

def aggregate_day(day, weather, radiation=None):
    """Mappings keyed by aware UTC timestamps; weather values (C, %, km/h).

    Radiation timestamps denote interval END, unlike instantaneous weather.
    None explicitly selects temperature fallback; incomplete supplied radiation fails.
    Caller must isolate a single location, forecast issuance and source.
    """
    start = datetime.combine(day, datetime.min.time(), GUYANA).astimezone(timezone.utc)
    hours = [start + timedelta(hours=i) for i in range(24)]
    def get(mapping, times):
        if any(t not in mapping for t in times):
            raise ValueError('Incomplete local day')
        return [mapping[t] for t in times]
    rows = get(weather, hours)
    for t, rh, wind in rows:
        if not all(isfinite(v) for v in (t, rh, wind)) or not (-80 < t < 65 and 0 <= rh <= 100 and wind >= 0):
            raise ValueError('Invalid hourly weather')
    temps, humidity, winds = zip(*rows)
    rs = None
    if radiation is not None:
        flux = get(radiation, [t + timedelta(hours=1) for t in hours])
        if any(not isfinite(v) or v < 0 for v in flux):
            raise ValueError('Invalid hourly radiation')
        rs = sum(flux) * 0.0036
    return dict(tmin=min(temps), tmax=max(temps), rhmin=min(humidity),
                rhmax=max(humidity), wind10_kmh=sum(winds)/24,
                day=day.timetuple().tm_yday, rs=rs)


def daily_eto(day, weather, radiation, latitude, elevation, source):
    from eto import eto
    result = eto(latitude=latitude, elevation=elevation, **aggregate_day(day, weather, radiation))
    return dict(result, date=day.isoformat(), weather_source=source, contract_version=1, validated=False, publication_allowed=False)
