"""Raw GFS vs ERA5 precipitation for full Guyana days. No fitted model."""
import base64, gzip, hashlib, json, math, sys
from datetime import datetime,timedelta
from pathlib import Path
from statistics import fmean


def daily(r,site,start):
    if abs(r['latitude']-site[0])>.26 or abs(r['longitude']-site[1])>.26:
        raise ValueError('Site mismatch')
    if r['hourly_units']['precipitation']!='mm' or r['utc_offset_seconds']!=0:
        raise ValueError('Units')
    h=r['hourly']
    # Hourly precipitation accumulated through the timestamp.
    hours=[(start+timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M') for i in range(5,29)]
    i=h['time'].index(hours[0])
    values=h['precipitation'][i:i+24]
    if h['time'][i:i+24]!=hours or len(values)!=24 or any(
        type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in values):
        raise ValueError('Incomplete day')
    return math.fsum(values)


def compare(path,pilot):
    payload=path.read_bytes()
    if hashlib.sha256(payload).hexdigest()!='f3dbcb94320cd39897510fc89d036f6ef2b517a16298d20e944c0c76e7030fc2':
        raise ValueError('Incorrect input')
    sources=json.loads(gzip.decompress(base64.b64decode(json.loads(payload)['weather'])))
    sites=json.loads(pilot.read_bytes())
    def load(k):
        return json.loads(json.loads(sources[k])['body'])
    ref=load('era5.json')
    for lead in range(1,7):
        pairs=[]
        for i in range(8):
            issue=datetime(2026,11,28)+timedelta(days=i)
            start=issue+timedelta(days=lead)
            batch=load(issue.strftime('%Y%m%dT%HZ.json'))
            for name,x,y in zip(sorted(sites),batch,ref,strict=True):
                pairs.append((daily(x,sites[name],start),daily(y,sites[name],start)))
        print(lead,len(pairs),round(fmean(abs(x-y) for x,y in pairs),3),
              round(fmean(x-y for x,y in pairs),3))


if __name__=='__main__':
    compare(*map(Path,sys.argv[1:]))
