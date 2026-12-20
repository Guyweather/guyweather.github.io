"""Research-only paired errors for the fixed 28-origin capture panel."""
from collections import defaultdict
from pathlib import Path
from datetime import UTC, datetime
from statistics import mean
from urllib.parse import urlencode
from urllib.request import urlopen
import json, hashlib, math, sys

from forward_receipt import FIRST, H, SITES, check_grid, check_source, stamp, require
from numerical_replay import replay
from panel_uncertainty import summarize

SLOTS = tuple(FIRST+6*i*H for i in range(28))
END = SLOTS[-1]+120*H
VARS = ('temperature_2m','relative_humidity_2m')


def load_captures(folder):
    records={}
    ids=set()
    for p in Path(folder).rglob('predictions.json'):
        raw=p.read_bytes()
        data=json.loads(raw)
        origin=check_grid(data)
        require(origin in SLOTS and origin not in records)
        d=p.parent
        audit=json.loads((d/'audit.json').read_bytes())
        cycle=json.loads((d/'cycle.json').read_bytes())
        require(audit['digest']==hashlib.sha256(raw).hexdigest()
                and data['source']==check_source(cycle,(d/'source.json').read_bytes())
                and stamp(audit['issue'])==origin==stamp(cycle['issue'])
                and cycle['status']=='withheld' and cycle['publication_allowed'] is False
                and cycle['task']=='cycle' and cycle['site_days']==36
                and audit['rows']==864 and audit['publication_allowed'] is False
                and data['created']==audit['created']
                and origin+6*H==stamp(cycle['scheduled_utc'])<=stamp(cycle['triggered_utc'])
                <=stamp(cycle['received'])<=stamp(cycle['completed_utc'])
                <=stamp(data['created'])<origin+12*H
                and str(audit['source_run'])==data['source_run'])
        for tag in ('source_run','forward_run'):
            require(audit[tag] not in ids)
            ids.add(audit[tag])
        replay(data)
        records[origin]=data
    return records


def reference(now):
    require(now>=END)
    sites=json.loads(Path(__file__).with_name('pilot.json').read_text())
    require(set(sites)==SITES)
    first=(FIRST+48*H).replace(hour=0)
    last=(END-H).replace(hour=0)
    hours=[(first+i*H).strftime('%Y-%m-%dT%H:%M') for i in range((last-first).days*24+24)]
    coordinates=lambda i: ','.join(str(sites[n][i]) for n in sorted(sites))
    url='https://archive-api.open-meteo.com/v1/archive?'+urlencode(dict(
        latitude=coordinates(0),longitude=coordinates(1),models='era5',timezone='GMT',
        start_date=first.date().isoformat(),end_date=last.date().isoformat(),hourly=','.join(VARS)))
    with urlopen(url,timeout=75) as r:
        require(r.url==url and r.status==200)
        body=r.read()
    values={}
    for i,(site,b) in enumerate(zip(sorted(sites),json.loads(body),strict=True)):
        h=b['hourly']
        require(b.get('location_id',0)==i and b['utc_offset_seconds']==0 and b['timezone']=='GMT'
                and abs(b['latitude']-sites[site][0])<=.26 and abs(b['longitude']-sites[site][1])<=.26
                and h['time']==hours and [b['hourly_units'][v] for v in VARS]==['°C','%'])
        for v in VARS:
            require(len(h[v])==len(hours))
            for k,x in enumerate(h[v]):
                if x is not None:
                    values[site,(first+k*H).isoformat(),v]=x
    return values,body,url


def compare(panel,ref):
    require(set(panel)==set(SLOTS))
    errors=defaultdict(list)
    distinct=set()
    cells=defaultdict(lambda: defaultdict(list))
    for issue in SLOTS:
        require(check_grid(panel[issue])==issue)
        for site,lead,t,v,x,y,bad in panel[issue]['rows']:
            key=site,t,v
            a=ref.get(key)
            if a is None:
                raise LookupError('incomplete ERA5 window')
            require(type(a) in (int,float) and math.isfinite(a)
                    and (-80<a<65 if v==VARS[0] else 0<=a<=100))
            distinct.add(key)
            cells[v][stamp(t),site].append(abs(y-a)-abs(x-a))
            for group in ('overall','site/'+site,'day/'+str(lead),'cycle/'+str(issue.hour),
                          'origin/'+issue.isoformat(),'site_day/'+site+'/'+str(lead)):
                errors[v,group].append((abs(x-a),abs(y-a),bad))
    require(len(distinct)==6*2*(27*6+72))
    result=[]
    for (v,g),rows in sorted(errors.items()):
        raw,corrected,flags=zip(*rows)
        result.append(dict(variable=v,group=g,n=len(rows),fallback=sum(flags),
                           raw_mae=mean(raw),candidate_mae=mean(corrected),
                           difference=mean(corrected)-mean(raw)))
    sensitivity={v:summarize(cells[v],SITES) for v in VARS}
    for row in result:
        if row['group']=='overall':
            require(math.isclose(row['difference'],sensitivity[row['variable']]['row_weighted'],
                                 rel_tol=1e-10,abs_tol=1e-10))
    return dict(paired_sensitivity=sensitivity,distinct_reference_cells=len(distinct),rows=28*864,metrics=result,
                publication_allowed=False,automatic_approval=False)


def main(folder,dest):
    panel=load_captures(folder)
    missing=[t.isoformat() for t in SLOTS if t not in panel]
    print('Coverage',len(panel),'of 28. Absent origins:',missing)
    now=datetime.now(UTC)
    if missing or now<END:
        print('WAIT. No comparison or reference request.',END)
        return
    ref,body,url=reference(now)
    try:
        out=compare(panel,ref)
    except LookupError:
        print('WAIT. Incomplete ERA5. No partial score.')
        return
    out.update(reference_url=url,reference_sha256=hashlib.sha256(body).hexdigest())
    d=Path(dest)
    d.mkdir(exist_ok=False)
    (d/'era5.json').write_bytes(body)
    (d/'errors.json').write_text(json.dumps(out,allow_nan=False))
    print('Diagnostic only',out['rows'],out['distinct_reference_cells'])


if __name__=='__main__':
    main(*sys.argv[1:])
