"""Non-advisory sensitivity for unmeasured fields. Never infer initial moisture."""
from datetime import date,timedelta
from math import isclose,isfinite
from itertools import product
from crop_water import root_zone_day,total_available_water


def benchmark():
    # FAO-56 ch.8 Example 37, https://www.fao.org/4/x0490e/x0490e0e.htm
    taw=total_available_water(.32,.12,.8)
    depletion=55.
    error=[]
    for target in (61.,67.,72.8,78.3,83.4,88.2,92.6,96.9,100.8,104.5):
        row=root_zone_day(5.,1.2,0.,depletion,taw,.4,1.)
        depletion=row['depletion']
        error.append(abs(depletion-target))
    return max(error)


def sensitivity(days):
    if len(days)!=7:
        raise ValueError('Seven complete days required')
    first=date.fromisoformat(days[0]['date'])
    for i,x in enumerate(days):
        if date.fromisoformat(x['date'])!=first+timedelta(days=i):
            raise ValueError('Missing or duplicate day')
        if not all(type(x[k]) in (int,float) and isfinite(x[k]) and x[k]>=0
                   for k in ('eto_mm_day','kc','crop_et_mm','raw_rain_mm')):
            raise ValueError('Invalid forcing')
        if not isclose(x['eto_mm_day']*x['kc'],x['crop_et_mm'],abs_tol=1e-9):
            raise ValueError('Demand mismatch')
    scenarios=[]
    for storage,start,credit in product((40,80,160),(0,.25,.5,.75,1),(0,.5,1)):
        d=storage*start
        daily=[]
        for x in days:
            rain=credit*x['raw_rain_mm']
            r=root_zone_day(x['eto_mm_day'],x['kc'],rain,d,storage,.5,1.)
            after=r['depletion']
            if not (0<=after<=storage and isclose(storage-d+rain,
                    storage-after+r['actual_etc']+r['deep_percolation'],abs_tol=1e-9)):
                raise ArithmeticError('Conservation error')
            daily.append(round(100*after/storage,6))
            d=after
        scenarios.append(dict(storage=storage,start=start,credit=credit,depletion_pct=daily))
    return dict(scenarios=scenarios,measured=False,actionable=False,publication_allowed=False)
