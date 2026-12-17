"""Fixed wind MLP on seven later historical cycles. No model selection or release."""
import csv
from datetime import datetime
from email.utils import parsedate_to_datetime
import gzip
import hashlib
import json
import math
from pathlib import Path
from statistics import mean
import sys
from urllib.parse import urlencode

from single_audit import validate, SITES, NAMES, UTC, HOUR
from late_wind import wind_model, WIND, vector

ROOT = Path(__file__).resolve().parent
START = datetime(2026, 11, 26, tzinfo=UTC)
ISSUES = [START+24*i*HOUR for i in range(7)]
URL = 'https://archive-api.open-meteo.com/v1/archive?'+urlencode(dict(
    latitude=','.join(str(SITES[n]['lat']) for n in NAMES),
    longitude=','.join(str(SITES[n]['lon']) for n in NAMES),
    hourly=WIND, wind_speed_unit='kmh', timezone='GMT', models='era5',
    start_date='2026-11-27',end_date='2026-12-09'))


def load():
    payload=(ROOT/'validation_retained/20261217/followup.json.gz').read_bytes()
    if hashlib.sha256(payload).hexdigest() != (ROOT/'followup.sha256').read_text().strip():
        raise ValueError("Archive digest")
    return json.loads(gzip.decompress(payload))


def reference(receipt):
    if (receipt['url'] != URL or
        hashlib.sha256(receipt['body'].encode()).hexdigest()!=receipt['sha256'] or
        abs((datetime.fromisoformat(receipt['received'])-
             parsedate_to_datetime(receipt['server_date'])).total_seconds())>120):
        raise ValueError("Reference receipt")
    hours=[START+(24+i)*HOUR for i in range(13*24)]
    ref={}
    for i,(name,site) in enumerate(zip(NAMES,json.loads(receipt['body']),strict=True)):
        if (site.get('location_id',0)!=i or site['timezone']!='GMT' or
            site['utc_offset_seconds']!=0 or
            not abs(site['latitude']-SITES[name]['lat'])<=.26 or
            not abs(site['longitude']-SITES[name]['lon'])<=.26 or
            site['hourly_units']!={'time':'iso8601',WIND:'km/h'} or
            site['hourly']['time']!=[t.strftime('%Y-%m-%dT%H:%M') for t in hours]):
            raise ValueError("Reference scope")
        for t,v in zip(hours,site['hourly'][WIND],strict=True):
            if type(v) not in (int,float) or not math.isfinite(v) or v<0:
                raise ValueError("Invalid wind")
            ref[name,t]=v
    return ref


def evaluate(records, predict):
    obs=reference(records['era5'])
    for issue,record in zip(ISSUES,records['cycles'],strict=True):
        received,groups=validate(record,issue)
        if received<=issue+168*HOUR:
            raise ValueError("Expected retrospective archive")
        for site in NAMES:
            for lead in range(1,8):
                idx=24*lead
                t=issue+idx*HOUR
                h=groups[site]
                raw=h[WIND][idx]
                excluded=site=='Karasabai' and lead in (5,6)
                y=raw if excluded else predict([vector(h,idx,site,t,lead)])
                if not math.isfinite(y):
                    raise ValueError("Invalid candidate")
                yield dict(issue=issue.isoformat(),site=site,lead=lead,valid=t.isoformat(),
                           observed=obs[site,t],raw=raw,candidate=round(max(0.,y),4),
                           fallback=excluded,operational_availability=False,publication_allowed=False)


def report(rows,stream):
    if len(rows)!=294 or sum(r['fallback'] for r in rows)!=14:
        raise ValueError("Coverage mismatch")
    w=csv.DictWriter(stream,list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    for name in ['All']+NAMES:
        part=[r for r in rows if name=='All' or r['site']==name]
        print(name,len(part),*[round(mean(abs(r[k]-r['observed']) for r in part),5)
                                for k in ('raw','candidate')],file=sys.stderr)


if __name__=='__main__':
    report(list(evaluate(load(),wind_model(sys.argv[1]))),sys.stdout)
