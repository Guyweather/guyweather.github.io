"""Research-only temperature/RH corrections. No operational issuance or approval."""
import base64, gzip, hashlib, json, sys, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from ai_promotion import LOCATIONS, candidate_skill
from earlier_check import decode, check

PIN='e27c85e99192d3170a5c4f1b1b0b7c1fb96a9154bf20eacf1f402f8c3ca5d723'
V=['temperature_2m','relative_humidity_2m']
F=['f0','f2']
EDGES=pd.to_datetime(['2024-01-01','2026-01-01','2026-06-01','2026-11-26'],utc=True)


def physical(x):
    return (np.isfinite(x).all(axis=1) & (x[:,0]>-80) & (x[:,0]<65)
            & (x[:,1]>=0) & (x[:,1]<=100))


def fit(x,y,h):
    if not physical(x).all() or not physical(y).all():
        raise ValueError('Nonphysical fit')
    params=[]
    for hour in range(24):
        select=h==hour
        if select.sum()<168:
            raise ValueError('Insufficient hourly history')
        a=x[select]
        mean=a.mean(axis=0)
        scale=np.maximum(a.std(axis=0),[.5,2.])
        design=np.column_stack((np.ones(len(a)),(a-mean)/scale))
        # Fixed ridge penalty equivalent to 24 standardized observations.
        weights=np.linalg.solve(design.T@design+24*np.eye(3),design.T@(y[select]-a))
        params.append(np.vstack([mean,scale,weights]))
    return np.array(params)


def predict(model,x,h):
    if not physical(x).all() or not np.isin(h,np.arange(24)).all():
        raise ValueError('Bad predictor')
    p=model[h]
    if not np.isfinite(p).all() or (p[:,1]<=0).any():
        raise ValueError('Bad model')
    z=(x-p[:,0])/p[:,1]
    y=x+p[:,2]+z[:,0,None]*p[:,3]+z[:,1,None]*p[:,4]
    bad=(~np.isfinite(y)) | (np.abs(z)>4).any(axis=1)[:,None]
    bad[:,0]|=(y[:,0]<=-80)|(y[:,0]>=65)
    bad[:,1]|=(y[:,1]<0)|(y[:,1]>100)
    return np.where(bad,x,y),bad


def select(obs,raw,est):
    # Validation only. Require MAE improvement overall and in each calendar month.
    e=np.abs(obs-est)-np.abs(obs-raw)
    return bool(e.mean()<0 and (e.groupby(e.index.month).mean()<0).all())


def evaluate(df):
    df=df.copy()
    df['time']=pd.to_datetime(df.time,utc=True,errors='raise')
    expected=pd.date_range(EDGES[0],EDGES[-1],freq='h',inclusive='left')
    if set(df.location)!=LOCATIONS or set(df.lead)!=set(range(1,8)):
        raise ValueError('Scope')
    records=[]
    models={}
    for (site,lead),g in df.groupby(['location','lead']):
        g=g.set_index('time').sort_index()
        if not g.index.equals(expected):
            raise ValueError('Coverage')
        if lead not in (2,3,4):
            continue
        missing=g[F].isna()
        if (missing.any(axis=1)&~missing.all(axis=1)).any() or missing.loc['2024-02-01':].any().any():
            raise ValueError('Unexpected gap')
        g=g.dropna(subset=F)
        t=g.index
        x=g[F].to_numpy(float)
        y=g[V].to_numpy(float)
        h=t.hour.to_numpy()
        train=t<EDGES[1]
        val=(t>=EDGES[1])&(t<EDGES[2])
        test=t>=EDGES[2]
        model=fit(x[train],y[train],h[train])
        if not physical(y).all():
            raise ValueError('Bad reference')
        est,bad=predict(model,x,h)
        enabled=[]
        for j,name in enumerate(V):
            take=select(*(pd.Series(a[val,j],index=t[val]) for a in (y,x,est)))
            enabled.append(take)
            pred=est[:,j] if take else x[:,j]
            def pairs(mask):
                return list(zip(t[mask],y[mask,j],x[mask,j],pred[mask]))
            gate=candidate_skill(site,name,int(lead),'ridge',pairs(val),pairs(test))
            records.append(dict(site=site,lead=int(lead),variable=name,selected=take,
                numerical_gate=bool(gate),n=int(test.sum()),fallback=int(bad[test,j].sum()),
                val_raw=float(abs(y[val,j]-x[val,j]).mean()),
                val_est=float(abs(y[val,j]-est[val,j]).mean()),
                raw=float(abs(y[test,j]-x[test,j]).mean()),
                candidate=float(abs(y[test,j]-pred[test]).mean())))
        models[f'{site}/{lead}']=dict(weights=model.tolist(),selected=enabled)
    if len(records)!=36:
        raise ValueError('Missing stratum')
    return records,models


def stress(rows,models):
    check(rows)
    out=[]
    for i in range(0,len(rows),4):
        batch={r['variable']:r for r in rows[i:i+4]}
        a,b=[batch[v] for v in V]
        if any(a[k]!=b[k] for k in ['origin','valid','site','nominal_day']):
            raise ValueError('Bad pairing')
        if a['nominal_day']==1:
            continue
        m=models[f"{a['site']}/{a['nominal_day']}"]
        x=np.array([[a['raw'],b['raw']]],float)
        h=np.array([pd.Timestamp(a['valid']).hour])
        p,_=predict(np.array(m['weights']),x,h)
        for j,r in enumerate([a,b]):
            q=p[0,j] if m['selected'][j] else x[0,j]
            out.append(dict(site=a['site'],lead=a['nominal_day'],variable=V[j],
                raw=abs(r['raw']-r['era5']),lstm=abs(r['value']-r['era5']),
                candidate=abs(q-r['era5'])))
    return out


def main(path):
    with open(path,'rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=PIN:
            raise ValueError('Pin')
        with zipfile.ZipFile(f) as z:
            df=pd.read_parquet(z.open('paired.parquet'),columns=['time','location','lead']+V+F)
    results,models=evaluate(df)
    extra=stress(decode(Path('earlier.log').read_text()),models)
    for name,rows in [('HISTORY',results),('STRESS',extra)]:
        d=pd.DataFrame(rows)
        for variable,g in d.groupby('variable'):
            print('METRIC',name,variable,len(g),g.mean(numeric_only=True).to_dict())
    data=json.dumps(dict(results=results,models=models,stress=extra,publication_allowed=False),
                    allow_nan=False,separators=(',',':')).encode()
    s=base64.b64encode(gzip.compress(data,mtime=0)).decode()
    print('RESIDUAL_FILE',hashlib.sha256(data).hexdigest(),len(s))
    for i in range(0,len(s),768):
        print('RESIDUAL_PART',i,s[i:i+768])


if __name__=='__main__':
    main(sys.argv[1])
