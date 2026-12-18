"""Compare the retained monthly runner log to its coefficients and local capture."""
import base64
import gzip
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import sys

import numpy as np
from recover_fit import check,digest,extract,recover
from rolling_fit import build,period,UTC,datetime


def compare(log,run_date):
    payload,pin=extract(log)
    stored=check(payload,pin)
    checksum,=re.findall(r'(?m)^(?:\S+ )?INPUT_SHA ([a-f0-9]{64})\s*$',log)
    stream=''
    for offset,chunk in re.findall(r'(?m)^(?:\S+ )?INPUT_CHUNK (\d+) ([A-Za-z0-9+/=]+)\s*$',log):
        if int(offset)!=len(stream):
            raise ValueError('Source log gap')
        stream+=chunk
    if digest(stream.encode())!=checksum:
        raise ValueError('Wrong input checksum')
    files=json.loads(gzip.decompress(base64.b64decode(stream,validate=True)))
    if {k:digest(v.encode()) for k,v in files.items()}!=stored['sources']:
        raise ValueError('Source hashes differ')
    with TemporaryDirectory() as tmp:
        for name,body in files.items():
            (Path(tmp)/name).write_bytes(body.encode())
        rebuilt=build(Path(tmp),period(run_date))
    a,b=stored.pop('versions'),rebuilt.pop('versions')
    if stored!=rebuilt or a.keys()!=b.keys():
        raise ValueError('Mismatched metadata')
    for key in a:
        if a[key].keys()!=b[key].keys():
            raise ValueError('Unexpected model fields')
        for field in a[key]:
            np.testing.assert_allclose(a[key][field],b[key][field],rtol=1e-10,atol=1e-10)
    return recover(payload,pin)


if __name__=='__main__':
    print(json.dumps(compare(Path(sys.argv[1]).read_text(encoding='utf-8-sig'),
                             datetime.fromisoformat(sys.argv[2]))))
