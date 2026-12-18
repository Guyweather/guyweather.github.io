"""Withheld monthly training diagnostics. Never score on training data or promote."""
import base64
from datetime import datetime,timedelta,timezone
import gzip
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import warnings

import numpy as np
from registry_link import load,ROOT


def series(path):
    raw=path.read_bytes()
    obj,proof=load(path.name,raw)
    records=json.loads(gzip.decompress(base64.b64decode(json.loads(raw)['weather'])))
    dates=sorted(k for k in records if k!='era5.json')
    start=datetime.strptime(dates[0],'%Y%m%dT%HZ.json').replace(tzinfo=timezone.utc)
    pilot=json.loads((ROOT/'pilot.json').read_text())
    ref=json.loads(json.loads(records['era5.json'])['body'])
    sources=[json.loads(json.loads(records[n])['body']) for n in dates]
    features=[]
    labels=[]
    for i,site in enumerate(sorted(pilot)):
        lat,lon=pilot[site]
        era=ref[i]
        if abs(era['latitude']-lat)>.26 or abs(era['longitude']-lon)>.26:
            raise ValueError('Reference alignment')
        for lead in range(1,8):
            x,y=[],[]
            for day,group in enumerate(sources):
                g=group[i]
                if abs(g['latitude']-lat)>.10 or abs(g['longitude']-lon)>.10:
                    raise ValueError('Site alignment')
                for hour in range(24):
                    k=24*lead+hour
                    j=24*(day-1)+k
                    t=start+timedelta(hours=24*day+k)
                    ts=t.strftime('%Y-%m-%dT%H:%M')
                    if ts!=g['hourly']['time'][k] or ts!=era['hourly']['time'][j]:
                        raise ValueError('Time alignment')
                    phase=math.tau*hour/24
                    year=math.tau*t.timetuple().tm_yday/365.25
                    x.append([g['hourly'][v][k] for v in obj['features'][:4]]+
                             [lead,lat,lon,math.sin(phase),math.cos(phase),math.sin(year),math.cos(year)])
                    y.append([era['hourly'][v][j] for v in obj['features'][:4]])
            features.append(x)
            labels.append(y)
    x,y=np.asarray(features,float),np.asarray(labels,float)
    if x.shape!=(42,192,11) or y.shape!=(42,192,4) or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError('Incomplete groups')
    # Form histories within one site and nominal lead. Do not bridge groups.
    seq=np.lib.stride_tricks.sliding_window_view(x,24,axis=1)
    return seq.transpose(0,1,3,2).reshape(-1,24,11),y[:,23:].reshape(-1,4)


def fit(path):
    from family_rehearsal import FAMILIES,VARIABLES,tabular,recurrent,predict,torch,joblib,ConvergenceWarning
    torch.set_num_threads(1)
    x,y=series(path)
    if len(x)!=7098:
        raise ValueError('Wrong sample')
    rows=[]
    with TemporaryDirectory() as tmp:
        for j,v in enumerate(VARIABLES):
            for fam,estimator in zip(FAMILIES,tabular()+[None],strict=True):
                with warnings.catch_warnings(record=True) as notes:
                    warnings.simplefilter('always',ConvergenceWarning)
                    model=recurrent(x,y[:,j]) if fam=='lstm' else estimator.fit(x[:,-1],y[:,j])
                # Only reload the file written in this isolated process.
                file=Path(tmp)/'local'
                joblib.dump(model,file)
                result=predict(model,x,j,fam)
                np.testing.assert_array_equal(result,predict(joblib.load(file),x,j,fam))
                warned=any(issubclass(n.category,ConvergenceWarning) for n in notes)
                invalid=int(((result<=-80)|(result>=65)).sum()) if j==0 else 0
                rows.append(dict(variable=v,family=fam,n=len(x),convergence_warning=warned,
                                 temperature_rejections=invalid,eligible=False,publication_allowed=False))
                print(json.dumps(rows[-1]),flush=True)
    if len(rows)!=24:
        raise ValueError('Incomplete rehearsal')
    print('WITHHELD 24 refits',sum(r['convergence_warning'] for r in rows),'warnings',
          sum(r['temperature_rejections'] for r in rows),'temperature rejections; no production write')


if __name__=='__main__':
    fit(Path(sys.argv[1]))
