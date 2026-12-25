"""One research receipt per UTC slot. Pure transitions plus a GitHub Contents adapter.
Only a committed done record is authoritative. Duplicate computation is possible.
Run on trusted research workers only. Never publish results from a lease.
"""
import base64
import json
import re
import subprocess
from datetime import datetime, UTC, timedelta

from refresh_guard import SIX, utc, completion

BRANCH = "research/refresh-state-v1"
API = "repos/Guyweather/guyweather.github.io/contents/"
TTL = timedelta(minutes=20)  # Exceeds the current 18 minute worker timeout.


class Busy(Exception):
    pass


def require(ok):
    if not ok:
        raise ValueError("inconsistent research receipt")


def time_of(value):
    return utc(datetime.fromisoformat(value))


def key(slot):
    slot = utc(slot)
    require(slot.timestamp() % 21600 == 0)
    return "refresh/" + slot.strftime("%Y%m%dT%HZ.json")


def claim(previous, slot, now, worker):
    slot, now = utc(slot), utc(now)
    key(slot)
    require(slot <= now < slot+SIX and re.fullmatch(r"[1-9][0-9]*:[1-9][0-9]*",worker))
    generation = 1
    if previous is not None:
        require(previous['slot']==slot.isoformat() and previous['publication_allowed'] is False)
        if previous['state']=='done':
            raise Busy("already completed")
        require(previous['state']=='leased' and previous['worker']!=worker
                and type(previous['generation']) is int and previous['generation']>=1)
        start = time_of(previous['start'])
        require(slot <= start < slot+SIX and time_of(previous['until'])==min(start+TTL,slot+SIX))
        if now < time_of(previous['until']):
            raise Busy("worker still active")
        generation = previous['generation']+1
    return dict(slot=slot.isoformat(),state='leased',worker=worker,generation=generation,
                start=now.isoformat(),until=min(now+TTL,slot+SIX).isoformat(),publication_allowed=False)


def finish(lease, cycle, now, last):
    slot, start, now = time_of(lease['slot']), time_of(lease['start']), utc(now)
    require(lease['state']=='leased' and lease['publication_allowed'] is False
            and now < time_of(lease['until']) == min(start+TTL,slot+SIX))
    require(cycle['task']=='cycle' and cycle['status']=='withheld'
            and cycle['publication_allowed'] is False and cycle['site_days']==36
            and time_of(cycle['scheduled_utc'])==slot and time_of(cycle['issue'])==slot-SIX)
    triggered = time_of(cycle['triggered_utc'])
    end = time_of(cycle['completed_utc'])
    require(start <= triggered <= time_of(cycle['received'])
            <= time_of(cycle['forecast_completed']) <= end <= now)
    timing = completion(slot,triggered,end,utc(last))
    require(all(re.fullmatch('[0-9a-f]{64}',cycle[k]) for k in ('response_sha256','wind_sha256')))
    return dict(lease,state='done',completed=cycle['completed_utc'],
                response_sha256=cycle['response_sha256'],wind_sha256=cycle['wind_sha256'],
                overrun_seconds=timing['overrun_seconds'],last_completed=utc(last).isoformat())


def encoded(record):
    return json.dumps(record,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n'


def api(path, payload=None):
    cmd = ['gh','api',API+path]
    if payload is not None:
        cmd.extend(['--method','PUT','--input','-'])
    p = subprocess.run(cmd,input=None if payload is None else json.dumps(payload),
                       text=True,capture_output=True,timeout=45,check=True)
    return json.loads(p.stdout)


def put(record, expected):
    """Never retry an ambiguous response by overwriting a newer revision."""
    path = key(time_of(record['slot']))
    payload = dict(branch=BRANCH,message='Research refresh '+record['state']+' '+path,
                   content=base64.b64encode(encoded(record).encode()).decode())
    if expected is not None:
        require(re.fullmatch('[a-f0-9]{40}',expected))
        payload['sha']=expected
    else:
        require(record['state']=='leased' and record['generation']==1)
    try:
        return api(path,payload)['content']['sha']
    except subprocess.TimeoutExpired:
        # A PUT can commit even when the acknowledgement is lost. Never
        # repeat it. Continue only for an exact, versioned readback.
        current = api(path+'?ref='+BRANCH)
        raw = base64.b64decode(''.join(current['content'].split()),validate=True)
        require(raw == encoded(record).encode() and
                re.fullmatch('[a-f0-9]{40}',current['sha']) is not None)
        return current['sha']


def acquire(slot, worker):
    """Create without a SHA. If occupied, read and conditionally reclaim expired leases."""
    new = claim(None,slot,datetime.now(UTC),worker)
    try:
        return new,put(new,None)
    except subprocess.CalledProcessError:
        obj = api(key(slot)+'?ref='+BRANCH)
        old = json.loads(base64.b64decode(obj['content']))
        new = claim(old,slot,datetime.now(UTC),worker)
        return new,put(new,obj['sha'])


def prior_completion(slot):
    """Require the immediately previous slot. Missing history needs reconciliation."""
    previous = utc(slot)-SIX
    path = key(previous)
    obj = api(path+'?ref='+BRANCH)
    record = json.loads(base64.b64decode(obj['content']))
    require(record['state']=='done' and record['publication_allowed'] is False
            and record['slot']==previous.isoformat()
            and type(record['generation']) is int and record['generation']>=1
            and re.fullmatch(r'[1-9][0-9]*:[1-9][0-9]*',record['worker']))
    require(all(re.fullmatch('[0-9a-f]{64}',record[k])
                for k in ('response_sha256','wind_sha256')))
    start, end = time_of(record['start']), time_of(record['completed'])
    require(previous <= start <= end < time_of(record['until'])
            == min(start+TTL, previous+SIX))
    prior = time_of(record['last_completed'])
    require(previous-SIX <= prior < previous)
    require(record['overrun_seconds']==max(0.,(end-prior-SIX).total_seconds()))
    return end


def guarded_cycle(slot, worker, compute):
    """compute returns a withheld research_clock cycle. Abort on uncertain writes."""
    last = prior_completion(slot)
    lease, version = acquire(slot,worker)
    cycle = compute()
    record = finish(lease,cycle,datetime.now(UTC),last)
    put(record,version)
    return record
