"""Research monitoring only. A timing band cannot authorize irrigation."""
from datetime import timedelta
import json
from math import isfinite

from provider_evidence import PILOT
from timed_audit import SIX, ensure, utc

HOUR = timedelta(hours=1)
BANDS = ((375, 'normal'), (390, 'monitor'), (420, 'warning'))
# Engineering review triggers, not local agronomic or hazard thresholds.
LIMITS = {'precipitation': 1., 'temperature_2m': 3., 'wind_speed_10m': 10.}


def classify(start_gap, completion_gap):
    ensure(min(start_gap, completion_gap) > timedelta(0))
    gap = max(start_gap, completion_gap)
    return next((name for minutes, name in BANDS if gap <= timedelta(minutes=minutes)), 'critical')


def screen(issue, source, at, previous=None):
    """Inspect the next six complete forecast hours, always using matched UTC times."""
    slot = issue + SIX
    ensure(issue.utcoffset() == at.utcoffset() == timedelta(0) and issue.timestamp() % 21600 == 0)
    received = utc(source['received'])
    ensure(slot <= received <= at)
    expiry = slot + SIX
    reasons = []
    if at >= expiry:
        reasons.append('expired_cycle')
    if previous is None:
        reasons.append('no_previous_comparison')
    if previous is not None:
        ensure(issue <= utc(previous['received']) < slot)
    points = [at.replace(minute=0, second=0, microsecond=0)+i*HOUR for i in range(7)]
    def samples(src, origin):
        result = {}
        for name, site in zip(sorted(PILOT), json.loads(src['body']), strict=True):
            h = site['hourly']
            series = {}
            for field in LIMITS:
                values = []
                for t in points:
                    i = (t-origin)//HOUR
                    ensure(i >= 0 and h['time'][i] == t.strftime('%Y-%m-%dT%H:%M'))
                    v = h[field][i]
                    ensure(type(v) in (int, float) and isfinite(v) and (field=='temperature_2m' or v >= 0))
                    values.append(v)
                series[field] = values
            result[name] = series
        return result
    alerts = {}
    if at < expiry:
        current = samples(source, issue)
        prior = samples(previous, issue-SIX) if previous is not None else None
        for name, fields in current.items():
            flags = []
            for field, values in fields.items():
                limit = LIMITS[field]
                if any(abs(b-a) >= limit for a,b in zip(values, values[1:])):
                    flags.append('hourly_change_' + field)
                if prior and any(abs(a-b) >= limit for a,b in zip(values, prior[name][field], strict=True)):
                    flags.append('revision_' + field)
                if field == 'precipitation' and max(values[1:]) >= limit:
                    flags.append('rain_expected')
            if flags:
                alerts[name] = flags
        if alerts:
            reasons.append('weather_review')
    return dict(as_of=at.isoformat(), expires=expiry.isoformat(), reasons=reasons,
                site_flags=alerts, review_required=bool(reasons), publication_allowed=False,
                automatic_approval=False, irrigation_allowed=False)
