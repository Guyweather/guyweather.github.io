"""Diagnostic missingness by chronological split; not issuance proof."""
import pandas as pd
import numpy as np

def split_missingness(d):
    t=pd.to_datetime(d['time'],utc=True,errors='coerce')
    edges=pd.to_datetime(['2024-01-01','2026-01-01','2026-06-01','2026-11-26'],utc=True)
    split=pd.cut(t,edges,right=False,labels=['train','validation','test'])
    if split.isna().any():
        raise ValueError('Invalid or out-of-window timestamp')
    if d[['location','lead']].isna().any().any() or d.assign(time=t).duplicated(['location','lead','time']).any():
        raise ValueError('Missing or duplicate forecast key')
    x=d[['location','lead']].copy(); x['split']=split; x['month']=t.dt.strftime('%Y-%m')
    x['rows']=1
    for c in ['f0','f1','f2','f3']:
        x[c+'_missing']=(~np.isfinite(pd.to_numeric(d[c],errors='coerce'))).astype(int)
    return x.groupby(['location','lead','split','month'],observed=True).sum(numeric_only=True).reset_index()
