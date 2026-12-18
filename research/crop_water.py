"""Daily crop water balance core; all water depths in mm.
No assumed crop, soil, or field parameters. Not a validated advisory.
"""
import math

def root_zone_day(eto, kc, rain, depletion, taw, p, efficiency,
                  irrigation=0, runoff=0, capillary=0):
    """Irrigation is gross applied depth; depletion is start-of-day.
    Daily bucket assumes incoming water precedes ET; excess drains.
    """
    values=(eto,kc,rain,depletion,taw,p,efficiency,irrigation,runoff,capillary)
    if not all(math.isfinite(x) for x in values):
        raise ValueError("Missing or nonfinite input")
    if min(values)<0 or taw<=0 or depletion>taw or not 0<p<1 or not 0<efficiency<=1 or runoff>rain:
        raise ValueError("Invalid field parameters")
    raw=p*taw
    available=taw-depletion+rain-runoff+irrigation*efficiency+capillary
    drainage=max(0,available-taw)
    available=min(taw,available)
    d=taw-available
    ks=1 if d<=raw else (taw-d)/(taw-raw)
    potential=kc*eto
    actual=min(available,ks*potential)
    end=taw-available+actual
    return dict(potential_etc=potential,actual_etc=actual,stress_coefficient=ks,
                depletion=end,deep_percolation=drainage,readily_available_water=raw,
                threshold_exceeded=end>raw,
                gross_refill_to_field_capacity=end/efficiency)

def total_available_water(field_capacity,wilting_point,root_depth_m):
    if not all(math.isfinite(x) for x in (field_capacity,wilting_point,root_depth_m)) or not 0<=wilting_point<field_capacity<=1 or root_depth_m<=0:
        raise ValueError("Invalid soil parameters")
    return 1000*(field_capacity-wilting_point)*root_depth_m

def paddy_day(eto,kc,rain,standing_depth,target_depth,seepage,percolation,efficiency,max_depth):
    """Potential daily irrigation requirement for an already flooded field.
    Seepage and percolation must be non-overlapping user-supplied losses.
    """
    v=(eto,kc,rain,standing_depth,target_depth,seepage,percolation,efficiency,max_depth)
    if not all(math.isfinite(x) for x in v) or min(v)<0 or not 0<efficiency<=1 or max(standing_depth,target_depth)>max_depth:
        raise ValueError("Invalid paddy inputs")
    etc=eto*kc
    balance=standing_depth+rain-etc-seepage-percolation
    return dict(potential_etc=etc,net_irrigation=max(0,target_depth-balance),
                gross_irrigation=max(0,target_depth-balance)/efficiency,
                potential_overflow=max(0,balance-max_depth))

def litres(depth_mm,area_ha):
    if not all(math.isfinite(x) and x>=0 for x in (depth_mm,area_ha)):
        raise ValueError("Invalid area or depth")
    return depth_mm*area_ha*10000

def stage_coefficient(age_days, durations, coefficients):
    """FAO piecewise linear Kc; durations are initial, development, mid, late.
    No extrapolation beyond the configured season.
    """
    if len(durations)!=4 or len(coefficients)!=3 or not all(math.isfinite(x) and x>0 for x in durations) or not all(math.isfinite(x) and x>=0 for x in coefficients):
        raise ValueError("Invalid crop profile")
    if not math.isfinite(age_days) or not 0<=age_days<sum(durations):
        raise ValueError("Outside configured season")
    a,b,c,d=durations
    ki,km,ke=coefficients
    if age_days<a: return ki
    if age_days<a+b: return ki+(km-ki)*(age_days-a)/b
    if age_days<a+b+c: return km
    return km+(ke-km)*(age_days-a-b-c)/d

def resize_root_zone(depletion, old_taw, new_taw, added_layer_depletion_fraction=None):
    """Uniform depletion on contraction; explicit moisture for newly rooted soil."""
    if not all(math.isfinite(x) for x in (depletion,old_taw,new_taw)) or not 0<=depletion<=old_taw or min(old_taw,new_taw)<=0:
        raise ValueError("Invalid root storage")
    if new_taw<=old_taw: return depletion*new_taw/old_taw
    f=added_layer_depletion_fraction
    if f is None or not math.isfinite(f) or not 0<=f<=1:
        raise ValueError("New root layer moisture required")
    return depletion+(new_taw-old_taw)*f

def threshold_irrigation_day(eto, kc, rain, depletion, taw, p, efficiency,
                             max_gross_mm, runoff, capillary):
    """Diagnostic candidate for a daily bucket; no field advisory.
    Capacity is an explicit daily gross application limit. Rain precedes ET.
    """
    if not math.isfinite(max_gross_mm) or max_gross_mm < 0:
        raise ValueError("Invalid application capacity")
    args = (eto, kc, rain, depletion, taw, p, efficiency)
    dry = root_zone_day(*args, runoff=runoff, capillary=capillary)
    needed = max(0, depletion - rain + runoff - capillary + kc*eto - p*taw)
    gross = min(max_gross_mm, needed/efficiency) if dry["threshold_exceeded"] else 0
    result = root_zone_day(*args, irrigation=gross, runoff=runoff, capillary=capillary)
    return dict(result, gross_irrigation_mm=gross, net_irrigation_mm=gross*efficiency,
                diagnostic_only=True, threshold_without_irrigation=dry["threshold_exceeded"])

def _threshold_fixture_tests():
    import random
    rng = random.Random(42)
    for _ in range(1000):
        taw = rng.uniform(20,200)
        d = rng.uniform(0,taw)
        rain = rng.uniform(0,30)
        e = rng.uniform(.4,1)
        cap = rng.uniform(0,30)
        x = threshold_irrigation_day(5,1,rain,d,taw,.5,e,cap,0,0)
        assert 0 <= x["gross_irrigation_mm"] <= cap
        assert math.isclose(taw-d+rain+x["net_irrigation_mm"],
                            taw-x["depletion"]+x["actual_etc"]+x["deep_percolation"], abs_tol=1e-9)
    assert threshold_irrigation_day(5,1,0,48,100,.5,.5,20,0,0)["gross_irrigation_mm"] == 6
    assert threshold_irrigation_day(5,1,20,48,100,.5,.5,20,0,0)["gross_irrigation_mm"] == 0


def dated_threshold_schedule(days, initial_depletion, efficiency, area_ha, *, dual=None):
    """Diagnostic daily schedule with explicit root-layer moisture; explicit conservative rain per day.
    Input dates are local ISO dates; no field advice or inferred soil inputs.
    """
    from datetime import date, timedelta
    if not days or not math.isfinite(area_ha) or area_ha <= 0:
        raise ValueError("Nonempty weather and positive area required")
    engine = None
    if dual is not None:
        from dual_schedule import EarlyWetting
        engine = EarlyWetting(dual)
    previous = None
    depletion = initial_depletion
    output = []
    taw = days[0]["taw"]
    for row in days:
        day = date.fromisoformat(row["date"])
        if previous is not None and day != previous + timedelta(days=1):
            raise ValueError("Weather must be consecutive")
        old_storage = taw - depletion
        depletion = resize_root_zone(depletion, taw, row["taw"], row.get("added_layer_depletion_fraction"))
        taw = row["taw"]
        root_storage_change = taw - depletion - old_storage
        if not row["source"]:
            raise ValueError("Weather provenance required")
        low, high = row["rain_low"], row["rain_high"]
        if not 0 <= low <= row["rain"] <= high or not math.isfinite(high):
            raise ValueError("Invalid rainfall bounds")
        # Conservative scenario; runoff must correspond to low rainfall.
        limit = row.get("infiltration_limit_mm")
        if type(limit) not in (int, float) or not math.isfinite(limit) or limit < 0:
            raise ValueError("Explicit daily infiltration limit required in mm")
        capacity = infiltration_limited_gross(
            row["max_gross_mm"], limit, low, row["runoff_low"], efficiency)
        # No surface storage in this daily bucket. Rain beyond the shared
        # infiltration budget remains outside the root zone.
        after_runoff = low - row["runoff_low"]
        admitted = min(after_runoff, limit)
        if engine is not None:
            result = engine.advance(row, depletion, admitted, capacity, efficiency)
            reason = result["reason"]
        else:
            result = threshold_irrigation_day(row["eto"], row["kc"], admitted,
                depletion, taw, row["p"], efficiency, capacity, 0, row["capillary"])
            reason = ("threshold risk" if result["gross_irrigation_mm"] else
                      "capacity unavailable" if result["threshold_without_irrigation"] else
                      "no irrigation needed")
        result.update(rain_infiltrated_mm=admitted,
                      surface_excess_mm=after_runoff-admitted)
        gross = result["gross_irrigation_mm"]
        net = result["net_irrigation_mm"]
        output.append(dict(result, date=day.isoformat(), source=row["source"],
            rain_low=low, rain_high=high, root_storage_change_mm=root_storage_change,
            start_depletion_mm=depletion, taw_mm=taw, gross_litres_per_ha=litres(gross,1),
            net_litres_per_ha=litres(net,1), gross_total_litres=litres(gross,area_ha),
            net_total_litres=litres(net,area_ha),
            reason=reason,
            actionable=False))
        depletion = result["depletion"]
        previous = day
    return output


def infiltration_limited_gross(gross_limit, infiltration_limit, rain, runoff, efficiency):
    """Diagnostic daily net infiltration budget, after effective rainfall.
    Explicit daily capacity in mm, not an hourly hydraulic rate.
    """
    v=(gross_limit,infiltration_limit,rain,runoff,efficiency)
    if not all(math.isfinite(x) for x in v) or min(v)<0 or runoff>rain or not 0<efficiency<=1:
        raise ValueError('Invalid infiltration inputs')
    return min(gross_limit,max(0,infiltration_limit-(rain-runoff))/efficiency)


def continuous_paddy_balance(days, initial, bund, target, efficiency, gross_capacity):
    """Research-only daily pond balance; no field advice. Losses must not overlap."""
    vals=(initial,bund,target,efficiency,gross_capacity)
    if not all(math.isfinite(x) for x in vals) or not (0<=initial<=bund and 0<=target<=bund and 0<efficiency<=1 and gross_capacity>=0):
        raise ValueError('invalid pond parameters')
    storage=initial
    results=[]
    for rain, etc, seepage in days:
        if not all(math.isfinite(x) and x>=0 for x in (rain,etc,seepage)):
            raise ValueError('invalid daily flux')
        start=storage
        net=min(gross_capacity*efficiency,max(0,target+etc+seepage-start-rain))
        available=start+rain+net
        et=min(etc,available)
        loss=min(seepage,available-et)
        overflow=max(0,available-et-loss-bund)
        storage=available-et-loss-overflow
        results.append(dict(start=start,end=storage,rain=rain,net=net,gross=net/efficiency,et=et,seepage=loss,overflow=overflow,unmet_et=etc-et,advice_allowed=False))
    return results


def dual_root_zone_day(*, eto, kcb, ke, taw, p, depletion, rain_net, irrigation_net):
    """FAO-56 early wetting with root drainage after ET (Ex. 38).

    Research only. Rain and irrigation are infiltrating depths after losses.
    The caller supplies Ke from the evaporation-layer balance. No capillary
    input or ponding. Stress scales basal transpiration, not soil evaporation.
    """
    inputs = (eto, kcb, ke, taw, p, depletion, rain_net, irrigation_net)
    if any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in inputs):
        raise ValueError("Invalid dual coefficient input")
    if taw <= 0 or depletion > taw or not 0 < p < 1:
        raise ValueError("Invalid root storage or depletion threshold")
    incoming = rain_net + irrigation_net
    start = max(0., depletion - incoming)
    ks = min(1., (taw - start) / (taw * (1 - p)))
    kc = ks * kcb + ke
    etc = eto * kc
    if not all(math.isfinite(x) for x in (incoming, kc, etc)):
        raise ValueError("Water balance overflow")
    deficit = depletion - incoming + etc
    if deficit > taw + 1e-10:
        raise ValueError("ET exceeds available water, check evaporation layer")
    return dict(start=start, ks=ks, kc=kc, etc=etc, dp=max(0., -deficit),
                end=min(taw, max(0., deficit)), actionable=False, publication_allowed=False)
