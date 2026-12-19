"""Retrospective sensitivity analysis only. Never infer actual issuance from archive retrieval."""
from datetime import datetime, timedelta
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError
from zipfile import ZipFile
import base64, gzip, hashlib, json, sys, tempfile, time
import pandas as pd
from single_collect import HOUR, UTC, fetch
from single_audit import validate
from concurrent.futures import ThreadPoolExecutor
from prospective_check import build, load_models
from score_cohort import URL, references

ORIGINS = [datetime(2026,12,d,12,tzinfo=UTC) for d in range(6,10)]
DAY = 24*HOUR


def retry(fn, *args):
    for attempt in range(3):
        try:
            return fn(*args)
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(5*(attempt+1))


def get_ref(origin):
    first = (origin + DAY).replace(hour=0)
    url = URL.replace('2026-12-15',str(first.date())).replace('2026-12-18',str((first+3*DAY).date()))
    with urlopen(url,timeout=65) as res:
        if res.status!=200 or res.url!=url:
            raise ValueError('Unexpected reference')
        data=res.read()
    print('ERA5',url,hashlib.sha256(data).hexdigest(),datetime.now(UTC).isoformat())
    return references(json.loads(data),first)


def main(path, folder):
    models=load_models(path)
    with ZipFile(path) as z:
        times=pd.to_datetime(pd.read_parquet(z.open('paired.parquet'),columns=['time']).time,utc=True,errors='raise')
    if times.isna().any() or times.max()>=min(ORIGINS)-DAY:
        raise ValueError('Possible overlap with paired archive')
    print('TRAIN_END',times.max(),flush=True)
    issues=sorted({o-i*6*HOUR for o in ORIGINS for i in range(5)})
    runs={}
    def collect(issue):
        try:
            retry(fetch,issue,folder)
        except (ValueError,URLError,TimeoutError) as e:
            print('UNAVAILABLE',issue,type(e).__name__,str(e))
            return
        obj=json.loads((folder/issue.strftime('%Y%m%dT%HZ.json')).read_bytes())
        received,group=validate(obj,issue)
        print('SOURCE',issue.isoformat(),received.isoformat(),obj['sha256'],flush=True)
        # Assumed availability for historical sensitivity only. Real receipts above.
        return (issue+timedelta(hours=8,minutes=25),group)
    with ThreadPoolExecutor(max_workers=3) as pool:
        runs=dict(zip(issues,pool.map(collect,issues)))
    batches=[]
    for origin in ORIGINS:
        missing=[origin-i*6*HOUR for i in range(5) if not runs[origin-i*6*HOUR]]
        if missing:
            print('EXCLUDED',origin,missing)
            continue
        rows=build(runs,models,origin=origin,cutoff=runs[origin][0])
        if len(rows)!=576 or len({(r['site'],r['valid'],r['variable']) for r in rows})!=576:
            raise ValueError('Incomplete sample')
        batches.append((origin.isoformat(),rows))
    print('FORECAST_SHA',hashlib.sha256(json.dumps(batches,sort_keys=True,allow_nan=False).encode()).hexdigest(),flush=True)
    out=[]
    for stamp,rows in batches:
        origin=datetime.fromisoformat(stamp)
        try:
            ref=retry(get_ref,origin)
        except (ValueError,URLError,TimeoutError) as err:
            print('REFERENCE_EXCLUDED',origin,err)
            continue
        for r in rows:
            if r['variable']=='precipitation' and r['model']!='raw':
                raise ValueError('Rain correction')
            y=ref[r['site'],r['valid'],r['variable']]
            out.append(dict(**r,origin=origin.isoformat(),era5=y))
        time.sleep(1)
    if not out: raise ValueError("No complete windows")
    data=json.dumps(out,separators=(',',':'),allow_nan=False).encode()
    stream=base64.b64encode(gzip.compress(data,mtime=0)).decode()
    print('EARLIER_FILE',hashlib.sha256(data).hexdigest(),len(stream))
    for i in range(0,len(stream),768):
        print('EARLIER_PART',i,stream[i:i+768])
    df=pd.DataFrame(out)
    df['raw_mae']=(df.raw-df.era5).abs()
    df['mae']=(df.value-df.era5).abs()
    print(df.groupby(['variable','model']).agg(n=('mae','size'),raw=('raw_mae','mean'),corrected=('mae','mean')).to_csv())
    print('Historical only. Overlapping valid hours. No release.')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as work:
        main(Path(sys.argv[1]),Path(work))
