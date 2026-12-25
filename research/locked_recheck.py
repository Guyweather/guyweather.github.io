"""Standalone replay of the first locked issue. No project model or scorer imports."""
import base64,csv,gzip,hashlib,io,json,sys
from datetime import datetime,timedelta,UTC
from decimal import Decimal as D
from pathlib import Path
from urllib.parse import urlencode

PINS={'era5.json':'2cb91c40bdd360dbbdc094f3db5ce0c6b7b2daad7795cd7a3b829cc041a4e047',
      'source.txt':'e28ef4e2449cf8418a4ec2cb9453fe41036a3e1a920660f636b948b64a7468ee',
      'diagnostic.csv':'57576006bcc7acbfef88e255224277eb9055667f3c20f82f706945966bbe5ef6',
      'paired_detail.csv':'a2d949e2208d6095ee92f9af1abc43bf63c91b43fae243d2b36c441c12e58fbd'}
LOCK='23d7309941bdc005cb18f3b0223088e4fac67e06e45bb5f8431d6f4c24ad8a48'
UNITS=dict(temperature_2m='°C',precipitation='mm',relative_humidity_2m='%',wind_speed_10m='km/h')
SITES=json.loads(Path(__file__).with_name('pilot.json').read_text())
START=datetime(2026,12,15,tzinfo=UTC)


def require(x):
    if not x:
        raise ValueError('Inconsistent locked evidence')


def decode(log):
    blobs={}
    for line in log.splitlines():
        tag=line.partition(' ')[2]
        if tag.startswith('REFERENCE_FILE '):
            _,k,h,n=tag.split()
            require(k not in blobs and h==PINS[k] and 0<int(n)<100000)
            blobs[k]=[int(n),'']
        elif tag.startswith('REFERENCE_PART '):
            _,k,i,part=tag.split()
            require(int(i)==len(blobs[k][1]))
            blobs[k][1]+=part
    require(blobs.keys()==PINS.keys())
    out={}
    for k,(n,s) in blobs.items():
        require(len(s)==n)
        raw=gzip.decompress(base64.b64decode(s,validate=True))
        require(hashlib.sha256(raw).hexdigest()==PINS[k])
        out[k]=raw.decode()
    return out


def match(files,locked):
    require(hashlib.sha256(locked).hexdigest()==LOCK)
    coords=lambda i: ','.join(str(SITES[n][i]) for n in sorted(SITES))
    url,stamp=files['source.txt'].splitlines()
    require(url=='https://archive-api.open-meteo.com/v1/archive?'+urlencode(dict(
        latitude=coords(0),longitude=coords(1),hourly=','.join(UNITS),wind_speed_unit='kmh',
        timezone='GMT',models='era5',start_date='2026-12-15',end_date='2026-12-18')))
    require(datetime.fromisoformat(stamp)>START+timedelta(days=4))
    obs={}
    hours=[START+timedelta(hours=i) for i in range(96)]
    sites=json.loads(files['era5.json'],parse_float=D)
    for i,(n,r) in enumerate(zip(sorted(SITES),sites,strict=True)):
        lat,lon=SITES[n]
        require(abs(float(r['latitude'])-lat)<=.26 and abs(float(r['longitude'])-lon)<=.26
                and r.get('location_id',0)==i and r['timezone']=='GMT' and r['utc_offset_seconds']==0
                and r['hourly_units']==dict(UNITS,time='iso8601')
                and r['hourly']['time']==[t.strftime('%Y-%m-%dT%H:%M') for t in hours])
        for v in UNITS:
            for t,y in zip(hours,r['hourly'][v],strict=True):
                require(type(y) in (D,int) and D(y).is_finite() and
                        (-80<y<65 if v=='temperature_2m' else y>=0) and
                        (v!='relative_humidity_2m' or y<=100))
                obs[n,t,v]=D(y)
    require(len(obs)==2304)
    expected={(s,t,v) for s in SITES for t in hours if 12<=t.hour<18 for v in UNITS}
    pairs=[]
    for r in json.loads(locked,parse_float=D):
        v,s,d=r['variable'],r['site'],r['nominal_day']
        t=datetime.fromisoformat(r['valid'])
        key=s,t,v
        expected.remove(key)
        require(d==t.day-14 and t.utcoffset()==timedelta(0))
        m=r['model']
        require(m==('mlp' if v=='wind_speed_10m' else 'raw' if v=='precipitation' or d==1 else 'lstm'))
        raw=D(r['raw'])
        candidate=D(r['value'])
        if m=='raw':
            require(candidate==raw)
        pairs.append((v,s,d,m,raw-obs[key],candidate-obs[key]))
    require(not expected)
    return pairs


def stats(rows):
    require(len(rows)>0)
    n=len(rows)
    out=dict(n=n,raw_count=sum(r[3]=='raw' for r in rows))
    for prefix,k in [('raw',4),('candidate',5)]:
        e=[r[k] for r in rows]
        out[prefix+'_mae']=sum(map(abs,e))/n
        out[prefix+'_bias']=sum(e)/n
        out[prefix+'_rmse']=(sum(x*x for x in e)/n).sqrt()
    out['gain']=out['raw_mae']-out['candidate_mae']
    return out


def verify(files,pairs):
    count=0
    for row in csv.DictReader(io.StringIO(files['paired_detail.csv'])):
        v,g,label=row['variable'],row['group'],row['label']
        subset=[r for r in pairs if r[0]==v and (row['scope']=='with_fallback' or r[3]!='raw')]
        if g!='overall':
            index=1 if g.endswith('site') else 2
            subset=[r for r in subset if (str(r[index])==label)!=g.startswith('omit_')]
        require(row['publication_allowed']=='False')
        for k,x in stats(subset).items():
            require(abs(D(row[k])-x)<D('1e-11'))
        count+=1
    n=0
    for row in csv.DictReader(io.StringIO(files['diagnostic.csv'])):
        subset=[r for r in pairs if (r[0],r[3],r[2])==(row['variable'],row['model'],int(row['nominal_day']))]
        st=stats(subset)
        require(len(subset)==int(row['n']) and abs(D(row['raw_mae'])-st['raw_mae'])<D('1e-11')
                and abs(D(row['mae'])-st['candidate_mae'])<D('1e-11'))
        n+=len(subset)
    require(n==len(pairs)==576)
    print('VERIFIED',len(pairs),'forecast entries',count,'detail rows')
    for v in UNITS:
        groups=[stats([r for r in pairs if r[:3]==(v,s,d)])['gain'] for s in sorted(SITES) for d in range(1,5)]
        omit=[stats([r for r in pairs if r[0]==v and r[2]!=d])['gain'] for d in range(1,5)]
        print('SENSITIVITY',v,'site-days better/tied/worse',sum(x>0 for x in groups),
              sum(x==0 for x in groups),sum(x<0 for x in groups),
              'omit-day gain range',float(min(omit)),float(max(omit)))
        if v=='wind_speed_10m':
            for i,s in enumerate(sorted(SITES)):
                print('WIND',s,[round(float(x),3) for x in groups[4*i:4*i+4]])


if __name__=='__main__':
    files=decode(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
    verify(files,match(files,Path(sys.argv[2]).read_bytes()))
