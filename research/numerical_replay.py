"""Check scalar predictions independently of the vector inference implementation."""
import base64
import gzip
import hashlib
import json
import math
from pathlib import Path

from forward_receipt import MODEL, stamp


def frozen_model():
    parts = ''
    size = None
    for line in Path(__file__).with_name('local.log').read_text().splitlines():
        if 'Z RESIDUAL_FILE ' in line:
            _,_,pin,n = line.split()
            if size is not None or pin != MODEL:
                raise ValueError('wrong model')
            size = int(n)
        elif 'Z RESIDUAL_PART ' in line:
            _,_,start,chunk = line.split()
            if int(start) != len(parts):
                raise ValueError('bad model chunk')
            parts += chunk
    body = gzip.decompress(base64.b64decode(parts,validate=True))
    if len(parts)!=size or hashlib.sha256(body).hexdigest()!=MODEL:
        raise ValueError('damaged model')
    return json.loads(body)['models']


def replay(record):
    model = frozen_model()
    variables = ['temperature_2m','relative_humidity_2m']
    raw = {(s,d,t,v):x for s,d,t,v,x,_,_ in record['rows']}
    if len(raw)!=864 or len(record['rows'])!=864 or record['model']!=MODEL:
        raise ValueError('row scope or model pin')
    maximum = 0.
    for s,d,t,v,x,y,flag in record['rows']:
        j = variables.index(v)
        m = model[f'{s}/{d}']
        means,scales,offset,b0,b1 = m['weights'][stamp(t).hour]
        z = [(raw[s,d,t,k]-a)/b for k,a,b in zip(variables,means,scales,strict=True)]
        pred = x + offset[j] + z[0]*b0[j] + z[1]*b1[j]
        valid = (-80<pred<65) if j==0 else (0<=pred<=100)
        fallback = not m['selected'][j] or max(map(abs,z))>4 or not valid
        expected = x if fallback else pred
        if flag is not fallback or not math.isclose(expected,y,rel_tol=0,abs_tol=1e-10):
            raise ValueError('prediction or fallback mismatch')
        maximum = max(maximum,abs(expected-y))
    return maximum
