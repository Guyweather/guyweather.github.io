"""Withheld secondary diagnostic. ERA5 reanalysis is not a field measurement."""
from collections import defaultdict
from datetime import datetime, UTC
from hashlib import sha256
from math import isfinite
from pathlib import Path
from statistics import mean
from urllib.parse import urlencode
from urllib.request import urlopen
import json

from eto_daily import GUYANA, daily_eto
from panel_eto_impact import inventory, PILOT, H, SLOTS, require
from provider_evidence import UNITS
from score_forward_panel import END, VARS

FIELDS = (*VARS,'wind_speed_10m','shortwave_radiation')

class PendingReference(Exception):
    pass


def expected():
    keys=set()
    for issue in SLOTS:
        for k in range(48,97):
            t=issue+k*H
            if t.astimezone(GUYANA).hour==0:
                for site in PILOT:
                    keys.add((site,issue,t.astimezone(GUYANA).date()))
    return keys


DAYS=sorted({day for _,_,day in expected()})
START=datetime.combine(DAYS[0],datetime.min.time(),UTC)
STOP=datetime.combine(DAYS[-1],datetime.min.time(),UTC)+24*H
TIMES=[START+i*H for i in range((STOP-START).days*24+24)]


def address():
    coords=lambda k: ','.join(str(PILOT[n][k]) for n in sorted(PILOT))
    return 'https://archive-api.open-meteo.com/v1/archive?'+urlencode(dict(
        latitude=coords(0),longitude=coords(1),models='era5',timezone='GMT',
        start_date=START.date().isoformat(),end_date=STOP.date().isoformat(),
        hourly=','.join(FIELDS),wind_speed_unit='kmh'))


def parse(body):
    out={}
    for i,(name,b) in enumerate(zip(sorted(PILOT),json.loads(body),strict=True)):
        lat,lon=PILOT[name]
        h=b['hourly']
        require(b.get('location_id',0)==i and b['utc_offset_seconds']==0 and b['timezone']=='GMT'
                and abs(b['latitude']-lat)<=.26 and abs(b['longitude']-lon)<=.26
                and h['time']==[t.strftime('%Y-%m-%dT%H:%M') for t in TIMES]
                and all(b['hourly_units'][v]==UNITS[v] and len(h[v])==len(TIMES) for v in FIELDS))
        weather,radiation={},{}
        def get(v,k):
            x=h[v][k]
            if x is None:
                raise PendingReference('pending ERA5')
            require(type(x) in (int,float) and isfinite(x))
            return x
        for k,t in enumerate(TIMES):
            if t.astimezone(GUYANA).date() in DAYS:
                weather[t]=tuple(get(v,k) for v in FIELDS[:3])
                radiation[t+H]=get(FIELDS[3],k+1)
        for day in DAYS:
            out[name,day]=daily_eto(day,weather,radiation,lat,b['elevation'],'era5')['eto_mm_day']
    return out


def complete(rows):
    keys={(r['site'],datetime.fromisoformat(r['issue']),datetime.fromisoformat(r['date']).date()) for r in rows}
    return len(rows)==len(keys) and keys==expected() and all(r['publication_allowed'] is False for r in rows)


def compare(rows,ref):
    require(complete(rows))
    groups=defaultdict(list)
    for r in rows:
        key=r['site'],datetime.fromisoformat(r['date']).date()
        vals=(r['raw_eto'],r['adjusted_eto'],ref[key])
        require(all(type(x) in (int,float) and isfinite(x) and x>=0 for x in vals))
        groups[key].append(tuple(abs(x-vals[2]) for x in vals[:2]))
    result=[]
    for site in [None,*sorted(PILOT)]:
        cells=[g for (name,_),g in groups.items() if site is None or name==site]
        a,b=[mean(mean(x[j] for x in g) for g in cells) for j in (0,1)]
        result.append(dict(site=site or 'all',distinct_site_days=len(cells),pairs=sum(map(len,cells)),
                           raw_mae=a,candidate_mae=b,change_mm_day=b-a))
    return dict(equal_site_day_weights=result,publication_allowed=False,automatic_approval=False)


def run(root,dest,now):
    if now<END:
        return 'WAIT target hours'
    rows=inventory(root)
    if not complete(rows):
        return 'WAIT forecasts'
    url=address()
    with urlopen(url,timeout=75) as response:
        require(response.status==200 and response.url==url)
        body=response.read()
    try:
        ref=parse(body)
    except PendingReference:
        return 'WAIT reference'
    result=compare(rows,ref)
    result.update(reference_sha256=sha256(body).hexdigest(),reference_url=url)
    dest.mkdir(exist_ok=False)
    (dest/'era5.json').write_bytes(body)
    (dest/'eto_errors.json').write_text(json.dumps(result,allow_nan=False))
    return 'Diagnostic only, no approval'


if __name__=='__main__':
    print(run(Path('inventory'),Path('eto_comparison'),datetime.now(UTC)))
