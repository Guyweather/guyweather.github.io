"""Read-only replay of the Dec 19 interruption. No synthetic uptime credit."""
from datetime import timedelta
from pathlib import Path
import base64
import json
from tempfile import TemporaryDirectory
from timed_audit import api, ensure, utc, SIX
from verify_refresh import archive
from replay_worker import replay

JOBS=(155884024301,155885020251,155891698395,155891883640)
RECEIPT='contents/refresh/20261219T18Z.json?ref=research/elapsed-recovery-1219'


def one(log,tag):
    row,=[s.partition(' ')[2][len(tag):] for s in log.splitlines() if s.partition(' ')[2].startswith(tag)]
    return row


def timing(first,blocked,second,cycle,done,restored):
    slot=utc(first['slot'])
    start,expiry,takeover=utc(first['start']),utc(first['until']),utc(second['start'])
    received,completed=utc(cycle['received']),utc(cycle['completed_utc'])
    ready=utc(restored['completed'])
    ensure(first['generation']==1 and second['generation']==done['generation']==2 and
           first['state']==second['state']=='leased' and done['state']=='done'
           and first['worker']!=second['worker']==done['worker']
           and done['origin']=='controlled_interruption' and done['scheduled_credit'] is False
           and done['lease_acquired'] is True)
    ensure(first['slot']==second['slot']==done['slot']==cycle['scheduled_utc'] and
           second['start']==done['start'] and second['until']==done['until']
           and utc(cycle['issue'])==slot-SIX and restored['issue']==cycle['issue']
           and cycle['status']=='withheld' and cycle['site_days']==36)
    ensure(all(r['publication_allowed'] is False for r in (first,second,done,cycle,restored)))
    ensure(done['completed']==cycle['completed_utc'] and all(
           done[k]==cycle[k] for k in ('response_sha256','wind_sha256')))
    ensure(expiry==start+timedelta(minutes=20) and
           slot<=start<=blocked<expiry<=takeover<=utc(cycle['triggered_utc'])<=received<=
           utc(cycle['forecast_completed'])<=completed<=ready<utc(second['until'])<=slot+SIX)
    return dict(first_claim_to_restored_s=(ready-start).total_seconds(),
                expiry_to_takeover_s=(takeover-expiry).total_seconds(),
                takeover_to_restored_s=(ready-takeover).total_seconds(),
                receipt_to_restored_s=(ready-received).total_seconds(),
                provider_first_available=None,scheduled_credit=False,publication_allowed=False)


def verify(logs,record,get):
    reserve,take,compute,finish=logs
    first=json.loads(one(reserve,'Controlled stop with real lease '))
    blocked=utc(one(take,'Active lease blocked replacement '))
    second=json.loads(one(take,'Actual takeover ').split(' ',1)[1])
    done=json.loads(one(finish,'Real withheld calculation after recovery '))
    ensure(record==done)
    cycle=json.loads('{"task": '+one(compute,'{"task": '))
    with TemporaryDirectory() as tmp:
        f=Path(tmp)/'log'
        f.write_text(compute)
        restored=archive(f)['withheld-ridge.json']
    results=timing(first,blocked,second,cycle,done,restored)
    results['model']=replay(compute,utc(first['slot']),dict(completed=done['completed'],
                               ready=restored['completed']),get)
    return results


if __name__=='__main__':
    logs=[api(f'actions/jobs/{j}/logs',True) for j in JOBS]
    record=json.loads(base64.b64decode(api(RECEIPT)['content']))
    result=verify(logs,record,api)
    print('RECOVERY',json.dumps(result))
    Path('recovery.json').write_text(json.dumps(result,indent=2))
