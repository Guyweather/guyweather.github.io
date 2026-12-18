"""Verify a single research clock job log, never execute its contents."""
import base64
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from phase1_replay import PIN
from field_refresh import read_snapshot, target, daily
from refresh_shadow import verify_record


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unpack(log):
    entries = {}
    for line in log.splitlines():
        match = re.search(r'(?:^|\s)CLOCK_(FILE|PART) ([\w.-]+\.json) (\w+) ([\w+/=]+)$',line)
        if not match:
            continue
        kind, name, key, value = match.groups()
        if kind == 'FILE':
            if name in entries or not re.fullmatch('[a-f0-9]{64}', key):
                raise ValueError('Repeated or malformed header')
            entries[name] = [key, int(value), '']
        else:
            if name not in entries or len(entries[name][2]) != int(key):
                raise ValueError('Missing or overlapping chunk')
            entries[name][2] += value
    files = {}
    for name,(expected,size,body) in entries.items():
        if size != len(body) or size > 200000:
            raise ValueError('Missing or oversized payload')
        data = gzip.decompress(base64.b64decode(body,validate=True))
        if digest(data) != expected:
            raise ValueError('Digest mismatch')
        files[name] = data
    if not files:
        raise ValueError('Empty evidence')
    return files


# Derived from artifact 15943989706. Only the unchanged wind MLP is
# retained. refresh_shadow.evaluate also checks the inner model digest.
WIND_ARCHIVE = "4fb526cc3a5e653c9e222a0616cbae5d90136300f73e36d17716057b180c2d37"


def check_archive(archive, expected):
    allowed = {PIN}
    if tuple(expected) == ("cycle",):
        allowed.add(WIND_ARCHIVE)
    with Path(archive).open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest() not in allowed:
            raise ValueError("Incorrect training archive")



def audit(log, archive, expected):
    expected = tuple(expected)
    check_archive(archive, expected)
    files = unpack(log)
    results = {}
    for kind in expected:
        done, = [k for k in files if re.fullmatch(kind+r'-\d{8}T\d{2}Z\.json',k)]
        row = json.loads(files[done])
        due, start, end = [datetime.fromisoformat(row[k]) for k in
                           ('scheduled_utc','triggered_utc','completed_utc')]
        attempt = done[:-5]+start.strftime('-%H%M%S%f.start.json')
        meta = json.loads(files[attempt])
        if (row['task'] != kind or row['publication_allowed'] is not False or
            done != kind+due.strftime('-%Y%m%dT%HZ.json') or
            not due <= start <= end or row['delay_seconds'] != (start-due).total_seconds() or
            any(row[key] != meta[key] for key in ('task','scheduled_utc','triggered_utc','delay_seconds','publication_allowed'))):
            raise ValueError('Inconsistent job receipt')
        if kind == 'cycle':
            issue,received,finished = [datetime.fromisoformat(row[k]) for k in
                                        ('issue','received','forecast_completed')]
            stem = issue.strftime('%Y%m%dT%HZ')
            wind = files[stem+'.wind.json']
            if (row['status'] != 'withheld' or target(start) != issue or target(end) != issue
                or target(due) != issue or due.minute or due.second or due.microsecond or due.hour%6
                or not start <= received <= finished <= end
                or json.loads(wind)['completed'] != row['forecast_completed']):
                raise ValueError('Inconsistent forecast times')
            with TemporaryDirectory() as tmp:
                path = Path(tmp)/(stem+'.json')
                path.write_bytes(files[path.name])
                snap = read_snapshot(path,issue,row['response_sha256'])
                if (snap.received != received or row['site_days'] != 36 or
                    len(list(daily(snap))) != 36 or not snap.usable(end)):
                    raise ValueError('Bad snapshot')
                verify_record(archive,snap,wind,row['wind_sha256'])
        elif kind == 'monthly':
            if (due != start.replace(day=1,hour=0,minute=0,second=0,microsecond=0)
                or row['fits'] != 48 or row['active_changed'] is not False
                or row['eligible'] is not False or not row['status'].startswith('hold_')
                or digest(row['report'].encode()) != row['report_sha256']
                or len(row['report'].splitlines()) != 49):
                raise ValueError('Invalid rehearsal')
        else:
            raise ValueError('Unknown task')
        results[kind] = {key:row[key] for key in ('status','scheduled_utc','triggered_utc','completed_utc','delay_seconds')}
    return results


if __name__ == '__main__':
    log, archive, *tasks = sys.argv[1:]
    if not tasks:
        raise SystemExit('Specify cycle and/or monthly')
    print(json.dumps(audit(Path(log).read_text(),Path(archive),tasks),indent=2))
