"""Connect daily FAO-56 ET to non-paddy water balances for research only.

Single-site, single-cycle inputs. Callers supply local crop lengths and soil
measurements. No forecast publication, default soil assumptions or advisories.
"""
from datetime import date, datetime, timedelta, timezone
from math import isfinite, fsum
from eto_daily import daily_eto, GUYANA
from crop_water import dated_threshold_schedule, stage_coefficient, total_available_water
from ai_promotion import LOCATIONS


def supported_density(field):
    """Two-component dry mass screen, see field_integration.md."""
    density, pores, f = (field[k] for k in
                        ("bulk_density_g_cm3", "porosity", "organic_matter_fraction"))
    if any(type(x) not in (int, float) or not isfinite(x) for x in (density, pores, f)):
        return False
    if not (0 < pores < 1 and 0 <= f <= 1):
        return False
    low = (1-pores)/((1-f)/2.60 + f/1.20)
    high = (1-pores)/((1-f)/2.75 + f/1.50)
    return low*(1-1e-12) <= density <= high*(1+1e-12)


def evaluate(field, crop, cycle, scenarios, *, dual=None):
    location = field['location']
    mode = field['mode']
    if location not in LOCATIONS or mode not in ('baseline', 'accurate', 'enhanced'):
        raise ValueError('Unsupported field')
    if cycle['location'] != location or field['crop_id'] != crop['crop_id']:
        raise ValueError('Site or crop mismatch')
    if dual is not None and mode=='baseline':
        raise ValueError('Dual diagnostics require measured soil inputs')
    issue = cycle['issue']
    if issue.utcoffset() != timedelta(0) or not cycle['source'].strip():
        raise ValueError('UTC issue and provenance required')
    area, eff = field['area_ha'], field['efficiency_fraction']
    if not isfinite(area) or area <= 0 or not 0 < eff <= 1 or not scenarios:
        raise ValueError('Invalid field or empty period')
    planting = date.fromisoformat(field['planting_date'])
    output, inputs = [], []
    for s in scenarios:
        day = date.fromisoformat(s['date'])
        start = datetime.combine(day, datetime.min.time(), GUYANA).astimezone(timezone.utc)
        if start <= issue or start + timedelta(days=1) > issue + timedelta(days=10):
            raise ValueError('Require a full forecast day after issue within horizon')
        if output and day != date.fromisoformat(output[-1]['date']) + timedelta(days=1):
            raise ValueError('Nonconsecutive dates')
        et = daily_eto(day, cycle['weather'], cycle['radiation'], cycle['latitude'],
                       cycle['elevation'], cycle['source'])
        rain = [cycle['raw_rain'][start+timedelta(hours=h)] for h in range(1,25)]
        if any(not isfinite(x) or x < 0 for x in rain):
            raise ValueError('Invalid raw rainfall')
        kc = stage_coefficient((day-planting).days, crop['durations'], crop['coefficients'])
        demand = et['eto_mm_day'] * kc
        output.append(dict(et, raw_rain_mm=fsum(rain), crop_et_mm=demand, kc=kc,
                           location=location, issue=issue.isoformat(), mode=mode))
        if mode == 'baseline':
            continue  # Crop demand only. No assumption about effective rainfall.
        depth = s['root_depth_m']
        if not 0 < depth <= field['soil_depth_m']:
            raise ValueError('Root depth outside soil')
        fc, wp, theta = (field[k] for k in ('field_capacity','wilting_point','current_moisture'))
        if not 0 <= wp <= theta <= fc <= 1:
            raise ValueError('Check initial moisture')
        if mode == 'enhanced':
            if not supported_density(field) or fc > field['porosity']:
                raise ValueError('Invalid enhanced measurements')
        if len(output) == 1:
            initial = (fc-theta)*1000*depth
        inputs.append(dict(date=s['date'], source=cycle['source'], eto=et['eto_mm_day'],
                           kc=kc, rain=fsum(rain), taw=total_available_water(fc,wp,depth),
                           p=crop['p'], added_layer_depletion_fraction=s.get('layer_depletion'),
                           **{k:s[k] for k in ('rain_low','rain_high','max_gross_mm',
                                              'runoff_low','capillary','infiltration_limit_mm')}))
        if dual is not None:
            inputs[-1].update({k:s.get(k) for k in ('kcb','kcmax','exposed_fraction',
                                                     'irrigation_wetted_fraction','significant_rain')})
    if inputs:
        for row, balance in zip(output, dated_threshold_schedule(inputs,initial,eff,area,dual=dual), strict=True):
            if dual is not None:
                row['single_kc_reference']=row['kc']
                row['single_demand_mm']=row['crop_et_mm']
                row['kc']=balance['kc']
                row['crop_et_mm']=balance['actual_etc']
            row['diagnostic_balance'] = balance
    return output
