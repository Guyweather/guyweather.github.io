"""Offline after log retrieval. No training, model selection or publication."""
import base64
import gzip
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from datetime import timedelta
from forward_receipt import verify, stamp, FIRST, H, SITES
from clock_history import extract

REPO = 'Guyweather/guyweather.github.io'


def api(path):
    return subprocess.check_output(['gh','api','repos/'+REPO+'/actions/'+path,
                                    '--allow-escape-sequences'],timeout=60)


def check(ok):
    if not ok:
        raise ValueError('invalid retained forecast evidence')


def checked_job(run, source):
    meta = json.loads(api(f'runs/{run}'))
    wid,event,name = ((458794591,'schedule','phase1-clock') if source else
                      (460367068,'workflow_run','phase1-forward-local'))
    check(meta['workflow_id']==wid and meta['event']==event and meta['id']==run
          and meta['run_attempt']==1 and meta['head_branch']=='main'
          and meta['head_repository']['full_name']==REPO and meta['conclusion']=='success'
          and meta['path']==f'.github/workflows/{name}.yml')
    j, = [j for j in json.loads(api(f'runs/{run}/jobs'))['jobs']
          if j['name']=='audit' and j['conclusion']=='success']
    return j,api('jobs/'+str(j['id'])+'/logs').decode('utf-8-sig')


def audit(run):
    job, log = checked_job(run,False)
    match, = re.findall(r'(?m)^\S+ SHADOW scheduled (\d+) (\S+) 864 publication disabled\s*$',log)
    source,issue = int(match[0]),stamp(match[1])
    if not FIRST<=issue<FIRST+168*H:
        print('Excluded outside cohort',source,issue)
        return
    original, prior = checked_job(source,True)
    cycle,pin,_ = extract(prior,source)
    check(stamp(cycle['issue'])==issue)
    key = issue.strftime('%Y%m%dT%HZ.json')
    envelope = gzip.decompress(base64.b64decode(''.join(
        x.split()[4] for x in prior.splitlines() if x.split()[1:3]==['CLOCK_PART',key]),validate=True))
    result = verify(log,source,cycle,envelope)
    data = gzip.decompress(base64.b64decode(''.join(
        x.split()[3] for x in log.splitlines() if x.split()[1:2]==['FORWARD_PART']),validate=True))
    check(hashlib.sha256(data).hexdigest()==result['digest'])
    record = json.loads(data)
    from numerical_replay import replay
    result['maximum_replay_error'] = replay(record)
    created = stamp(record['created'])
    check(stamp(original['started_at'])<=stamp(cycle['triggered_utc'])
          and stamp(job['started_at'])<=created<stamp(job['completed_at'])+timedelta(seconds=1))
    # Compare every raw value to the same location, UTC hour and variable.
    body = json.loads(json.loads(envelope)['body'])
    check(len(body)==len(SITES))
    grid = {}
    for i,(site,b) in enumerate(zip(sorted(SITES),body,strict=True)):
        check(b.get('location_id',0)==i and b['utc_offset_seconds']==0)
        h=b['hourly']
        check(len(set(h['time']))==len(h['time']))
        grid[site] = (h,{t:j for j,t in enumerate(h['time'])})
    for site,day,valid,var,raw,est,fallback in record['rows']:
        h,indices = grid[site]
        check(raw==h[var][indices[stamp(valid).strftime('%Y-%m-%dT%H:%M')]])
    result.update(forward_run=run,source_run=source,created=record['created'],
                  source_job=original['id'],forward_job=job['id'],cycle_digest=pin,
                  fallback=sum(r[-1] for r in record['rows']),
                  earliest_valid=min(r[2] for r in record['rows']))
    out=Path('validated')/issue.strftime('%Y%m%dT%HZ')
    out.mkdir(parents=True,exist_ok=False)
    for name,blob in [('predictions',data),('source',envelope),
                      ('cycle',json.dumps(cycle).encode()),('audit',json.dumps(result).encode())]:
        (out/(name+'.json')).write_bytes(blob)
    print('CAPTURE_VERIFIED',json.dumps(result))


if __name__=='__main__':
    for arg in sys.argv[1:]:
        check(arg.isdigit())
        audit(int(arg))
