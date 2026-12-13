"""Independent archive provenance audit; run with ZIP path. No promotion."""
import zipfile,json,datetime,re,sys
with zipfile.ZipFile(sys.argv[1]) as z:
    r=json.loads(z.read('gfs-era5-expansion-pairs.json'))
    raw=json.loads(z.read('gfs-point-expansion.json'))
key=lambda x:tuple(x[k] for k in ('site','issue','lead_hours','field','start_step','end_step'))
m={key(x):x for x in raw}
assert len(m)==len(raw)==len(r)==720
for x in r:
    i=datetime.datetime.fromisoformat(x['issue']); l=x['lead_hours']
    assert datetime.datetime.fromisoformat(x['valid'])==i+datetime.timedelta(hours=l)
    assert x['source']==f'https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{i:%Y%m%d}/{i:%H}/atmos/gfs.t{i:%H}z.pgrb2.0p25.f{l:03d}'
    assert f'd={i:%Y%m%d%H}:' in x['index']
    assert all(x[k]==v for k,v in m[key(x)].items())
    assert re.fullmatch('[0-9a-f]{64}',x['sha256'])
    f=x['field']; v=x['forecast_comparable']; t=x['era5']
    assert all(0<=a<=100 for a in (v,t)) if ':RH:' in f else all(a>=0 for a in (v,t)) if ':APCP:' in f else True
print('PASS 720 raw-to-pair matches, cycle URL/index/valid-time checks, RH/rain bounds; leads',sorted(set(x['lead_hours'] for x in r)))
# Evidence 2026-12-13: executed equivalent assertions on artifact 16650519605, PASS.
# Owner: independent validation. Source retention: local git failed DNS resolution;
# connector download succeeded, but ZIP bytes not available to connector write directly.
# Next: Integration QA coordinate permanent archive retention; AI owner reconcile training split.
# Hash syntax only, not original GRIB byte verification. Two cycles; no promotion.
