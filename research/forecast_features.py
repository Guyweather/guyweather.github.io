"""Research adapter. No model loading, approval or network access."""
import json
from datetime import timedelta
from math import cos, sin, tau, isfinite
from pathlib import Path
from ai_promotion import LOCATIONS

FEATURES = ['f0','f1','f2','f3','lead','lat','lon','hs','hc','ds','dc']
VARIABLES = ['temperature_2m','precipitation','relative_humidity_2m','wind_speed_10m']
UNITS = dict(zip(VARIABLES,['°C','mm','%','km/h']))
SITES = {s['name']:s for s in json.loads(Path(__file__).with_name('locations.json').read_text())
         if s['name'] in LOCATIONS}


def vector(row, as_of):
    """Caller supplies independently reconciled previous-day lead and availability.
    A nominal previous-day index cannot be deduced from the current wall clock.
    """
    site = SITES[row['location']]
    t, issued, available = row['valid'], row['issued'], row['available']
    lead = row['previous_day']
    if any(x.utcoffset() != timedelta(0) for x in (t,issued,available,as_of)):
        raise ValueError('Require UTC')
    if not issued <= available <= as_of < t or any(
            x.minute or x.second or x.microsecond for x in (t,issued)):
        raise ValueError('Invalid issue, availability or valid hour')
    if type(lead) is not int or not 1 <= lead <= 7 or not (
            timedelta(days=lead-1) < t-issued <= timedelta(days=lead)):
        raise ValueError('Lead outside candidate window')
    if row['units'] != UNITS or row['source'] != 'gfs_seamless':
        raise ValueError('Source or unit mismatch')
    v = [row['raw'][name] for name in VARIABLES]
    if any(type(x) not in (int,float) or not isfinite(x) for x in v) or (
            v[1]<0 or not 0<=v[2]<=100 or v[3]<0):
        raise ValueError('Invalid forecast inputs')
    h = tau*t.hour/24
    d = tau*t.timetuple().tm_yday/365.25
    return v+[lead,site['lat'],site['lon'],sin(h),cos(h),sin(d),cos(d)]


def sequence(rows, as_of):
    """Require 24 contiguous hours for one site and nominal lead."""
    if len(rows)!=24 or any(
            b['location']!=a['location'] or b['previous_day']!=a['previous_day']
            or b['valid']-a['valid']!=timedelta(hours=1)
            or b['issued']<a['issued'] for a,b in zip(rows,rows[1:])):
        raise ValueError('Invalid LSTM sequence')
    return [vector(r,as_of) for r in rows]
