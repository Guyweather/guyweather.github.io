"""Read-only paired forecast audit; no model promotion."""
import pandas as pd
import numpy as np
LOC={'Aishalton','Annai','Karasabai','Lethem','Rupunau','Surama'}
V=['temperature_2m','precipitation','relative_humidity_2m','wind_speed_10m']
def audit(d):
    d=d.copy(); d['time']=pd.to_datetime(d.time,utc=True,errors='coerce')
    keys=['location','lead','time']; expected=pd.date_range('2024-01-01','2026-11-26',freq='h',inclusive='left',tz='UTC')
    result={'duplicate_rows':int(d.duplicated(keys,keep=False).sum()),'invalid_time':int(d.time.isna().sum()),'unexpected_locations':sorted(set(d.location.dropna())-LOC),'unexpected_leads':sorted(set(d.lead.dropna())-set(range(1,8))),'missing':d[keys+V+['f'+str(i) for i in range(4)]].isna().sum().to_dict(),'groups':[]}
    for loc in sorted(LOC):
        for lead in range(1,8):
            g=d[(d.location==loc)&(d.lead==lead)]; actual=pd.DatetimeIndex(g.time.dropna().unique()); row={'location':loc,'lead':lead,'missing_hours':len(expected.difference(actual)),'extra_hours':len(actual.difference(expected)),'metrics':{}}
            test=g[g.time>=pd.Timestamp('2026-06-01',tz='UTC')]
            for i,v in enumerate(V):
                a=pd.to_numeric(test[v],errors='coerce'); b=pd.to_numeric(test['f'+str(i)],errors='coerce'); ok=np.isfinite(a)&np.isfinite(b); e=(b-a)[ok]; row['metrics'][v]={'n':int(ok.sum()),'mae':float(abs(e).mean()) if len(e) else None,'rmse':float(np.sqrt((e**2).mean())) if len(e) else None}
            result['groups'].append(row)
    result['bounds']={}
    for i,v in enumerate(V):
        for c in (v,'f'+str(i)):
            a=pd.to_numeric(d[c],errors='coerce'); lo,hi=[(-90,60),(0,np.inf),(0,100),(0,np.inf)][i]; result['bounds'][c]=int(((a<lo)|(a>hi)|np.isinf(a)).sum())
    return result
if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser();p.add_argument('path');a=p.parse_args();d=pd.read_parquet(a.path) if a.path.endswith('.parquet') else pd.read_csv(a.path);print(json.dumps(audit(d),indent=2,allow_nan=False))
