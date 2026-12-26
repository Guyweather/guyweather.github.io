"""Recompute December research coefficients from retained responses."""
import base64
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from recover_fit import check
from rolling_fit import build,datetime,period,UTC


def replay():
    root=Path(__file__).parent/'validation_retained/20261218'
    prior=check((root/'ridge.json').read_bytes(),'f043c6be1da622a083446955ab726d1179f01a1ef0f62da82ff0d663658a698d')
    files=json.loads(gzip.decompress(base64.b64decode((root/'inputs.gz.b64').read_bytes(),validate=True)))
    if files.keys()!=prior['sources'].keys():
        raise ValueError('Unexpected archive members')
    with TemporaryDirectory() as tmp:
        for k,data in files.items():
            (Path(tmp)/k).write_bytes(data.encode())
        rebuilt=build(Path(tmp),period(datetime(2026,12,18,tzinfo=UTC)))
    a,b=prior.pop('versions'),rebuilt.pop('versions')
    if prior!=rebuilt or a.keys()!=b.keys():
        raise ValueError('Provenance mismatch')
    for key in a:
        for field in a[key]:
            np.testing.assert_allclose(a[key][field],b[key][field],rtol=1e-10,atol=1e-10)
    print('PASS two withheld versions from 8 GFS issues and ERA5, 2058 rows each')


if __name__=='__main__':
    replay()
