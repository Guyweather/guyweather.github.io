"""Independent diagnostic audit of saved all-model predictions, including raw LSTM fallback; never promotes."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
V=['temperature_2m','precipitation','relative_humidity_2m','wind_speed_10m']
M=['ridge','random_forest','xgboost','lightgbm','mlp','lstm']
L={'Aishalton','Annai','Karasabai','Lethem','Rupunau','Surama'}
def metrics(g,m,rain):
    y,b,p=(g[c].to_numpy(float) for c in ['observed','raw_gfs',m])
    mask=np.isfinite(y)&np.isfinite(b)&np.isfinite(p)
    y,b,p=y[mask],b[mask],p[mask]
    if not len(y): raise ValueError('empty common sample')
    e=p-y; z=b-y
    out=dict(n=len(y),mae=np.abs(e).mean(),rmse=np.sqrt(np.mean(e**2)),bias=e.mean(),raw_mae=np.abs(z).mean(),raw_rmse=np.sqrt(np.mean(z**2)))
    # Paired daily block bootstrap, diagnostic only; preserves within-day dependence.
    day=pd.to_datetime(g.time[mask],utc=True).dt.floor('D')
    a=pd.DataFrame({'day':day.to_numpy(),'delta':np.abs(e)-np.abs(z)}).groupby('day').delta.agg(['sum','count'])
    rng=np.random.default_rng(42)
    idx=rng.integers(0,len(a),size=(1000,len(a)))
    q=np.quantile(a['sum'].to_numpy()[idx].sum(1)/a['count'].to_numpy()[idx].sum(1),[.025,.975])
    out.update(delta_mae_lo=q[0],delta_mae_hi=q[1])
    if rain:
        for label,x in [('ai',p),('raw',b)]:
            wet=y>=0.1; pred=x>=0.1
            h=int((wet&pred).sum()); f=int((~wet&pred).sum()); miss=int((wet&~pred).sum())
            out.update({label+'_hits':h,label+'_false_alarms':f,label+'_misses':miss,label+'_csi':h/(h+f+miss) if h+f+miss else None})
    return out
def main(src,dst):
    manifest=json.loads((src/'manifest.json').read_text())
    if manifest['source_run']!=47529963723 or manifest['promotion_allowed'] is not False: raise ValueError('unexpected provenance')
    rows=[]
    for v in V:
        f=src/(v+'.parquet')
        if hashlib.sha256(f.read_bytes()).hexdigest()!=manifest['variables'][v]['sha256']: raise ValueError('digest mismatch')
        d=pd.read_parquet(f); d.time=pd.to_datetime(d.time,utc=True)
        if len(d)!=331632 or d.duplicated(['location','lead','time']).any() or set(d.location)!=L or set(d.lead)!=set(range(1,8)) or set(d.variable)!={v}: raise ValueError('key coverage')
        if not d.time.between(pd.Timestamp('2026-01-01',tz='UTC'),pd.Timestamp('2026-11-25 23:00',tz='UTC')).all() or not (d.split==np.where(d.time<pd.Timestamp('2026-06-01',tz='UTC'),'validation','test')).all(): raise ValueError('split mismatch')
        if manifest['tabular_run']!=48004067864 or manifest['issuance_verified'] is not False: raise ValueError('unexpected LSTM provenance')
        if not pd.api.types.is_bool_dtype(d.lstm_used) or d.lstm_used.isna().any(): raise ValueError('invalid fallback flag')
        if not (d.loc[~d.lstm_used,'lstm']==d.loc[~d.lstm_used,'raw_gfs']).all(): raise ValueError('fallback differs from raw')
        if int(d.lstm_used.sum())!=manifest['variables'][v]['lstm_rows'] or int((~d.lstm_used).sum())!=manifest['variables'][v]['fallback_rows']: raise ValueError('fallback count mismatch')
        cols=['observed','raw_gfs']+M
        if not np.isfinite(d[cols].to_numpy()).all(): raise ValueError('nonfinite')
        if v!='temperature_2m' and (d[cols]<0).any().any(): raise ValueError('negative physical value')
        if v=='relative_humidity_2m' and (d[cols]>100).any().any(): raise ValueError('humidity bounds')
        for (loc,lead,split),g in d.groupby(['location','lead','split']):
            if len(g)!=(3624 if split=='validation' else 4272): raise ValueError('group count')
            for m in M: rows.append(dict(variable=v,location=loc,lead=lead,split=split,model=m,lstm_fallback_rows=int((~g.lstm_used).sum()),**metrics(g,m,v=='precipitation')))
    r=pd.DataFrame(rows)
    assert len(r)==2016
    dst.mkdir(parents=True,exist_ok=False)
    r.to_csv(dst/'metrics.csv',index=False)
    # Select on validation only; test is diagnostic, issuance unverified.
    keys=['variable','location','lead']
    va=r[r.split=='validation'].sort_values(['mae','model']).drop_duplicates(keys)
    te=r[r.split=='test'].merge(va[keys+['model']],on=keys+['model'])
    te=te.assign(promotion='blocked: issuance unverified')
    te.to_csv(dst/'selected_test.csv',index=False)
    print(te.groupby('variable').apply(lambda g: pd.Series({'groups':len(g),'mae_better':int((g.mae<g.raw_mae).sum()),'rmse_better':int((g.rmse<g.raw_rmse).sum())})).to_string())
    print('2016 diagnostic rows; 168 selected test groups; no promotion')
if __name__=='__main__': main(Path(sys.argv[1]),Path(sys.argv[2]))
