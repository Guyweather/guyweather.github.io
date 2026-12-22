"""Observe completed wakes independently of the later primary clock. No dispatch."""
from datetime import datetime, timedelta, UTC
from pathlib import Path
import json
import re
import sys

from timed_audit import BRANCH, REPO, SIX, HALF, api, ensure, inspect, utc
from provider_evidence import collect


def wake(run, detail):
    ensure(run['workflow_id']==460996056 and run['event']=='push' and
           run['head_repository']['full_name']==REPO and run['head_branch']==BRANCH
           and run['run_attempt']==1 and run['status']=='completed'
           and detail['sha']==run['head_sha'])
    change,=detail['files']
    ensure(change['status']=='added')
    match=re.fullmatch(r'wake/(\d{8}T(?:00|06|12|18)Z)\.txt',change['filename'])
    ensure(match is not None)
    slot=datetime.strptime(match.group(1),'%Y%m%dT%HZ').replace(tzinfo=UTC)
    ensure(slot-HALF<=utc(detail['commit']['committer']['date'])<slot)
    return slot


def measure(slot,row,receipt,observed,live):
    ensure(row['job']==receipt['job'] and utc(receipt['issue'])==slot-SIX)
    delivered=utc(receipt['delivered_by_utc'])
    ready=utc(row['ready'])
    ensure(slot<=utc(row['start'])<=delivered<=utc(row['completed'])<=ready<=observed)
    return dict(issue=receipt['issue'],job=row['job'],ready=row['ready'],
                delivered=receipt['delivered_by_utc'],receipt_to_ready_s=(ready-delivered).total_seconds(),
                over_proposed_60s=ready-delivered>timedelta(seconds=60),
                audit_after_delivery_s=(observed-delivered).total_seconds() if live else None,
                review_after_5min=observed-delivered>timedelta(minutes=5) if live else None,
                provider_first_available=None,automatic_approval=False,publication_allowed=False)


def check_run(run_id,live):
    run=api(f'actions/runs/{run_id}')
    ensure(run['id']==run_id)
    slot=wake(run,api('commits/'+run['head_sha']))
    ensure(run['conclusion']=='success')
    row=inspect(slot)
    ensure('problem' not in row and row['run']==run_id and row['marker']==run['head_sha'])
    data=dict(slots=[dict(row,slot=slot.isoformat())])
    receipt,=collect(data,lambda j:api(f'actions/jobs/{j}/logs',True))
    result=measure(slot,row,receipt,datetime.now(UTC),live)
    result.update(run=run_id,source_digest=row['replay']['source_digest'],replay=row['replay'])
    print('CHECK',json.dumps(result),flush=True)
    if result['over_proposed_60s'] or result['review_after_5min']:
        print('::warning::Review processing or observation latency against proposed targets')
    return result


if __name__=='__main__':
    mode,*ids=sys.argv[1:]
    ensure((mode=='live' and len(ids)==1) or (mode=='replay' and len(ids)>0))
    out=[check_run(int(k),mode=='live') for k in ids]
    Path('worker_watch.json').write_text(json.dumps(out,indent=2))
