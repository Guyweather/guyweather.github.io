"""Predefined historical diagnostic only, no training or selection."""
from datetime import datetime, timezone, timedelta
import base64, gzip, hashlib, json, math, time, csv
from statistics import mean
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError, URLError
from single_collect import url, NAMES, SITES
from check_local import load

PIN='f3dbcb94320cd39897510fc89d036f6ef2b517a16298d20e944c0c76e7030fc2'
V=['temperature_2m','relative_humidity_2m']
H=timedelta(hours=1)
START=datetime(2026,11,28,tzinfo=timezone.utc)


def grid(body, start, count, tol):
    out={}
    expected=[(start+k*H).strftime('%Y-%m-%dT%H:%M') for k in range(count)]
    for i,(site,item) in enumerate(zip(NAMES,json.loads(body),strict=True)):
        h=item['hourly']
        if (item.get('location_id',0)!=i or item['timezone']!='GMT' or item['utc_offset_seconds']!=0
            or abs(item['latitude']-SITES[site]['lat'])>tol or abs(item['longitude']-SITES[site]['lon'])>tol
            or [item['hourly_units'][v] for v in V]!=['°C','%'] or h['time']!=expected):
            raise ValueError('source alignment')
        for t,a,b in zip(expected,h[V[0]],h[V[1]],strict=True):
            if not all(type(x) in (int,float) for x in (a,b)) or not (-80<a<65 and 0<=b<=100):
                raise ValueError('invalid input')
            out[site,t]=[a,b]
    return out


def estimates(m, hour, x):
    centre,scale,offset,w0,w1=m['weights'][hour]
    z=[(x[j]-centre[j])/scale[j] for j in range(2)]
    y=[x[j]+offset[j]+z[0]*w0[j]+z[1]*w1[j] for j in range(2)]
    good=[-80<y[0]<65,0<=y[1]<=100]
    return [y[j] if m['selected'][j] and max(map(abs,z))<=4 and good[j] else x[j] for j in range(2)]


def compare(day, raw, truth, models, hours=range(12,24)):
    rows=[]
    for site in NAMES:
        for lead in (2,3,4):
            for h in hours:
                valid=(day+H*(24*lead+h)).strftime('%Y-%m-%dT%H:%M')
                k=(site,valid)
                forecasts=[estimates(models[f'{site}/{lead}'],h,a[k]) for a in raw]
                for j,v in enumerate(V):
                    ref=truth[k][j]
                    metrics=[abs(a[j]-ref) for a in [raw[0][k],forecasts[0],raw[1][k],forecasts[1]]]
                    rows.append([day.date(),site,valid,lead,h,v,*metrics])
    return rows


def main():
    registry=Path('registry.json').read_bytes()
    if hashlib.sha256(registry).hexdigest()!=PIN:
        raise ValueError('retained source changed')
    data=json.loads(gzip.decompress(base64.b64decode(json.loads(registry)['weather'])))
    models=load(Path('local.log'))['models']
    ref=grid(json.loads(data['era5.json'])['body'],START+24*H,336,.26)
    folder=Path('paired')
    folder.mkdir(exist_ok=True)
    rows=[]
    for i in range(8):
        day=START+24*i*H
        src=json.loads(data[day.strftime('%Y%m%dT00Z.json')])
        if src['url']!=url(day):
            raise ValueError('00 UTC origin')
        a=grid(src['body'],day,240,.10)
        issue=day+12*H
        target=folder/issue.strftime('%Y%m%dT12Z.json')
        if not target.exists():
            time.sleep(1)
            try:
                with urlopen(url(issue),timeout=40) as r:
                    if r.status!=200 or r.url!=url(issue):
                        raise ValueError('12 UTC origin')
                    raw=r.read()
            except (HTTPError,URLError,TimeoutError) as err:
                print('MISSING',day.date(),str(err)[:90])
                continue
            target.write_bytes(raw)
        body=target.read_bytes()
        try:
            b=grid(body,issue,240,.10)
        except (ValueError,TypeError,KeyError) as err:
            print('MISSING',day.date(),str(err)[:90])
            continue
        subset=compare(day,[a,b],ref,models)
        if len(subset)!=432:
            raise ValueError('incomplete day')
        print('PAIRED',day.date(),hashlib.sha256(body).hexdigest(),len(subset))
        rows.extend(subset)
    if not rows:
        raise ValueError('no complete counterpart')
    with (folder/'pairs.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['origin_date','site','valid','day','hour','variable','raw00','ai00','raw12','ai12'])
        w.writerows(rows)
    for v in V:
        for label,keep in [('all',lambda r:True),('12-17',lambda r:r[4]<18),('18-23',lambda r:r[4]>=18)]:
            z=[r for r in rows if r[5]==v and keep(r)]
            print('DIAGNOSTIC',v,label,len(z),len({(r[1],r[2]) for r in z}),*[round(mean(r[j] for r in z),5) for j in (6,7,8,9)])
        for day in sorted({r[0] for r in rows}):
            z=[r for r in rows if r[5]==v and r[0]==day]
            print('BY_DATE',v,day,*[round(mean(r[j] for r in z),5) for j in (6,7,8,9)])
    print('Historical diagnostics only. Same target, different lead hours. No release.')


if __name__=='__main__':
    main()
