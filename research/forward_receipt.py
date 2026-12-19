"""Offline structural check of the fixed seven-day local correction cohort.
Verify upstream scheduled first attempt and log provenance separately.
"""
import base64
import gzip
import hashlib
import json
import math
from datetime import datetime, timedelta, UTC

H = timedelta(hours=1)
FIRST = datetime(2026,12,19,12,tzinfo=UTC)
SITES = {'Aishalton','Annai','Karasabai','Lethem','Rupunau','Surama'}
VARS = {'temperature_2m','relative_humidity_2m'}
MODEL = '0b29d451175c3130dae2977c7e82063fab82ef59f95509644c0801a35d81c582'


def require(condition):
    if not condition:
        raise ValueError("invalid withheld record")


def stamp(s):
    t = datetime.fromisoformat(s)
    require(t.utcoffset() == timedelta(0))
    return t


def check_grid(record):
    issue = stamp(record['issue'])
    require(issue.timestamp()%21600 == 0 and record['publication_allowed'] is False
            and record['model'] == MODEL)
    expected = {(site, day, issue+(24*day+h)*H, var) for site in SITES
                for day in (2,3,4) for h in range(24) for var in VARS}
    for site, day, valid, var, raw, estimate, fallback in record['rows']:
        key = (site, day, stamp(valid), var)
        require(key in expected and type(day) is int)
        expected.remove(key)
        require(all(type(x) in (float,int) and math.isfinite(x) for x in (raw,estimate)))
        require(type(fallback) is bool and (not fallback or raw == estimate))
        if var == 'relative_humidity_2m':
            require(0 <= raw <= 100 and 0 <= estimate <= 100)
    require(not expected)
    return issue


def check_source(cycle, envelope):
    require(hashlib.sha256(envelope).hexdigest() == cycle['response_sha256'])
    source = json.loads(envelope)
    require(hashlib.sha256(source['body'].encode()).hexdigest() == source['sha256'])
    require(stamp(cycle['triggered_utc']) <= stamp(source['requested'])
            <= stamp(source['received']) == stamp(cycle['received']))
    return source['sha256']


def verify(log, run, cycle, envelope):
    headers, parts = [], []
    size = 0
    for line in log.splitlines():
        fields = line.split()
        if fields[1:2] == ['FORWARD_FILE']:
            headers.append(fields[2:])
        if fields[1:2] == ['FORWARD_PART']:
            require(len(headers)==1 and len(fields)==4 and int(fields[2])==size)
            parts.append(fields[3])
            size += len(fields[3])
    if not headers:
        raise ValueError("no retained predictions")
    (pin, length), = headers
    require(size == int(length))
    raw = gzip.decompress(base64.b64decode(''.join(parts),validate=True))
    require(hashlib.sha256(raw).hexdigest() == pin)
    record = json.loads(raw)
    issue = check_grid(record)
    require(FIRST <= issue < FIRST+168*H and record['source_run']==str(run)
            and issue==stamp(cycle['issue']) and record['source']==check_source(cycle, envelope)
            and cycle['publication_allowed'] is False and cycle['status']=='withheld'
            and cycle['site_days']==36 and cycle['task']=='cycle')
    require(issue+6*H==stamp(cycle['scheduled_utc'])<=stamp(cycle['triggered_utc'])
            <=stamp(cycle['received'])<=stamp(cycle['completed_utc'])
            <=stamp(record['created'])<issue+12*H)
    return dict(issue=record['issue'], rows=len(record['rows']), digest=pin,
                publication_allowed=False, skill_verified=False)
