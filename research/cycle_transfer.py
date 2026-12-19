"""Fixed model transfer check on eight archived 00 UTC cycles, research only."""
import base64, gzip, hashlib, sys
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
from check_local import load
from local_residual import *

RECORD='f3dbcb94320cd39897510fc89d036f6ef2b517a16298d20e944c0c76e7030fc2'
MODEL='0b29d451175c3130dae2977c7e82063fab82ef59f95509644c0801a35d81c582'


def batch(obj,sites,start,n,tolerance):
    hours=pd.date_range(start,periods=n,freq='h').strftime('%Y-%m-%dT%H:%M').tolist()
    out={}
    for i,(site,row) in enumerate(zip(sorted(sites),json.loads(obj['body']),strict=True)):
        lat,lon=sites[site]
        if (row.get('location_id',0)!=i or row['utc_offset_seconds']!=0 or row['timezone']!='GMT'
            or not abs(row['latitude']-lat)<=tolerance or not abs(row['longitude']-lon)<=tolerance
            or [row['hourly_units'][k] for k in V]!=['°C','%'] or row['hourly']['time']!=hours):
            raise ValueError('Misaligned inputs')
        vals=np.column_stack([row['hourly'][k] for k in V])
        if vals.shape!=(n,2) or vals.dtype.kind not in 'fiu' or not physical(vals).all():
            raise ValueError('Bad values')
        out[site]=vals
    return out


def replay(raw,data):
    if hashlib.sha256(raw).hexdigest()!=RECORD or data['publication_allowed'] is not False:
        raise ValueError('Wrong source or release state')
    sources=json.loads(gzip.decompress(base64.b64decode(json.loads(raw)['weather'])))
    sites=json.loads(Path('pilot.json').read_bytes())
    if set(sites)!=LOCATIONS:
        raise ValueError('Scope')
    ref=json.loads(sources['era5.json'])
    if parse_qs(urlsplit(ref['url']).query)['models']!=['era5']:
        raise ValueError('Reference')
    obs=batch(ref,sites,'2026-11-29',336,.26)
    rows=[]
    for i,issue in enumerate(pd.date_range('2026-11-28',periods=8)):
        obj=json.loads(sources[issue.strftime('%Y%m%dT%HZ.json')])
        params=parse_qs(urlsplit(obj['url']).query)
        if params['models']!=['gfs_seamless'] or params['run']!=[issue.strftime('%Y-%m-%dT%H:%M')]:
            raise ValueError('Cycle')
        forecasts=batch(obj,sites,issue,240,.10)
        for site in sorted(sites):
            for lead in (2,3,4):
                m=data['models'][f'{site}/{lead}']
                hours=np.arange(24)
                x=forecasts[site][24*lead+hours]
                y=obs[site][24*(i+lead-1)+hours]
                q,bad=predict(np.array(m['weights']),x,hours)
                z=np.where(m['selected'],q,x)
                for j,v in enumerate(V):
                    for h in hours:
                        rows.append(dict(site=site,lead=lead,issue=str(issue.date()),hour=h,variable=v,
                            raw=abs(x[h,j]-y[h,j]),candidate=abs(z[h,j]-y[h,j]),fallback=bad[h,j]))
    return pd.DataFrame(rows)


def assess(frame):
    if len(frame)!=6912 or frame.duplicated(['site','lead','issue','hour','variable']).any():
        raise ValueError('Coverage')
    for key in (['variable'],['variable','lead'],['variable','site']):
        print(frame.groupby(key)[['raw','candidate']].mean().round(4))
    print('12-17 UTC')
    print(frame[frame.hour.between(12,17)].groupby('variable')[['raw','candidate']].mean())
    print('Nonoverlap before Dec 7')
    early=frame[pd.to_datetime(frame.issue)+pd.to_timedelta(frame.lead,unit='D')<pd.Timestamp('2026-12-07')]
    print(early.groupby('variable').agg(n=('raw','size'),raw=('raw','mean'),candidate=('candidate','mean')))
    print('Fallback counts',frame.fallback.sum())


if __name__=='__main__':
    log=Path('local.log')
    if f'Z RESIDUAL_FILE {MODEL} ' not in log.read_text():
        raise ValueError('Model pin')
    assess(replay(Path(sys.argv[1]).read_bytes(),load(log)))
