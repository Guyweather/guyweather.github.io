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
