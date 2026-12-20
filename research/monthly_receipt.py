"""Independent December 18 receipt and ridge replay, no training module imports."""
import base64
from datetime import datetime, timedelta
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np

PIN = 'f3dbcb94320cd39897510fc89d036f6ef2b517a16298d20e944c0c76e7030fc2'


def check(ok):
    if not ok:
        raise ValueError('Inconsistent monthly receipt')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(log, registry):
    check(sha(registry) == PIN)
    pack = json.loads(registry)
    check(str(pack['run']) == '50321443300')
    fields = [x.partition(' ')[2] for x in log.splitlines()]

    def single(key):
        item, = [x[len(key)+1:] for x in fields if x.startswith(key+' ')]
        return item

    raw = single('RESEARCH_BUNDLE')
    check(raw == pack['coefficients'] and sha(raw.encode()) == pack['pin'] == single('RESEARCH_DIGEST'))
    code = ''
    for line in fields:
        if line.startswith('INPUT_CHUNK '):
            _, index, part = line.split()
            check(int(index) == len(code))
            code += part
    check(code == pack['weather'] and sha(code.encode()) == single('INPUT_SHA'))
    data = json.loads(gzip.decompress(base64.b64decode(code, validate=True)))
    model = json.loads(raw)
    check(model['publication_allowed'] is False and model['issuance_verified'] is False)
    check(model['sources'] == {k: sha(v.encode()) for k,v in data.items()})
    pilot = json.loads(Path(__file__).with_name('pilot.json').read_text())
    check(len(pilot) == 6 and len(data) == 9)

    def unpack(name):
        sites = json.loads(json.loads(data[name])['body'])
        check(len(sites) == 6)
        for site, (lat, lon) in zip(sites, map(pilot.get, sorted(pilot)), strict=True):
            limit = .26 if name == 'era5.json' else .10
            check(abs(lat-site['latitude']) <= limit and abs(lon-site['longitude']) <= limit)
            check(site['utc_offset_seconds'] == 0)
        return [s['hourly'] for s in sites]

    era = unpack('era5.json')
    groups = []
    variables = model['features'][:4]
    for i in range(8):
        date = datetime(2026,11,28) + timedelta(days=i)
        rows = []
        for name, g, ref in zip(sorted(pilot), unpack(date.strftime('%Y%m%dT%HZ.json')), era, strict=True):
            for h in range(24,169,3):
                valid = date + timedelta(hours=h)
                ts = valid.isoformat(timespec='minutes')
                check(g['time'][h] == ts)
                j = ref['time'].index(ts)
                phase = math.tau * valid.hour / 24
                x = [g[v][h] for v in variables] + [h//24, *pilot[name], math.sin(phase), math.cos(phase)]
                residual = [ref[v][j]-g[v][h] for v in model['targets']]
                rows.append(x+residual)
        groups.append(rows)
    check(set(model['versions']) == {'2026-12-04','2026-12-05'})
    for i,key in enumerate(sorted(model['versions'])):
        saved = model['versions'][key]
        a = np.vstack(groups[i:i+7])
        check(a.shape == (2058,12) and saved['n'] == len(a) and np.isfinite(a).all())
        x,y = a[:,:9],a[:,9:]
        mean, scale, offset = x.mean(0), x.std(0), y.mean(0)
        z = (x-mean)/scale
        # Solve augmented least squares instead of the training normal equations.
        coef, _, rank, _ = np.linalg.lstsq(np.vstack([z,np.eye(9)]),
                                          np.vstack([y-offset,np.zeros((9,3))]),rcond=None)
        check(rank == 9)
        for k,v in dict(mean=mean,scale=scale,offset=offset,coef=coef).items():
            np.testing.assert_allclose(saved[k],v,rtol=1e-10,atol=1e-10)
        print(key, len(a), 'max_abs_coef_error', float(np.max(np.abs(coef-saved['coef']))))


if __name__ == '__main__':
    verify(Path(sys.argv[1]).read_text(encoding='utf-8-sig'), Path(sys.argv[2]).read_bytes())
