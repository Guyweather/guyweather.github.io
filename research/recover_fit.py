"""Recover inert coefficients from a trusted run. No pickle or live activation."""
from datetime import date,timedelta
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

TARGETS=['temperature_2m','relative_humidity_2m','wind_speed_10m']
FIELDS=['temperature_2m','precipitation','relative_humidity_2m','wind_speed_10m',
        'lead_days','lat','lon','sin_hour','cos_hour']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(payload,pin):
    if digest(payload)!=pin:
        raise ValueError('Wrong digest')
    obj=json.loads(payload)
    if (obj['publication_allowed'] is not False or obj['issuance_verified'] is not False
        or obj['schema']!=1 or obj['algorithm']!='ridge_residual_alpha1'
        or obj['targets']!=TARGETS or obj['features']!=FIELDS):
        raise ValueError('Unsupported model contract')
    prev,current=sorted(obj['versions'])
    last=date.fromisoformat(current)
    sources={'era5.json'}|{(last-timedelta(days=i)).strftime('%Y%m%dT00Z.json') for i in range(8)}
    if (last-date.fromisoformat(prev)!=timedelta(days=1) or set(obj['sources'])!=sources
        or not all(re.fullmatch('[0-9a-f]{64}',v) for v in obj['sources'].values())):
        raise ValueError('Source coverage')
    def vector(x,n):
        if len(x)!=n or not all(type(v) in (float,int) and math.isfinite(v) for v in x):
            raise ValueError('Invalid coefficient')
    for model in obj['versions'].values():
        if model['n']!=2058 or len(model['coef'])!=9:
            raise ValueError('Incomplete fit')
        vector(model['offset'],3)
        vector(model['mean'],9)
        vector(model['scale'],9)
        if min(model['scale'])<=0:
            raise ValueError('Bad scale')
        for row in model['coef']:
            vector(row,3)
    return obj


def predict(model,x):
    z=[(v-a)/b for v,a,b in zip(x,model['mean'],model['scale'],strict=True)]
    out=[x[k]+model['offset'][j]+sum(z[i]*row[j] for i,row in enumerate(model['coef']))
         for j,k in enumerate((0,2,3))]
    if not all(math.isfinite(v) for v in out):
        raise ValueError('Bad inference')
    return out


def recover(payload,pin):
    models=check(payload,pin)['versions']
    old,new=sorted(models)
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        active=root/'active'
        active.write_text('raw-gfs')
        # Only a separate research pointer changes, never the active file.
        trial=root/'trial'
        bundle=root/'bundle'
        bundle.write_bytes(payload)
        def move(key):
            verified=check(bundle.read_bytes(),pin)['versions'][key]
            prediction=predict(verified,[27,0,70,8,1,3.4,-59.8,0,1])
            pending=root/'pending'
            pending.write_text(key)
            pending.replace(trial)
            return prediction
        before=move(old)
        move(new)
        if move(old)!=before or trial.read_text()!=old:
            raise ValueError('Rollback failed')
        bundle.write_bytes(payload[:-1])
        try:
            move(new)
        except ValueError as e:
            if str(e)!='Wrong digest':
                raise
        else:
            raise ValueError('Corruption accepted')
        if trial.read_text()!=old or active.read_text()!='raw-gfs':
            raise ValueError('Pointer changed')
    return dict(restored=[old,new],rejected_corruption=True,rolled_back=old,
                simulated_active='raw-gfs',publication_allowed=False,sha256=pin)


def extract(log):
    def field(tag):
        value,=re.findall(r'(?m)^(?:[0-9T:.Z-]+ )?'+tag+r' ([^\r\n]+)',log)
        return value
    return field('RESEARCH_BUNDLE').encode(),field('RESEARCH_DIGEST')


if __name__=='__main__':
    data=Path(sys.argv[1]).read_bytes()
    args=(data,sys.argv[2]) if len(sys.argv)==3 else extract(data.decode('utf-8-sig'))
    print(json.dumps(recover(*args)))
