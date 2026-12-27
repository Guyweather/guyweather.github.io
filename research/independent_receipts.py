"""Read-only slot check. No acquisition, retries of jobs, publication or approval."""
from datetime import datetime, UTC, timedelta
import json,subprocess
from pathlib import Path
from timed_audit import api,utc,ensure,SIX,BRANCH,REPO

FIRST=datetime(2026,12,27,tzinfo=UTC)
WORKFLOW=469718822


def classify(slot,rows,closed):
    by_kind={}
    for r in rows:
        ensure(utc(r['slot'])==slot and r['live'] is True and r['publication_allowed'] is False
               and r['automatic_approval'] is False and r['site_days']==42 and r['monthly']['replayed']==882
               and utc(r['receipt']['issue'])==slot-SIX
               and slot<=utc(r['receipt']['delivered_by_utc'])<=utc(r['finished'])<slot+SIX)
        k=r['trigger']
        ensure(k in ('timed','primary') and k not in by_kind)
        ensure(r['authority']['final'] is (k=='primary'))
        if k=='timed':
            ensure(r['route']=='timed' and r['selected_run']==r['trigger_run'])
        else:
            ensure(r['authority']['slot_key']==slot.strftime('refresh/%Y%m%dT%HZ.json'))
        by_kind[k]=r
    t,p=by_kind.get('timed'),by_kind.get('primary')
    flags=[]
    if not t:
        flags.append('no verified timed output')
    if closed and not p:
        flags.append('no final output before expiry')
    if p and p['route']=='timed' and t:
        for key in ('selected_run','et0_rain_digest','first','last'):
            ensure(p[key]==t[key])
    if p and p['route']=='primary':
        ensure(p['worker_problem'] and p['selected_run']==p['trigger_run'])
        flags.append('backup selected')
    return dict(slot=slot.isoformat(),closed=closed,flags=flags,
        timed_run=t and t['trigger_run'],primary_run=p and p['trigger_run'],
        timed_latency_s=t and t['delivery_to_consumed_s'],final=bool(p))


def scan(now,get=api):
    slot=now.replace(hour=now.hour//6*6,minute=0,second=0,microsecond=0)
    start=max(FIRST,slot-SIX)
    ensure(start<=slot)
    events=get(f'actions/workflows/{WORKFLOW}/runs?event=workflow_run&per_page=50&created=%3E%3D{start.date()}')
    ensure(events['total_count']==len(events['workflow_runs']))
    records={start:[],slot:[]}
    pending=[]
    for r in events['workflow_runs']:
        if utc(r['created_at'])<start:
            continue
        ensure(r['workflow_id']==WORKFLOW and r['head_repository']['full_name']==REPO
               and r['event']=='workflow_run' and r['run_attempt']==1)
        if r['conclusion']!='success':
            pending.append([r['id'],r['conclusion'] or r['status']])
            continue
        job,=[j for j in get(f"actions/runs/{r['id']}/jobs")['jobs']
              if j['name']=='consume' and j['conclusion']=='success']
        log=get(f"actions/jobs/{job['id']}/logs",True)
        row,=[json.loads(s.split('Z CONSUMED ',1)[1]) for s in log.splitlines() if 'Z CONSUMED ' in s]
        when=utc(row['slot'])
        if when in records:
            records[when].append(row)
    reports=[]
    for s,rows in sorted(records.items()):
        key=s.strftime('wake/%Y%m%dT%HZ.txt')
        commits=get(f'commits?sha={BRANCH}&path={key}&per_page=2')
        ensure(isinstance(commits,list) and len(commits)<=1)
        report=classify(s,rows,s<slot)
        report['marker']=commits[0]['sha'] if commits else None
        if not commits:
            report['flags'].append('no timer marker')
        reports.append(report)
    return dict(checked=now.isoformat(),slots=reports,unconfirmed_runs=pending,
                approval=False,publication_allowed=False)


if __name__=='__main__':
    try:
        record=scan(datetime.now(UTC))
    except (subprocess.SubprocessError,KeyError,ValueError,TypeError) as exc:
        print('::error::Observation inconclusive. Check API and receipt integrity.',type(exc).__name__)
        raise
    print('SLOT_CHECK',json.dumps(record))
    Path('slot-check.json').write_text(json.dumps(record,indent=2))
    if any(r['flags'] for r in record['slots']) or record['unconfirmed_runs']:
        print('::error::Review absent, pending or recovered research cycle. No trigger issued.')
        raise SystemExit(1)
