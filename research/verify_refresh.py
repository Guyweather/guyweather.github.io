"""Independent replay with Python standard library. No model evaluation imports."""
import base64, gzip, hashlib, json, math, sys
from datetime import datetime,timedelta
from pathlib import Path

def digest(b):
    return hashlib.sha256(b).hexdigest()

def require(ok):
    if not ok:
        raise ValueError("Invalid refresh evidence")

def archive(path):
    entries={}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if ' CLOCK_FILE ' in line:
            _,tag,key,pin,n=line.split()
            require(key not in entries)
            entries[key]=[pin,int(n),'']
        if ' CLOCK_PART ' in line:
            _,tag,key,k,value=line.split()
            require(int(k)==len(entries[key][2]))
            entries[key][2]+=value
    files={}
    for key,(pin,n,code) in entries.items():
        require(n==len(code))
        raw=gzip.decompress(base64.b64decode(code,validate=True))
        require(digest(raw)==pin)
        files[key]=json.loads(raw)
    return files

def audit(log,record,pilot):
    files=archive(log)
    saved=files['withheld-ridge.json']
    require(record.name==saved['registry'] and record.stem.split('-')[-1]==digest(record.read_bytes()))
    pack=json.loads(record.read_bytes())
    require(digest(pack['coefficients'].encode())==pack['pin']==saved['recovery']['sha256'])
    model=json.loads(pack['coefficients'])
    require(model['publication_allowed'] is False and saved['publication_allowed'] is False)
    sources=json.loads(gzip.decompress(base64.b64decode(pack['weather'],validate=True)))
    require(len(sources)==9 and {k:digest(s.encode()) for k,s in sources.items()}==model['sources'])
    newer=max(model['versions'])
    fit=model['versions'][newer]
    t=datetime.fromisoformat(saved['issue'])
    stem=t.strftime('%Y%m%dT%HZ')
    response=files[stem+'.json']
    require(digest(response['body'].encode())==response['sha256'])
    receipt,=[v for k,v in files.items() if k.startswith('cycle-') and not k.endswith('start.json')]
    require(receipt['response_sha256']==saved['raw_sha256'])
    require(receipt['publication_allowed'] is False and receipt['issue']==saved['issue'])
    require(t+timedelta(hours=6)<=datetime.fromisoformat(response['received'])<=datetime.fromisoformat(saved['completed'])<t+timedelta(hours=12))
    roster=json.loads(pilot.read_bytes())
    outputs={(site,lead):values for site,lead,*values in saved['outputs']}
    require(len(outputs)==len(saved['outputs'])==294)
    largest=0.
    for site,r in zip(sorted(roster),json.loads(response['body']),strict=True):
        lat,lon=roster[site]
        require(abs(r['latitude']-lat)<=.10 and abs(r['longitude']-lon)<=.10)
        h=r['hourly']
        for lead in range(24,169,3):
            valid=t+timedelta(hours=lead)
            require(h['time'][lead]==valid.strftime('%Y-%m-%dT%H:%M'))
            angle=math.pi*valid.hour/12
            x=[h[k][lead] for k in ('temperature_2m','precipitation','relative_humidity_2m','wind_speed_10m')]
            x.extend([lead//24,lat,lon,math.sin(angle),math.cos(angle)])
            for j,k in enumerate((0,2,3)):
                est=math.fsum([x[k],fit['offset'][j]]+[(x[i]-fit['mean'][i])*fit['coef'][i][j]/fit['scale'][i] for i in range(9)])
                err=abs(est-outputs[site,lead][j])
                require(err<1e-10)
                largest=max(largest,err)
    return dict(issue=saved['issue'],version=newer,rows=len(outputs),values=3*len(outputs),
                max_abs_difference=largest,publication_allowed=False)

if __name__=='__main__':
    print(json.dumps(audit(*(Path(p) for p in sys.argv[1:]))))
