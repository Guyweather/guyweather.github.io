"""Monthly withheld Ridge baselines. Validation and publication are separate."""
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
import hashlib
import json
import math
from pathlib import Path
import sys
import time
from urllib.parse import urlencode
from urllib.request import urlopen
import numpy as np
from single_collect import fetch, NAMES, SITES, VARIABLES, UTC, HOUR
from single_audit import validate
from forecast_features import UNITS

DAY = 24*HOUR
TARGETS = [VARIABLES[i] for i in (0,2,3)]
FIELDS = VARIABLES+['lead_days','lat','lon','sin_hour','cos_hour']


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def period(run):
    # Calendar anchor avoids moving the sample when a job is retried.
    anchor=run.replace(day=18,hour=0,minute=0,second=0,microsecond=0)
    if run.utcoffset()!=timedelta(0) or not anchor<=run<anchor+3*DAY:
        raise ValueError('Outside monthly research window')
    first=anchor-20*DAY
    return [first+i*DAY for i in range(8)]


def reference_url(issues):
    return 'https://archive-api.open-meteo.com/v1/archive?'+urlencode(dict(
        latitude=','.join(str(SITES[s]['lat']) for s in NAMES),
        longitude=','.join(str(SITES[s]['lon']) for s in NAMES),
        hourly=','.join(VARIABLES),wind_speed_unit='kmh',timezone='GMT',models='era5',
        start_date=(issues[0]+DAY).date(),end_date=(issues[-1]+7*DAY).date()))


def reference(record, issues):
    start=issues[0]+DAY
    received=datetime.fromisoformat(record['received'])
    if (record['url']!=reference_url(issues) or received<start+14*DAY or
        abs((parsedate_to_datetime(record['server_date'])-received).total_seconds())>120):
        raise ValueError('Bad reference provenance')
    ref={}
    times=[start+i*HOUR for i in range(14*24)]
    for i,(site,r) in enumerate(zip(NAMES,json.loads(record['body']),strict=True)):
        if (r.get('location_id',0)!=i or r['utc_offset_seconds']!=0 or r['timezone']!='GMT'
            or not abs(r['latitude']-SITES[site]['lat'])<=.26
            or not abs(r['longitude']-SITES[site]['lon'])<=.26
            or r['hourly_units']!={'time':'iso8601',**UNITS}
            or r['hourly']['time']!=[t.strftime('%Y-%m-%dT%H:%M') for t in times]):
            raise ValueError('Bad reference scope')
        for t,v in zip(times,zip(*(r['hourly'][k] for k in VARIABLES),strict=True),strict=True):
            if (any(type(a) not in (int,float) or not math.isfinite(a) for a in v)
                or not -80<v[0]<65 or v[1]<0 or not 0<=v[2]<=100 or v[3]<0):
                raise ValueError('Missing or invalid reference')
            ref[site,t]=v
    return ref


def fit(rows):
    x=np.array([r[0] for r in rows],float)
    y=np.array([r[1] for r in rows],float)
    mean=x.mean(axis=0)
    scale=x.std(axis=0)
    if np.any(scale<=0):
        raise ValueError('Degenerate inputs')
    z=(x-mean)/scale
    residual=(y-x[:,:4])[:,[0,2,3]]
    offset=residual.mean(axis=0)
    coef=np.linalg.solve(z.T@z+np.eye(z.shape[1]),z.T@(residual-offset))
    return dict(mean=mean.tolist(),scale=scale.tolist(),offset=offset.tolist(),coef=coef.tolist())


def build(folder, issues):
    sources={}
    def read(name):
        data=(folder/name).read_bytes()
        sources[name]=sha(data)
        return json.loads(data)
    ref=reference(read('era5.json'),issues)
    groups=[]
    for issue in issues:
        received,sites=validate(read(issue.strftime('%Y%m%dT%HZ.json')),issue)
        if received<=issue+168*HOUR:
            raise ValueError('Retrospective inputs required')
        rows=[]
        for site in NAMES:
            for hour in range(24,169,3):
                t=issue+hour*HOUR
                h=math.tau*t.hour/24
                x=[sites[site][k][hour] for k in VARIABLES]
                rows.append((x+[hour//24,SITES[site]['lat'],SITES[site]['lon'],math.sin(h),math.cos(h)],ref[site,t]))
        groups.append(rows)
    versions={}
    for i in (0,1):
        rows=sum(groups[i:i+7],[])
        versions[issues[i+6].date().isoformat()]=dict(n=len(rows),**fit(rows))
    return dict(schema=1, algorithm='ridge_residual_alpha1',features=FIELDS,targets=TARGETS,
                sources=sources,versions=versions,publication_allowed=False,issuance_verified=False)


def collect(folder,issues):
    folder.mkdir(exist_ok=False)
    url=reference_url(issues)
    with urlopen(url,timeout=75) as response:
        if response.status!=200 or response.url!=url:
            raise ValueError('Unexpected reference response')
        body=response.read()
        record=dict(received=datetime.now(UTC).isoformat(),server_date=response.headers['Date'],
                    url=url,body=body.decode())
    reference(record,issues)
    (folder/'era5.json').write_bytes(encode(record))
    for issue in issues:
        fetch(issue,folder)
        time.sleep(1)


if __name__=='__main__':
    folder=Path(sys.argv[1])
    issues=period(datetime.now(UTC))
    collect(folder,issues)
    payload=encode(build(folder,issues))
    print('RESEARCH_DIGEST',sha(payload))
    print('RESEARCH_BUNDLE',payload.decode())
