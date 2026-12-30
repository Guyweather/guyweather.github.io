"""Event-driven, withheld research consumer. Never publish or dispatch a forecast."""
from datetime import datetime, UTC, timedelta
from pathlib import Path
from hashlib import sha256
from math import fsum
import json,sys
from timed_audit import api,ensure,utc,inspect,SIX,REPO
from worker_watch import check_run
from delivery_comparison import read
from provider_evidence import delivery,PILOT
from eto_daily import GUYANA,daily_eto
from clock_history import extract
from receipt_policy import reconcile,monthly
from operational_policy import screen

H=timedelta(hours=1)


def valid(slot,at):
    ensure(slot.utcoffset()==timedelta(0) and slot.timestamp()%21600==0 and slot<=at<slot+SIX)


def decide(row):
    if 'problem' not in row:
        return 'timed'
    ensure(row['problem'] in ('missing marker','failure','cancelled','timed_out','queued','in_progress')
           or (row['problem']=='expected one worker' and row['count']==0))
    return 'primary'


def week(source,issue):
    start=(utc(source['received']).astimezone(GUYANA).replace(hour=0,minute=0,second=0,microsecond=0)+24*H).astimezone(UTC)
    ensure(issue<start and start+168*H<issue+240*H)
    rows=[]
    for name,site in zip(sorted(PILOT),json.loads(source['body']),strict=True):
        h=site['hourly']
        weather={issue+i*H:v for i,v in enumerate(zip(h['temperature_2m'],h['relative_humidity_2m'],h['wind_speed_10m'],strict=True))}
        flux={issue+i*H:v for i,v in enumerate(h['shortwave_radiation'])}
        for day in range(7):
            t=start+day*24*H
            date=t.astimezone(GUYANA).date()
            et=daily_eto(date,weather,flux,PILOT[name][0],site['elevation'],'raw_gfs')
            k=(t-issue)//H
            rain=fsum(h['precipitation'][k+i] for i in range(1,25))
            ensure(not et['publication_allowed'] and rain>=0)
            rows.append([name,str(date),et['eto_mm_day'],rain])
    ensure(len(rows)==42)
    return rows


def consume(kind,run,live):
    now=lambda:datetime.now(UTC)
    started=now()
    problem=None
    pin=None
    if kind=='primary':
        meta=api(f'actions/runs/{run}')
        ensure(meta['workflow_id']==458794591 and meta['head_branch']=='main'
               and meta['head_repository']['full_name']==REPO and meta['event']=='schedule'
               and meta['run_attempt']==1 and meta['conclusion']=='success' and meta['id']==run)
        job,=[j['id'] for j in api(f'actions/runs/{run}/jobs')['jobs'] if j['name']=='audit' and j['conclusion']=='success']
        log=api(f'actions/jobs/{job}/logs',True)
        cycle,pin,_=extract(log,run)
        slot=utc(cycle['scheduled_utc'])
        if live:
            valid(slot,now())
        worker=inspect(slot)
        problem=worker.get('problem')
        observed=now()
        if problem:
            print('::warning::Timed worker status',problem,slot.isoformat(),observed.isoformat(),flush=True)
        path=decide(worker)
        if path=='timed':
            selected=worker['run']
        else:
            selected=run
            ready=utc(cycle['completed_utc'])
    else:
        ensure(kind=='timed')
        selected=run
        path=kind
        observed=None
    if path=='timed':
        result=check_run(selected,False)
        expected=utc(result['issue'])+SIX
        if kind=='primary':
            ensure(expected==slot)
        slot=expected
        job=result['job']
        log=api(f'actions/jobs/{job}/logs',True)
        ready=utc(result['ready'])
    issue=slot-SIX
    valid(slot,ready)
    cycle,source=read(log,issue)
    receipt=delivery(source,issue,dict(slot=slot.isoformat(),start=cycle['triggered_utc'],
        completed=cycle['completed_utc'],ready=ready.isoformat(),job=job,replay=dict(issue=cycle['issue'])))
    rows=week(source,issue)
    digest=sha256(json.dumps(rows,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    authority=reconcile(kind,live,slot,run,pin)
    model=monthly(log,issue)
    end=now()
    if live:
        valid(slot,end)
        ensure(ready<=end and all(r[1]>str(end.astimezone(GUYANA).date()) for r in rows))
    # A single receipt can flag imminent changes but cannot establish stability.
    guard = screen(issue, source, end if live else ready)
    return dict(weather_screen=guard,authority=authority,monthly=model,trigger=kind,trigger_run=run,slot=slot.isoformat(),route=path,selected_run=selected,
        receipt=receipt,worker_problem=problem,observed=observed.isoformat() if observed else None,
        live=live,started=started.isoformat(),finished=end.isoformat(),site_days=len(rows),
        et0_rain_digest=digest,first=rows[0][1],last=rows[-1][1],
        delivery_to_consumed_s=(end-utc(receipt['delivered_by_utc'])).total_seconds() if live else None,
        automatic_approval=False,publication_allowed=False)


if __name__=='__main__':
    mode,kind,run=sys.argv[1:]
    ensure(mode in ('live','replay'))
    record=consume(kind,int(run),mode=='live')
    print('CONSUMED',json.dumps(record))
    Path(f'{kind}-{int(run)}.json').write_text(json.dumps(record,indent=2))
