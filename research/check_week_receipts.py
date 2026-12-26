"""Offline developer check. Inputs are original job logs, field inputs are synthetic."""
import base64, gzip, hashlib, json, math
from pathlib import Path
from datetime import datetime, timedelta, UTC
from tempfile import TemporaryDirectory
from local_field import read_snapshot, run
from test_local_field import example

H=timedelta(hours=1)
PAIRS=[
    (12,160244506722,160244725214,51832553990,'b41589084160484b783f695cf63d7b803bc30b91e584020dfe3f7c9d6c8d14bf'),
    (18,160383249340,160383480340,51875776432,'0a7f263d4d1d5f516fb3b26e745b787742d1a5f3a3b09b62fbc23063716c22c9')]


def unpack(job,key=None):
    prefix='CLOCK' if key else 'FORWARD'
    parts=[]
    pin=None
    size=0
    for line in Path(f'{job}.log').read_text(encoding='utf-8-sig').splitlines():
        fields=line.split()
        if len(fields)<3 or (key and fields[2]!=key):
            continue
        tag=fields[1]
        if tag==prefix+'_FILE':
            assert pin is None
            pin,length=fields[-2:]
        if tag==prefix+'_PART':
            assert pin and int(fields[-2])==size
            parts.append(fields[-1])
            size+=len(parts[-1])
    assert pin and size==int(length)
    body=gzip.decompress(base64.b64decode(''.join(parts),validate=True))
    assert hashlib.sha256(body).hexdigest()==pin
    return body,pin


def check(hour,source,forward,source_run,pin):
    issue=datetime(2026,12,25,hour,tzinfo=UTC)
    key=issue.strftime('%Y%m%dT%HZ.json')
    body,digest=unpack(source,key)
    cycle=json.loads(unpack(source,(issue+6*H).strftime('cycle-%Y%m%dT%HZ.json'))[0])
    raw,got=unpack(forward)
    assert got==pin and cycle['response_sha256']==digest
    f=json.loads(raw)
    assert f['publication_allowed'] is False and cycle['publication_allowed'] is False
    assert f['source']==json.loads(body)['sha256'] and int(f['source_run'])==source_run
    assert f['issue']==issue.isoformat()==cycle['issue']
    with TemporaryDirectory() as d:
        file=Path(d)/key
        file.write_bytes(body)
        snap=read_snapshot(file,issue,digest)
    created=datetime.fromisoformat(f['created'])
    assert issue+6*H<=snap.received<=datetime.fromisoformat(cycle['completed_utc'])<=created<issue+12*H
    variables={'temperature_2m':0,'relative_humidity_2m':1}
    expected={(s,issue+k*H,v) for s in snap.sites for k in range(48,120) for v in variables}
    for site,lead,t,var,x,y,fallback in f['rows']:
        time=datetime.fromisoformat(t)
        expected.remove((site,time,var))
        assert lead==(time-issue).days and x==snap.sites[site]['weather'][time][variables[var]]
        assert math.isfinite(y) and (not fallback or x==y)
    assert not expected and len(f['rows'])==864
    dates=[str((datetime(2026,12,26)+i*24*H).date()) for i in range(7)]
    n=0
    for name in snap.sites:
        for mode in ('baseline','accurate','enhanced'):
            r=run(example(mode,name),snap,audit=True)
            assert r['actionable'] is False and r['publication_allowed'] is False
            assert [x['date'] for x in r['daily']]==dates
            for row in r['daily']:
                assert len(row['audit'])==2
                for a in row['audit']:
                    assert math.isclose(a['net'],.8*a['gross'],abs_tol=1e-8)
                    assert math.isclose(a['litres'],20000*a['gross'],abs_tol=1e-8)
                    n+=1
    assert n==252
    print('PASS',hour,digest,'864 inputs matched',n,'scenario rows',dates[0],dates[-1])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    for args in PAIRS:
        check(*args)
