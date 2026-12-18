"""Read-only audit of original retained training ZIP; no model deserialization."""
import hashlib, io, sys, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from split_audit import split_missingness

p=Path(sys.argv[1])
assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='e27c85e99192d3170a5c4f1b1b0b7c1fb96a9154bf20eacf1f402f8c3ca5d723'
with zipfile.ZipFile(p) as z:
    d=pd.read_parquet(io.BytesIO(z.read('paired.parquet')),engine='pyarrow')
assert len(d)==1068480
m=split_missingness(d)
t=pd.to_datetime(d.time,utc=True)
edges=pd.to_datetime(['2024-01-01','2026-01-01','2026-06-01','2026-11-26'],utc=True)
x=d[['location','lead']].copy()
x['time']=t
x['split']=pd.cut(t,edges,right=False,labels=['train','validation','test'])
bad=~np.isfinite(d[['f0','f1','f2','f3']].apply(pd.to_numeric,errors='coerce'))
x['all_missing']=bad.all(axis=1)
x['partial_missing']=bad.any(axis=1)&~bad.all(axis=1)
assert set(x.location)=={'Aishalton','Annai','Karasabai','Lethem','Rupunau','Surama'}
assert set(x.lead)==set(range(1,8))
assert not x.duplicated(['location','lead','time']).any()
expected=pd.date_range(edges[0],edges[-1],freq='h',inclusive='left')
for key,g in x.groupby(['location','lead']):
    assert pd.DatetimeIndex(g.time.sort_values()).equals(expected), key
assert x.all_missing.sum()==21672
assert x.partial_missing.sum()==0
assert (t[x.all_missing].dt.strftime('%Y-%m')=='2024-01').all()
assert (m[['f0_missing','f1_missing','f2_missing','f3_missing']].sum()==21672).all()
print(m.to_csv(index=False))
print(x.groupby(['location','lead','split'],observed=True).agg(rows=('time','size'),all_missing=('all_missing','sum'),partial_missing=('partial_missing','sum')).to_csv())
print('PASS: coverage and joint missingness; not issuance proof')
