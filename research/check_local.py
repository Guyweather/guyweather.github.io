"""Arithmetic replay of the retained historical stress comparison."""
from earlier_check import decode,check
from datetime import datetime
from pathlib import Path
from statistics import fmean
import base64,gzip,hashlib,json,math


def load(path):
    b=''
    pin=None
    for line in path.read_text().splitlines():
        if 'Z RESIDUAL_FILE ' in line:
            if pin is not None:
                raise ValueError('Duplicate pin')
            _,_,pin,n=line.split()
            if pin!='0b29d451175c3130dae2977c7e82063fab82ef59f95509644c0801a35d81c582':
                raise ValueError('Unexpected historical run')
        if 'Z RESIDUAL_PART ' in line:
            _,_,offset,chunk=line.split()
            if int(offset)!=len(b):
                raise ValueError('Offset')
            b+=chunk
    data=gzip.decompress(base64.b64decode(b,validate=True))
    if len(b)!=int(n) or hashlib.sha256(data).hexdigest()!=pin:
        raise ValueError('Pin')
    return json.loads(data)


def audit(data,rows):
    check(rows)
    if data['publication_allowed'] is not False or len(data['results'])!=36:
        raise ValueError('Scope')
    keys=['temperature_2m','relative_humidity_2m']
    pairs={}
    for r in rows:
        pairs.setdefault(tuple(r[k] for k in ['origin','site','valid','nominal_day']),{})[r['variable']]=r
    saved=iter(data['stress'])
    count=0
    for (_,site,valid,lead),part in pairs.items():
        if lead==1:
            continue
        m=data['models'][f'{site}/{lead}']
        mean,scale,offset,w0,w1=m['weights'][datetime.fromisoformat(valid).hour]
        z=[(part[k]['raw']-a)/b for k,a,b in zip(keys,mean,scale,strict=True)]
        for j,k in enumerate(keys):
            r=part[k]
            y=r['raw']+offset[j]+z[0]*w0[j]+z[1]*w1[j]
            if not m['selected'][j] or max(map(abs,z))>4 or not (-80<y<65 if j==0 else 0<=y<=100):
                y=r['raw']
            s=next(saved)
            if (s['site'],s['lead'],s['variable'])!=(site,lead,k):
                raise ValueError('Alignment')
            for label,value in [('raw',r['raw']),('lstm',r['value']),('candidate',y)]:
                if not math.isclose(abs(r['era5']-value),s[label],abs_tol=1e-10,rel_tol=0):
                    raise ValueError('Error mismatch')
            count+=1
    if count!=432 or next(saved,None) is not None:
        raise ValueError('Coverage')
    print('Verified',count)
    for k in keys:
        for table in ('results','stress'):
            sub=[r for r in data[table] if r['variable']==k]
            for lead in [None,2,3,4]:
                group=[r for r in sub if not lead or r['lead']==lead]
                metrics=['raw','candidate']+(['lstm'] if table=='stress' else ['numerical_gate','selected'])
                print(k,table,lead,len(group),*[round(fmean(r[key] for r in group),5) for key in metrics])


if __name__=='__main__':
    audit(load(Path('local.log')),decode(Path('earlier.log').read_text()))
