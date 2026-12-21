"""Paired development comparisons across complete UTC days. No promotion."""
import numpy as np
import pandas as pd


def contrast(t,keys,diff,var):
    daily = pd.DataFrame(np.abs(diff),index=t).groupby(t.normalize()).mean()
    if len(daily)!=151 or not np.isfinite(daily.values).all():
        raise ValueError('Expected complete January-May validation')
    errors = np.abs(diff)
    pairs = pd.DataFrame(errors).groupby([keys.location,keys.lead],observed=True).mean()
    if len(pairs)!=18:
        raise ValueError('Expected six sites and three leads')
    for length in (7,14):
        # Resample identical contiguous date blocks across all sites, leads and strategies.
        rng = np.random.default_rng(20261221)
        n = len(daily)
        starts = rng.integers(0,n-length+1,(2000,(n+length-1)//length))
        idx = (starts[:,:,None]+np.arange(length)).reshape(2000,-1)[:,:n]
        for a,b in [(1,0),(2,1),(3,1),(4,1)]:
            delta = daily.values[:,a]-daily.values[:,b]
            lo,hi = np.quantile(delta[idx].mean(1),[.025,.975])
            wins = (pairs[a]<pairs[b]).sum()
            print('PAIRED',var,length,a,b,round(delta.mean(),6),round(lo,6),round(hi,6),int(wins),flush=True)
