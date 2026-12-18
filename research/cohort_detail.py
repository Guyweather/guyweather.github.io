"""Secondary paired diagnostics for one sealed issue. Never a promotion gate."""
from collections import defaultdict
from datetime import datetime,timedelta,timezone
import csv
import hashlib
import io
import json
import math
from statistics import fmean

PIN='23d7309941bdc005cb18f3b0223088e4fac67e06e45bb5f8431d6f4c24ad8a48'
SITES=('Aishalton','Annai','Karasabai','Lethem','Rupunau','Surama')
VARIABLES=('temperature_2m','precipitation','relative_humidity_2m','wind_speed_10m')
ORIGIN=datetime(2026,12,14,12,tzinfo=timezone.utc)


def validate(rows):
    raw=json.dumps(rows,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    if hashlib.sha256(raw).hexdigest()!=PIN:
        raise ValueError('Modified forecast commitment')
    grid(rows)


def grid(rows):
    expected={(site,(ORIGIN+timedelta(days=d,hours=h)).isoformat(),v,d)
              for site in SITES for d in range(1,5) for h in range(6) for v in VARIABLES}
    for r in rows:
        key=r['site'],r['valid'],r['variable'],r['nominal_day']
        if key not in expected:
            raise ValueError('Duplicate or unaligned forecast')
        expected.remove(key)
        if r['variable']=='precipitation' and r['model']!='raw':
            raise ValueError('Rainfall must remain raw')
        if r['model']=='raw' and r['value']!=round(r['raw'],4):
            raise ValueError('Unexpected difference at raw fallback')
    if expected:
        raise ValueError('Missing forecast')


def metrics(part):
    if not part:
        raise ValueError('Missing pairs')
    def mae(values):
        return fmean(abs(x) for x in values)
    a,b=zip(*part)
    return dict(n=len(part),raw_mae=mae(a),candidate_mae=mae(b),gain=mae(a)-mae(b),
                raw_bias=fmean(a),candidate_bias=fmean(b),
                raw_rmse=math.sqrt(fmean(x*x for x in a)),
                candidate_rmse=math.sqrt(fmean(x*x for x in b)))


def paired(rows,refs):
    grid(rows)
    by_variable=defaultdict(list)
    for r in rows:
        key=r['site'],r['valid'],r['variable']
        obs=refs.get(key)
        if type(obs) not in (float,int) or not math.isfinite(obs):
            raise ValueError('Incomplete paired reference')
        model=r['model']
        value=r['raw'] if model=='raw' else r['value']
        by_variable[r['variable']].append((r['site'],r['nominal_day'],model,r['raw']-obs,value-obs))
    for variable in VARIABLES:
        for scope in ('with_fallback','corrected_only'):
            data=[r for r in by_variable[variable] if scope=='with_fallback' or r[2]!='raw']
            if not data:
                continue
            def emit(part,group,label):
                return dict(variable=variable,scope=scope,group=group,label=label,
                            raw_count=sum(r[2]=='raw' for r in part),
                            **metrics([r[3:] for r in part]),publication_allowed=False)
            yield emit(data,'overall','all')
            for index,name in enumerate(('site','lead_day')):
                for label in sorted({r[index] for r in data}):
                    included=[r for r in data if r[index]==label]
                    yield emit(included,name,label)
                    others=[r for r in data if r[index]!=label]
                    if others:
                        yield emit(others,'omit_'+name,label)


def report(rows,refs):
    validate(rows)
    out=io.StringIO()
    table=list(paired(rows,refs))
    writer=csv.DictWriter(out,list(table[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(table)
    return out.getvalue()
