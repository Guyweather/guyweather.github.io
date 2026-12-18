"""Retained GFS + synthetic inputs. Fail closed and report counts only."""
from datetime import datetime,timedelta
import json,math
from pathlib import Path
from field_diagnostic import evaluate
from test_registry_link import captured
import test_field_diagnostic as fixture
from test_dual_schedule import CONFIG


def run():
    pilot=json.loads(Path(__file__).with_name('pilot.json').read_text())
    n=wet=0
    for name in ['scheduled.log','second.log']:
        issue,record=captured(name)
        for site,source in zip(sorted(pilot),json.loads(record['body']),strict=True):
            h=source['hourly']
            times=[issue+timedelta(hours=i) for i in range(240)]
            assert h['time']==[t.strftime('%Y-%m-%dT%H:%M') for t in times]
            cycle=dict(issue=issue,location=site,source='Retained GFS; simulated plot',
                       latitude=pilot[site][0],elevation=source['elevation'],
                       weather={t:tuple(h[k][i] for k in ('temperature_2m','relative_humidity_2m','wind_speed_10m'))
                                for i,t in enumerate(times)},
                       raw_rain=dict(zip(times,h['precipitation'],strict=True)),
                       radiation=dict(zip(times,h['shortwave_radiation'],strict=True)))
            f=fixture.FieldTests()
            f.setUp()
            field=dict(f.field,location=site,mode='enhanced')
            days=[]
            for i in range(6):
                start=datetime(2026,12,19,4,tzinfo=issue.tzinfo)+timedelta(days=i)
                p=math.fsum(cycle['raw_rain'][start+timedelta(hours=k)] for k in range(1,25))
                days.append(dict(f.days[0],date=start.date().isoformat(),rain_low=p,rain_high=p,
                                 significant_rain=p>=5,kcb=.45,kcmax=1.2,exposed_fraction=.75,
                                 irrigation_wetted_fraction=1))
            single=evaluate(field,f.crop,cycle,days)
            dual=evaluate(field,f.crop,cycle,days,dual=CONFIG)
            for a,b in zip(single,dual,strict=True):
                assert a['raw_rain_mm']==b['raw_rain_mm'] and a['eto_mm_day']==b['eto_mm_day']
                r=b['diagnostic_balance']
                assert not b['publication_allowed'] and not r['actionable']
                inflow=r['rain_infiltrated_mm']+r['net_irrigation_mm']
                assert inflow<=35+1e-9
                assert abs(r['start_depletion_mm']+r['deep_percolation']+r['actual_etc']-inflow-r['depletion'])<1e-9
                n+=1
                wet+=b['raw_rain_mm']>0
    assert n==72
    print('PASS two issues x six sites x six days,',n,'comparisons,',wet,'positive forecast rain totals')


if __name__=='__main__':
    run()
