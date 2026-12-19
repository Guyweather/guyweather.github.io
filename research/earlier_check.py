"""Recheck historical pairs without installing the model stack."""
import base64, gzip, hashlib, json, math, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import fmean

sites='Aishalton Annai Karasabai Lethem Rupunau Surama'.split()
variables=['temperature_2m','precipitation','relative_humidity_2m','wind_speed_10m']


def decode(log):
    stream=''
    for line in log.splitlines():
        if 'Z EARLIER_FILE ' in line:
            _,_,pin,size=line.split()
        if 'Z EARLIER_PART ' in line:
            _,_,offset,part=line.split()
            if int(offset)!=len(stream):
                raise ValueError('Offset')
            stream+=part
    data=gzip.decompress(base64.b64decode(stream,validate=True))
    if len(stream)!=int(size) or hashlib.sha256(data).hexdigest()!=pin:
        raise ValueError('Digest')
    return json.loads(data)


def check(rows):
    expected=set()
    for day in range(6,8):
        origin=datetime(2026,12,day,12,tzinfo=timezone.utc)
        for lead in range(1,5):
            for hour in range(6):
                valid=(origin+timedelta(days=lead,hours=hour)).isoformat()
                for site in sites:
                    for v in variables:
                        expected.add((origin.isoformat(),lead,valid,site,v))
    refs={}
    for r in rows:
        v=r['variable']
        key=r['origin'],r['nominal_day'],r['valid'],r['site'],v
        if key not in expected:
            raise ValueError('Unexpected or duplicated row')
        expected.remove(key)
        k=key[2:]
        if refs.setdefault(k,r['era5'])!=r['era5']:
            raise ValueError('Reference changed between windows')
        family=['lstm','raw','lstm','mlp'][variables.index(v)]
        if r['model']!=family or (family=='raw' and r['value']!=r['raw']):
            raise ValueError('Wrong fallback')
        for field in ('raw','value','era5'):
            x=r[field]
            if type(x) not in (int,float) or not math.isfinite(x) or not (
                -80<x<65 if v==variables[0] else 0<=x<=100 if v==variables[2] else x>=0):
                raise ValueError('Range')
    if expected:
        raise ValueError('Missing row')
    return len(refs)


def errors(rows):
    return [fmean(abs(r[col]-r['era5']) for r in rows) for col in ('raw','value')]


def report(rows):
    print('distinct site/hour/variable references',check(rows))
    for v in variables:
        all_rows=[r for r in rows if r['variable']==v]
        corrected=[r for r in all_rows if r['model']!='raw']
        print(v,len(all_rows),errors(all_rows),len(corrected))
        if not corrected:
            continue
        print('corrected',errors(corrected))
        if v in (variables[0],variables[2]):
            late=[r for r in corrected if r['nominal_day']>1]
            print('days 2-4', errors(late))
            first=[r for r in corrected if r['nominal_day']==1]
            print('with first day raw', (3*errors(late)[1]+errors(first)[0])/4)
        for col in ['site','origin','nominal_day']:
            for label in sorted({r[col] for r in corrected}):
                part=[r for r in corrected if r[col]==label]
                print(label,*[round(x,5) for x in errors(part)])


if __name__=='__main__':
    report(decode(Path(sys.argv[1]).read_text(encoding='utf-8-sig')))
