"""Paired descriptive sensitivity. Positive deltas favor the fixed candidate."""
from collections import defaultdict
from statistics import mean
from datetime import datetime
from itertools import product
import csv
import json
from pathlib import Path

from wind_followup import ISSUES, NAMES, HOUR


def review(rows):
    by_date = defaultdict(list)
    keys = set(product(ISSUES,NAMES,range(1,8)))
    obs = {}
    for r in rows:
        i,s,d = datetime.fromisoformat(r['issue']),r['site'],int(r['lead'])
        key = i,s,d
        if key not in keys:
            raise ValueError('Duplicate or unexpected row')
        keys.remove(key)
        t = i+24*d*HOUR
        y,raw,ai = (float(r[k]) for k in ('observed','raw','candidate'))
        excluded = s=='Karasabai' and d in (5,6)
        if (r['valid'] != t.isoformat() or obs.setdefault((s,t),y) != y or
            not all(0<=x<float('inf') for x in (y,raw,ai)) or
            r['fallback'] != str(excluded) or (excluded and raw != ai)):
            raise ValueError('Inconsistent observation, fallback or timing')
        by_date[t].append((s,i,abs(raw-y)-abs(ai-y)))
    if keys or len(obs)!=78:
        raise ValueError('Incomplete grid')
    dates = sorted(by_date)
    def stats(site):
        daily = {t:[(i,v) for s,i,v in by_date[t] if site in ('All',s)] for t in dates}
        def avg(skip=(),omit=None):
            return mean(v for t in dates if t not in skip for i,v in daily[t] if i!=omit)
        result = dict(pooled=avg(),equal_valid_day=mean(mean(v for i,v in daily[t]) for t in dates))
        for n in (1,3,7):
            values = [avg(dates[j:j+n]) for j in range(len(dates)-n+1)]
            result[f'drop_{n}_days'] = [min(values),max(values)]
        values = [avg(omit=i) for i in ISSUES]
        result['drop_one_issue'] = [min(values),max(values)]
        return result
    return {s:stats(s) for s in ['All']+NAMES}


if __name__=='__main__':
    with Path(__file__).with_name('wind_followup.csv').open() as stream:
        print(json.dumps(review(csv.DictReader(stream)),indent=2))
