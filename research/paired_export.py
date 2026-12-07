"""Artifact-only tabular holdout export; not operational promotion evidence."""
import numpy as np
import pandas as pd

VARIABLES = ['temperature_2m','precipitation','relative_humidity_2m','wind_speed_10m']
FEATURES = ['f0','f1','f2','f3','lead','lat','lon','hs','hc','ds','dc']
LOCATIONS = {'Aishalton','Annai','Karasabai','Lethem','Rupunau','Surama'}
MODELS = ('ridge','random_forest','xgboost','lightgbm','mlp')

def export_pairs(data, variable, models):
    if variable not in VARIABLES or set(models) != set(MODELS):
        raise ValueError('Unexpected variable or model set')
    d = data.copy()
    t = pd.to_datetime(d.time, utc=True, errors='raise')
    if t.isna().any() or not d.location.isin(LOCATIONS).all() or not d.lead.isin(range(1,8)).all():
        raise ValueError('Invalid timestamp, location or lead')
    d['time'] = t
    if d.duplicated(['location','lead','time']).any():
        raise ValueError('Duplicate paired key')
    d = d[(t >= '2026-01-01') & (t < '2026-11-26')].copy()
    t = d.time.dt
    d['hs'] = np.sin(2*np.pi*t.hour/24)
    d['hc'] = np.cos(2*np.pi*t.hour/24)
    d['ds'] = np.sin(2*np.pi*t.dayofyear/365.25)
    d['dc'] = np.cos(2*np.pi*t.dayofyear/365.25)
    d = d.dropna(subset=FEATURES+[variable])
    x = d[FEATURES].to_numpy()
    if not len(x) or not np.isfinite(x).all() or not np.isfinite(d[variable]).all():
        raise ValueError('Empty or nonfinite paired data')
    j = VARIABLES.index(variable)
    out = d[['location','lead','time']].copy()
    out['split'] = np.where(d.time < '2026-06-01','validation','test')
    out['variable'] = variable
    out['observed'] = d[variable]
    out['raw_gfs'] = d['f'+str(j)]
    for name, model in models.items():
        p = np.asarray(model.predict(x), dtype=float)
        if p.shape != (len(x),) or not np.isfinite(p).all():
            raise ValueError('Invalid prediction: '+name)
        out[name] = np.clip(p,0,100) if j == 2 else np.maximum(p,0) if j in (1,3) else p
    return out
