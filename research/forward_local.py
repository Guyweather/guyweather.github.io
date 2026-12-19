"""Withheld day 2-4 forecasts; no matching future observations at issuance."""
import base64,gzip,hashlib,json,math,re,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
import numpy as np
from check_local import load
from local_residual import predict, V
from verify_refresh import archive
from single_collect import NAMES,SITES,url

UTC=timezone.utc
H=timedelta(hours=1)
FIRST=datetime(2026,12,19,12,tzinfo=UTC)
LAST=FIRST+28*6*H
MODEL='0b29d451175c3130dae2977c7e82063fab82ef59f95509644c0801a35d81c582'


def require(value):
    if not value:
        raise ValueError('Invalid forward evidence')


def stamp(s):
    t=datetime.fromisoformat(s)
    require(t.utcoffset()==timedelta(0))
    return t


def build(files,model,now):
    r,=[v for k,v in files.items() if re.fullmatch(r'cycle-\d{8}T\d{2}Z.json',k)]
    issue=stamp(r['issue'])
    source=files[issue.strftime('%Y%m%dT%HZ.json')]
    require(r['task']=='cycle' and r['site_days']==36 and r['status']=='withheld'
            and r['publication_allowed'] is False and model['publication_allowed'] is False)
    require(issue.hour%6==issue.minute==issue.second==issue.microsecond==0)
    require(stamp(r['scheduled_utc'])==issue+6*H<=stamp(r['triggered_utc'])<=stamp(source['requested'])
            <=stamp(source['received'])==stamp(r['received'])<=stamp(r['completed_utc'])<=now<issue+12*H)
    require(source['url']==url(issue) and hashlib.sha256(source['body'].encode()).hexdigest()==source['sha256'])
    rows=[]
    for i,(name,s) in enumerate(zip(NAMES,json.loads(source['body']),strict=True)):
        require(s.get('location_id',0)==i and s['timezone']=='GMT' and s['utc_offset_seconds']==0
                and abs(s['latitude']-SITES[name]['lat'])<=.1 and abs(s['longitude']-SITES[name]['lon'])<=.1
                and [s['hourly_units'][v] for v in V]==['°C','%'])
        for day in (2,3,4):
            m=model['models'][f'{name}/{day}']
            valid=[issue+(day*24+k)*H for k in range(24)]
            h=s['hourly']
            require(h['time'][day*24:day*24+24]==[t.strftime('%Y-%m-%dT%H:%M') for t in valid])
            a=[[h[v][k] for v in V] for k in range(day*24,day*24+24)]
            require(all(type(x) in (int,float) and math.isfinite(x) for pair in a for x in pair))
            est,bad=predict(np.array(m['weights']),np.array(a,float),np.array([t.hour for t in valid]))
            for k,t in enumerate(valid):
                for j,v in enumerate(V):
                    fallback=bool(bad[k,j] or not m['selected'][j])
                    rows.append([name,day,t.isoformat(),v,a[k][j],a[k][j] if fallback else float(est[k,j]),fallback])
    require(len(rows)==864)
    return dict(issue=issue.isoformat(),model=MODEL,source=source['sha256'],rows=rows,publication_allowed=False)


def main(path,run,mode):
    require(mode in ('probe','scheduled') and run.isdigit())
    log=path.read_text(encoding='utf-8-sig')
    require(re.search(r'(?m)^\S+ Research only schedule 13 0,6,12,18 \* \* \* '+run+r'\s*$',log))
    record=build(archive(path),load(Path('local.log')),datetime.now(UTC))
    issue=stamp(record['issue'])
    print('SHADOW',mode,run,issue.isoformat(),len(record['rows']),'publication disabled')
    if mode=='probe' or issue<FIRST or issue>=LAST:
        return
    record.update(source_run=run,created=datetime.now(UTC).isoformat())
    require(stamp(record['created'])<issue+12*H)
    data=json.dumps(record,separators=(',',':'),allow_nan=False).encode()
    s=base64.b64encode(gzip.compress(data,mtime=0)).decode()
    print('FORWARD_FILE',hashlib.sha256(data).hexdigest(),len(s))
    for i in range(0,len(s),768):
        print('FORWARD_PART',i,s[i:i+768])


if __name__=='__main__':
    main(Path(sys.argv[1]),*sys.argv[2:])
