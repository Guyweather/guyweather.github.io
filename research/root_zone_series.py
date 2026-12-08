"""Daily root-zone simulation, diagnostic only until field validation.
Weather rows must carry local date, ET0, rainfall and explicit provenance.
Measured or scenario runoff and capillary rise are required, not inferred.
"""
from datetime import date, timedelta
from math import isfinite
from crop_water import root_zone_day, total_available_water, resize_root_zone, stage_coefficient

def simulate(profile, planting_date, rows, field_capacity, wilting_point,
             initial_moisture, efficiency, area_ha):
    if not rows or not all(isfinite(x) for x in (initial_moisture, efficiency, area_ha)):
        raise ValueError("Missing field inputs")
    if not wilting_point <= initial_moisture <= field_capacity or not 0 < efficiency <= 1 or area_ha <= 0:
        raise ValueError("Invalid initial state")
    planting = date.fromisoformat(planting_date)
    result = []
    previous = None
    old_taw = None
    for row in rows:
        day = date.fromisoformat(row["date"])
        if previous is not None and day != previous + timedelta(days=1):
            raise ValueError("Daily weather must be consecutive")
        if not row["source"]:
            raise ValueError("Weather provenance required")
        taw = total_available_water(field_capacity, wilting_point, row["root_depth_m"])
        if old_taw is None:
            depletion = 1000*(field_capacity-initial_moisture)*row["root_depth_m"]
            layer_change = 0
        else:
            old_storage = old_taw-depletion
            depletion = resize_root_zone(depletion, old_taw, taw, row.get("added_layer_depletion_fraction"))
            layer_change = taw-depletion-old_storage
        kc = stage_coefficient((day-planting).days, profile["durations"], profile["coefficients"])
        r = root_zone_day(row["eto_mm"], kc, row["rain_mm"], depletion, taw,
                          profile["p"], efficiency, row["gross_irrigation_mm"],
                          row["runoff_mm"], row["capillary_mm"])
        start = taw-depletion
        end = taw-r["depletion"]
        residual = start+row["rain_mm"]-row["runoff_mm"]+row["gross_irrigation_mm"]*efficiency+row["capillary_mm"]-r["actual_etc"]-r["deep_percolation"]-end
        result.append(dict(r, date=row["date"], source=row["source"], kc=kc,
                           taw_mm=taw, start_storage_mm=start, end_storage_mm=end,
                           root_layer_storage_change_mm=layer_change,
                           balance_residual_mm=residual, gross_irrigation_litres=row["gross_irrigation_mm"]*area_ha*10000,
                           advisory=False))
        depletion, old_taw, previous = r["depletion"], taw, day
    return result
