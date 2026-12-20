"""Read-only review of candidate wake markers, real timestamps and gaps."""
import json
import subprocess
from datetime import datetime, timedelta, UTC
from pathlib import Path

REPO='Guyweather/guyweather.github.io'
BRANCH='research/timed-worker-v1'
FIRST=datetime(2026,12,20,6,tzinfo=UTC)
SIX=timedelta(hours=6)
HALF=timedelta(minutes=30)


def ensure(ok):
    if not ok:
        raise ValueError('candidate provenance mismatch')


def utc(s):
    t=datetime.fromisoformat(s)
    ensure(t.utcoffset()==timedelta(0))
    return t


def api(path,log=False):
    cmd=['gh','api','repos/'+REPO+'/'+path]
    if log:
        cmd.append('--allow-escape-sequences')
    data=subprocess.check_output(cmd,timeout=40)
    return data.decode('utf-8-sig') if log else json.loads(data)


def read_result(log,run,slot):
    entries=[line.partition(' ')[2] for line in log.splitlines()]
    ensure(not any(x.startswith('Attempt failed') for x in entries))
    mark,=[s for s in entries if s.startswith('EXTERNAL_CLOCK ')]
    ensure(mark==f'EXTERNAL_CLOCK wake push external {run} {slot.isoformat()}')
    done,=[s for s in entries if s.startswith('FINISHED ')]
    _,kind,key,start,end,ready,n=done.split()
    cycle,=[json.loads(s) for s in entries if s.startswith('{"task": "cycle"')]
    ensure(kind=='wake' and key==cycle['scheduled_utc']==slot.isoformat() and n=='294')
    ensure(cycle['issue']==(slot-SIX).isoformat() and cycle['site_days']==36
           and cycle['status']=='withheld' and cycle['publication_allowed'] is False
           and start==cycle['triggered_utc'] and end==cycle['completed_utc'])
    ensure(slot<=utc(start)<slot+HALF and utc(start)<=utc(cycle['received'])
           <=utc(cycle['forecast_completed'])<=utc(end)<=utc(ready)<slot+SIX)
    return dict(run=run,start=start,completed=end,ready=ready)


def inspect(slot):
    key=slot.strftime('%Y%m%dT%HZ')
    path='wake/'+key+'.txt'
    commits=api(f'commits?sha={BRANCH}&path={path}&per_page=2')
    if not commits:
        return dict(problem='missing marker')
    if len(commits)!=1:
        return dict(problem='marker rewritten')
    sha=commits[0]['sha']
    detail=api('commits/'+sha)
    file,=detail['files']
    ensure(file['filename']==path and file['status']=='added')
    sent=utc(detail['commit']['committer']['date'])
    ensure(slot-HALF<=sent<slot)
    runs=api(f'actions/runs?event=push&head_sha={sha}&branch={BRANCH}')['workflow_runs']
    actual=[x for x in runs if x['workflow_id']==460996056]
    if len(actual)!=1:
        return dict(problem='expected one worker',count=len(actual),sha=sha)
    r=actual[0]
    ensure(r['head_sha']==sha and r['head_branch']==BRANCH and r['event']=='push'
           and r['head_repository']['full_name']==REPO and r['run_attempt']==1)
    if r['conclusion']!='success':
        return dict(problem=r['conclusion'] or r['status'],run=r['id'])
    job,=[j for j in api(f"actions/runs/{r['id']}/jobs")['jobs']
          if j['name']=='audit' and j['conclusion']=='success']
    from replay_worker import replay
    log=api(f"actions/jobs/{job['id']}/logs",True)
    row=read_result(log,r['id'],slot)
    row['replay']=replay(log,slot,row,api)
    ensure(sent<=utc(job['started_at'])<=utc(row['start'])
           and utc(row['ready'])<utc(job['completed_at'])+timedelta(seconds=1))
    return dict(row,marker=sha,requested=sent.isoformat(),job=job['id'])


def review(now,lookup=inspect):
    # Scan at most the five latest due slots. Do not count across a gap.
    last=(now-HALF-FIRST)//SIX
    rows=[]
    previous=None
    streak=0
    for i in range(max(0,last-4),last+1):
        slot=FIRST+i*SIX
        row=dict(lookup(slot),slot=slot.isoformat())
        if 'problem' in row:
            streak=0
            previous=None
        else:
            if previous:
                gaps={k:(utc(row[k])-utc(previous[k])).total_seconds()
                      for k in ('start','completed','ready')}
                row.update(gap_seconds=gaps)
                ok=all(0<gaps[k]<=21600 for k in ('start','completed','ready'))
                row['within_bound']=ok
                streak=streak+1 if ok else 0
            previous=row
        rows.append(row)
    return dict(slots=rows,observed_streak=streak,automatic_approval=False,
                publication_allowed=False)


if __name__=='__main__':
    import sys
    if '--preflight' in sys.argv:
        probe=api('actions/jobs/156061741433/logs',True)
        ensure('FINISHED probe ' in probe)
        try:
            read_result(probe,50577071890,FIRST-SIX)
        except ValueError:
            print('Manual probe excluded')
        else:
            raise RuntimeError('probe counted')
        print('First marker lookup',inspect(FIRST))
    result=review(datetime.now(UTC))
    print(json.dumps(result))
    Path('timing.json').write_text(json.dumps(result,indent=2))
    if any('problem' in x or x.get('within_bound') is False for x in result['slots']):
        print('::warning::Missing, unsuccessful or late interval. Review actual timestamps.')
