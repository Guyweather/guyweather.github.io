"""Measure primary delay after independently observed delivery of identical values."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from provider_evidence import delivery, UNITS
from timed_audit import ensure, utc, api, REPO, SIX
from verify_refresh import archive


def read(log,issue):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'job.log'
        path.write_text(log)
        result=archive(path)
    cycle=result[(issue+SIX).strftime('cycle-%Y%m%dT%HZ.json')]
    key=issue.strftime('%Y%m%dT%HZ.json')
    checksum,=[line.split()[3] for line in log.splitlines() if line.split()[1:3]==['CLOCK_FILE',key]]
    ensure(cycle['response_sha256']==checksum and cycle['publication_allowed'] is False
           and cycle['task']=='cycle' and cycle['status']=='withheld' and cycle['site_days']==36
           and utc(cycle['issue'])==issue and utc(cycle['scheduled_utc'])==issue+SIX
           and cycle['received']==result[key]['received'])
    return cycle,result[key]


def compare(primary,external,first,other):
    issue=utc(first['issue'])
    a,x=read(external,issue)
    b,y=read(primary,issue)
    ensure(x['sha256']==first['body_sha256'] and x['received']==first['delivered_by_utc'])
    for cycle,source in [(a,x),(b,y)]:
        delivery(source,issue,dict(slot=cycle['scheduled_utc'],start=cycle['triggered_utc'],
                 ready=cycle['completed_utc'],completed=cycle['completed_utc'],job=0,
                 replay=dict(issue=cycle['issue'])))
    left,right=json.loads(x['body']),json.loads(y['body'])
    fields=('latitude','longitude','elevation','hourly_units','timezone')
    ensure(all(all(l[k]==r[k] for k in fields) for l,r in zip(left,right,strict=True)))
    pairs=[(u,v) for l,r in zip(left,right,strict=True) for k in UNITS
           for u,v in zip(l['hourly'][k],r['hourly'][k],strict=True)]
    missing=sum(u is None or v is None for u,v in pairs)
    changes=sum(u!=v for u,v in pairs)
    gap=(utc(y['requested'])-utc(x['received'])).total_seconds()
    return dict(issue=first['issue'],external_job=first['job'],primary_job=other,
                cells=len(pairs),missing=missing,changed=changes,
                primary_min_request_lag_s=gap if gap>=0 and not changes else None,
                primary_body_sha256=y['sha256'],external_body_sha256=x['sha256'],
                publication_allowed=False,automatic_approval=False)


def collect(run,rows):
    detail=api(f'actions/runs/{run}')
    ensure(detail['workflow_id']==458794591 and detail['head_repository']['full_name']==REPO
           and detail['event']=='schedule' and detail['head_branch']=='main'
           and detail['run_attempt']==1 and detail['conclusion']=='success')
    job,=[j for j in api(f'actions/runs/{run}/jobs')['jobs'] if j['name']=='audit' and j['conclusion']=='success']
    log=api(f"actions/jobs/{job['id']}/logs",True)
    cycle,=[json.loads(line.partition(' ')[2]) for line in log.splitlines()
            if line.partition(' ')[2].startswith('{"task": "cycle"')]
    match=[r for r in rows if r.get('issue')==cycle['issue']]
    if not match:
        return dict(run=run,issue=cycle['issue'],problem='No verified external pair in audit window')
    row,=match
    return compare(log,api(f"actions/jobs/{row['job']}/logs",True),row,job['id'])


if __name__=='__main__':
    rows=json.loads(Path('provider.json').read_text())['deliveries']
    output=[]
    for arg in sys.argv[1:]:
        result=collect(int(arg),rows)
        print('PAIR',json.dumps(result))
        output.append(result)
    Path('delivery_pairs.json').write_text(json.dumps(output,indent=2))
