"""Independent arithmetic from weather streams for the archived Lethem exercise."""
from pathlib import Path
import json, math
from datetime import timedelta
from local_field import archive
from test_local_field import example
from eto import eto
s=archive()
c=s.sites['Lethem']
oracle={}
for mode in ('baseline','accurate','enhanced'):
    p=example(mode)
    f=p['field']
    e=f['efficiency_fraction']
    result=[]
    balances={'point':50.,'dry':50.}
    if mode!='baseline':
        assert p['depth']==0.5 and f['field_capacity']==0.3 and f['wilting_point']==0.1 and f['current_moisture']==0.2 and p['depletion']==0.5
        assert p['runoff']==0.1 and p['infiltration']==35 and p['capacity']==30 and p['capillary']==0
    for offset in range(7):
        start=s.start+timedelta(days=offset)
        assert start.hour==4
        # Point weather at midnight through 23h, intervals ending at 01h through next midnight.
        ts=[start+timedelta(hours=h) for h in range(25)]
        t,rh,wind=zip(*(c['weather'][stamp] for stamp in ts[:-1]))
        solar=math.fsum(c['radiation'][stamp] for stamp in ts[1:])*.0036
        rain=math.fsum(c['raw_rain'][stamp] for stamp in ts[1:])
        et=eto(min(t),max(t),min(rh),max(rh),math.fsum(wind)/24,c['latitude'],c['elevation'],start.timetuple().tm_yday,solar)['eto_mm_day']
        assert p["durations"][:2]==[20,30] and f["planting_date"]=="2026-12-01"
        demand=et*(.30+.50*max(0,15+offset-20)/30)
        row=dict(date=str(start.date()),rain=rain,eto=et,crop_et=demand)
        for scenario,precip in (('point',rain),('dry',0)):
            if mode=='baseline':
                net=max(0,demand-precip)
            else:
                wetting=min(35,precip*.90)
                # Direct water storage accounting for the fixture only (100 mm root storage, 50 trigger).
                supply=balances[scenario]+wetting
                net=min(30*e,35-wetting,max(0,50+demand-supply))
                supply=min(100,supply+net)
                assert supply>=50-1e-9
                balances[scenario]=supply-demand
            row[scenario]=dict(net_mm=net,gross_mm=net/e,net_l=net*10000*f['area_ha'],gross_l=net/e*10000*f['area_ha'])
        result.append(row)
    oracle[mode]=result
    print(mode,[(round(r['rain'],2),round(r['point']['net_mm'],4),round(r['dry']['net_mm'],4)) for r in result])
assert json.loads(Path(__file__).with_suffix(".json").read_text()) == oracle
