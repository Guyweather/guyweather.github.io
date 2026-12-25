"""Development only. Nominal historical leads cannot demonstrate issuance or live skill."""
from pathlib import Path
import sys, time, json
import numpy as np
import pandas as pd

SITES = sorted(json.loads(Path(__file__).with_name('pilot.json').read_text()))
TARGETS = [('temperature_2m','f0',-80,65),('relative_humidity_2m','f2',0,100)]
METHODS = ['raw','corrected','selection','sequential','integrated']


def check(ok):
    if not ok:
        raise ValueError('invalid trial input')


def fit(x,y):
    check(len(x)>1000 and np.isfinite(x).all() and np.isfinite(y).all())
    m,s = x.mean(0),x.std(0)
    s[s==0] = 1
    z = (x-m)/s
    return m,s,y.mean(),np.linalg.solve(z.T@z+10*np.eye(z.shape[1]),z.T@(y-y.mean()))


def predict(model,x):
    m,s,b,w = model
    return b+((x-m)/s)@w


def choose(raw,delta,gain,weight,margin,eligible):
    raw,delta,gain,weight,eligible = map(np.asarray,(raw,delta,gain,weight,eligible))
    # A column vector can silently broadcast to an entire site-by-site matrix.
    check(raw.ndim==1 and raw.size>0 and all(a.shape==raw.shape for a in (delta,gain,weight,eligible)))
    check(eligible.dtype.kind=='b' and all(a.dtype.kind in 'iuf' for a in (raw,delta,gain,weight)))
    check(np.isfinite(raw).all() and np.isscalar(margin) and np.isfinite(margin) and margin>=0)
    valid = eligible & np.isfinite(delta) & np.isfinite(gain) & np.isfinite(weight)
    raw,delta,gain,weight = (a.astype(float,copy=False) for a in (raw,delta,gain,weight))
    with np.errstate(over='ignore',invalid='ignore'):
        valid &= np.isfinite(raw+delta)
    yes = valid & (gain>margin)
    a = np.where(valid,np.clip(weight,0,1),0.)
    d = np.where(valid,delta,0.)
    return np.column_stack([raw,raw+d,raw+d*yes,raw+d*a*yes,raw+d*a])


def masks(t,start,end):
    # Purge more than the nominal lead and typical reference lag.
    return t < start-pd.Timedelta(days=14), (t>=start)&(t<end)


def experiment(d):
    t = pd.DatetimeIndex(pd.to_datetime(d.time,utc=True))
    check(t.min()>=pd.Timestamp('2024-02-01',tz='UTC') and t.max()<pd.Timestamp('2026-06-01',tz='UTC'))
    check(not d.assign(time=t).duplicated(['location','lead','time']).any())
    check(set(d.location)==set(SITES) and set(d.lead)=={2,3,4})
    check(len(d)==(pd.Timestamp('2026-06-01')-pd.Timestamp('2024-02-01')).days*24*18)
    check((t==t.floor('h')).all())
    h = np.asarray(t.hour)*np.pi/12
    yr = np.asarray(t.dayofyear)*2*np.pi/365.25
    x = np.column_stack([d.f0,d.f1,d.f2,d.f3,d.lead,np.sin(h),np.cos(h),np.sin(yr),np.cos(yr),
                         *[d.location==s for s in SITES]]).astype(float)
    check(np.isfinite(x).all() and (x[:,1]>=0).all() and (x[:,3]>=0).all())
    cut = pd.date_range('2024-07-01','2026-01-01',freq='3MS',tz='UTC')
    result=[]
    for var,col,low,high in TARGETS:
        raw,y = d[col].to_numpy(float),d[var].to_numpy(float)
        for v in (raw,y):
            check(np.isfinite(v).all() and (v>=low).all() and (v<=high).all())
        delta = np.full(len(d),np.nan)
        for start,end in zip(cut,list(cut[1:])+[pd.Timestamp('2026-06-01',tz='UTC')]):
            past,now = masks(t,start,end)
            baseline = fit(x[past],y[past]-raw[past])
            delta[now] = np.clip(raw[now]+predict(baseline,x[now]),low,high)-raw[now]
        train = (t>=cut[0]) & (t<cut[-1]-pd.Timedelta(days=14))
        val = t>=cut[-1]
        e = y-raw
        features = np.column_stack([x,delta,abs(delta),delta**2,delta*x[:,0],delta*x[:,2]])
        benefit = abs(e)-abs(e-delta)
        gate = fit(features[train],benefit[train])
        # Fit bounded partial correction by estimating residual conditional on the proposal.
        residual = fit(features[train],e[train])
        started=time.perf_counter()
        gain = predict(gate,features[val])
        r = predict(residual,features[val])
        step = delta[val]
        alpha = np.divide(r,step,out=np.zeros_like(r),where=abs(step)>1e-6)
        # Fixed conservative deadband, not a calibrated confidence statement.
        margin = .05*np.mean(abs(e[train]))
        pred = choose(raw[val],step,gain,alpha,margin,np.ones(len(step),bool))
        print(var,'validation rows',len(step),'gate+blend seconds',time.perf_counter()-started,
              'selected fraction',float((gain>margin).mean()),'margin',margin,flush=True)
        check(np.isfinite(pred).all() and (pred>=low-1e-9).all() and (pred<=high+1e-9).all())
        diff = pred-y[val,None]
        keys = d.loc[val,['location','lead']].reset_index(drop=True)
        from adaptive_uncertainty import contrast
        contrast(t[val],keys,diff,var)
        keys['month'] = t[val].month
        for group,idx in [(('all',0,0),np.arange(len(diff))),*keys.groupby(['location','lead','month'],observed=True).indices.items()]:
            z=diff[idx]
            for i,method in enumerate(METHODS):
                result.append(dict(site=group[0],lead=group[1],month=group[2],variable=var,method=method,
                    n=len(z),mae=np.mean(abs(z[:,i])),rmse=np.sqrt(np.mean(z[:,i]**2)),bias=np.mean(z[:,i]),
                    issuance_verified=False,publication_allowed=False))
    return pd.DataFrame(result)


if __name__=='__main__':
    started=time.perf_counter()
    d=pd.read_parquet(sys.argv[1],columns=['time','location','lead','f0','f1','f2','f3',*[v[0] for v in TARGETS]])
    t=pd.to_datetime(d.time,utc=True)
    result=experiment(d.loc[(t>='2024-02-01')&(t<'2026-06-01')&d.lead.isin([2,3,4])].copy())
    print(result[result.site=='all'].to_string(index=False))
    print('seconds',time.perf_counter()-started,'nominal leads only, no approval')
    result.to_csv('adaptive_validation.csv',index=False)

