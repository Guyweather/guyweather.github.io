"""Retrospective ET0 sensitivity via the candidate's dated root balance."""
import csv
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean
from crop_water import dated_threshold_schedule


def compare(rows, field, initial, efficiency, area):
    """One site and origin, common dated soil, rain and management inputs."""
    if not rows or len(rows)!=len(field):
        raise ValueError("missing weather or field day")
    origin = rows[0]['issue_utc']
    issue = datetime.fromisoformat(origin)
    site = rows[0]['site']
    if issue.utcoffset()!=timedelta(0) or not site:
        raise ValueError("expected site and UTC origin")
    paired = []
    for key in ('gfs_mm_day','era5_mm_day'):
        days = []
        for lead,(r,d) in enumerate(zip(rows,field,strict=True),1):
            if (r['issue_utc']!=origin or r['site']!=site or r['day']!=d['date']
                or r['day']!=(issue.date()+timedelta(days=lead)).isoformat()
                or int(r['day_after_issue'])!=lead or lead>7
                or r['publication_allowed']!='False' or r['availability_verified']!='False'):
                raise ValueError("invalid retrospective pairing")
            days.append(dict(d,eto=float(r[key]),source=f"{site}/{origin}/{key}"))
        out = dated_threshold_schedule(days,initial,efficiency,area)
        paired.append([dict(o,publication_allowed=False,diagnostic_only=True) for o in out])
    return list(zip(*paired,strict=True))


def benchmark():
    groups = defaultdict(list)
    with Path(__file__).with_name('weekly_eto.csv').open() as stream:
        for row in csv.DictReader(stream):
            groups[row['site'],row['issue_utc']].append(row)
    pairs = []
    for rows in groups.values():
        # Synthetic dry field, constant 1.1 Kc, 1 ha. Reset at each origin.
        field = [dict(date=r['day'],kc=1.1,taw=100.,p=.5,rain=0.,rain_low=0.,
                      rain_high=0.,runoff_low=0.,capillary=0.,max_gross_mm=15.,
                      infiltration_limit_mm=12.) for r in rows]
        pairs.extend(compare(rows,field,45.,.8,1.))
    return len(groups),len(pairs),{k:mean(a[k]-b[k] for a,b in pairs)
            for k in ('potential_etc','gross_irrigation_mm','depletion')}


if __name__ == '__main__':
    print('Synthetic field, GFS minus ERA5, mm:', benchmark())
