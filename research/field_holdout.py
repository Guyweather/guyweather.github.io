"""Private one-day water balance audit. Never generates irrigation instructions."""
from datetime import date, datetime, timedelta, timezone
from math import fsum, isfinite, sqrt
from pathlib import Path
import csv
import json
import sys

from crop_registry import profile
from crop_water import stage_coefficient, total_available_water, root_zone_day

GY = timezone(timedelta(hours=-4))
COLUMNS = ("plot_id day planting_date crop_id initial_days development_days mid_days late_days "
           "root_depth_m field_capacity wilting_point depletion_fraction efficiency "
           "theta_start theta_end rain_mm runoff_mm capillary_mm irrigation_gross_mm "
           "eto_mm infiltration_limit_mm").split()


def number(value):
    if isinstance(value, bool):
        raise ValueError("Invalid quantity")
    x = float(value)
    if not isfinite(x) or x < 0:
        raise ValueError("Missing, negative or nonfinite quantity")
    return x


def evaluate(row, cutoff):
    if set(row) != set(COLUMNS) or not row["plot_id"].strip():
        raise ValueError("Missing plot or unexpected columns")
    day = date.fromisoformat(row["day"])
    if cutoff.tzinfo is None or day >= cutoff.astimezone(GY).date():
        raise ValueError("Local day incomplete")
    age = (day-date.fromisoformat(row["planting_date"])).days
    values = {key:number(row[key]) for key in COLUMNS[4:]}
    durations = [values[k] for k in COLUMNS[4:8]]
    if not all(n.is_integer() for n in durations):
        raise ValueError("Whole stage lengths required")
    crop = profile(row["crop_id"], durations, values["depletion_fraction"])
    kc = stage_coefficient(age,durations,crop["coefficients"])
    depth = values["root_depth_m"]
    fc, wp = values["field_capacity"], values["wilting_point"]
    start, end = values["theta_start"], values["theta_end"]
    if not wp <= start <= fc or not 0 <= end <= 1:
        raise ValueError("Moisture outside supported range")
    taw = total_available_water(fc,wp,depth)
    efficiency = values["efficiency"]
    gross = values["irrigation_gross_mm"]
    rain, runoff = values["rain_mm"], values["runoff_mm"]
    if runoff > rain or rain-runoff+gross*efficiency > values["infiltration_limit_mm"]+1e-9:
        raise ValueError("Inflow outside bucket assumptions")
    # The actual measured irrigation is forced. Never substitute the proposed dose.
    result = root_zone_day(values["eto_mm"],kc,rain,(fc-start)*1000*depth,
                           taw,crop["p"],efficiency,irrigation=gross,runoff=runoff,
                           capillary=values["capillary_mm"])
    expected = fc-result["depletion"]/(1000*depth)
    return (expected-end)*1000*depth, (start-end)*1000*depth, not wp <= end <= fc


def summarize(rows, cutoff):
    keys, errors, naive, outside = set(), [], [], 0
    for row in rows:
        key = row["plot_id"].strip(), date.fromisoformat(row["day"])
        if key in keys:
            raise ValueError("Duplicate plot-day")
        keys.add(key)
        error, persistence, flag = evaluate(row, cutoff)
        errors.append(error)
        naive.append(persistence)
        outside += flag
    n = len(keys)
    if not n:
        raise ValueError("No observations")
    return dict(plot_days=n, plots=len({k[0] for k in keys}), outside_bucket=outside,
                storage_mae_mm=fsum(map(abs,errors))/n,
                storage_bias_mm=fsum(errors)/n, storage_rmse_mm=sqrt(fsum(e*e for e in errors)/n),
                persistence_mae_mm=fsum(map(abs,naive))/n,
                independently_validated=False,publication_allowed=False)


if __name__ == "__main__":
    with Path(sys.argv[1]).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            raise ValueError("Use the supplied header, units and order")
        print(json.dumps(summarize(reader,datetime.now(GY)),allow_nan=False))
