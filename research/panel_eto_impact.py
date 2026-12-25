"""Diagnostic only. Pair complete Guyana days from the same issue. No outcome or advice."""
import json
from pathlib import Path
from statistics import mean
from eto_daily import daily_eto, GUYANA
from forward_receipt import stamp, H, check_grid, require
from provider_evidence import delivery, PILOT
from score_forward_panel import load_captures, SLOTS, VARS
from numerical_replay import replay


def paired(record,source,cycle,proof):
    issue=check_grid(record)
    replay(record)
    require(issue in SLOTS and stamp(record['created'])<issue+12*H)
    require(record['source']==source['sha256'])
    delivery(source,issue,dict(start=cycle['triggered_utc'],completed=cycle['completed_utc'],
        ready=record['created'],slot=cycle['scheduled_utc'],job=proof['source_job'],replay=proof))
    grid={(s,stamp(t),v):(raw,estimate) for s,lead,t,v,raw,estimate,fallback in record['rows']}
    result=[]
    for name,site in zip(sorted(PILOT),json.loads(source['body']),strict=True):
        h=site['hourly']
        raw,adjusted,flux={},{},{}
        for k in range(48,120):
            valid=issue+k*H
            a,b=[grid[name,valid,v] for v in VARS]
            require(a[0]==h[VARS[0]][k] and b[0]==h[VARS[1]][k])
            wind=h['wind_speed_10m'][k]
            raw[valid]=(a[0],b[0],wind)
            adjusted[valid]=(a[1],b[1],wind)
            flux[valid+H]=h['shortwave_radiation'][k+1]
        days=[hour for hour in raw if hour.astimezone(GUYANA).hour==0 and hour+23*H in raw]
        require(len(days)==2)
        for start in days:
            day=start.astimezone(GUYANA).date()
            baseline,candidate=[daily_eto(day,data,flux,PILOT[name][0],site['elevation'],label)
                                for data,label in [(raw,'gfs'),(adjusted,'locked')]]
            require(baseline['rs_mj_m2_day']==candidate['rs_mj_m2_day'])
            x,y=baseline['eto_mm_day'],candidate['eto_mm_day']
            result.append(dict(site=name,issue=record['issue'],date=day.isoformat(),
                raw_eto=x,adjusted_eto=y,delta_mm_day=y-x,publication_allowed=False))
    return result


def inventory(root):
    records=load_captures(root)
    require(records and set(records)==set(SLOTS[:len(records)]))
    rows=[]
    for issue,record in sorted(records.items()):
        d=root/issue.strftime('%Y%m%dT%HZ')
        source,cycle,proof=[json.loads((d/(key+'.json')).read_bytes()) for key in ('source','cycle','audit')]
        rows.extend(paired(record,source,cycle,proof))
    return rows


if __name__=='__main__':
    rows=inventory(Path('inventory'))
    changes=[r['delta_mm_day'] for r in rows]
    print('ETO_IMPACT',len(rows),'unique site-days',len({(r['site'],r['date']) for r in rows}),
          'mean signed change',mean(changes),'mean absolute change',mean(map(abs,changes)),
          'range',min(changes),max(changes),'no reference skill or publication')
    Path('impact.json').write_text(json.dumps(rows,allow_nan=False))
