"""Research comparison only. FAO-56, corrected Examples 35 and 38 (Feb 2006).

Inputs and printed check values from the errata pages 169, 171-173, hosted
by USDA NRCS. See fao56_review.md for assumptions and the day-one discrepancy.
"""

import csv
import sys
from crop_water import (
    dual_root_zone_day,
    resize_root_zone,
    root_zone_day,
    total_available_water,
)

ETO = (4.5, 5, 3.9, 4.2, 4.8, 2.7, 5.8, 5.1, 4.7, 5.2, 9.2, 6.4)
FC, WP, P = 0.23, 0.10, 0.60
SUBSOIL_WATER = FC
# Published quantities are comparison targets only, never state updates.
PRINTED = {
    "kc": (1.21, 1.21, 0.97, 0.69, 0.54, 0.96, 0.81, 0.57, 0.49, 0.45, 0.44, 1.21),
    "ke": (0.91, 0.90, 0.64, 0.36, 0.19, 0.60, 0.44, 0.19, 0.10, 0.05, 0.03, 0.79),
    "etc": (5.5, 6.1, 3.8, 2.9, 2.6, 2.6, 4.7, 2.9, 2.3, 2.4, 4.0, 7.8),
    "start": (0, 0, 6, 10, 13, 9, 12, 17, 20, 22, 24, 0),
    "end": (0, 6, 10, 13, 15, 12, 17, 20, 22, 24, 28, 8),
    "dp": (12, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
}


def replay():
    """Calculate the dual coefficient, then compare both drainage conventions."""
    tew = 1000 * (FC - 0.5 * WP) * 0.10
    rew = 8.0
    surface = tew
    previous = total_available_water(FC, WP, 0.30)
    dr = early_dr = P * previous
    # Eq. 72 with u2=1.6 m/s, RHmin=35%, crop height=0.30 m.
    climate = 1.2 + (0.04 * (1.6 - 2) - 0.004 * (35 - 45)) * (0.30 / 3) ** 0.3
    fw = 0.8
    for i, eto in enumerate(ETO):
        depth = 0.30 + i * 0.06 / 11
        taw = total_available_water(FC, WP, depth)
        # Explicit newly rooted layer at field capacity, thus zero depletion.
        fraction = (FC - SUBSOIL_WATER) / (FC - WP)
        dr = resize_root_zone(dr, previous, taw, fraction)
        early_dr = resize_root_zone(early_dr, previous, taw, fraction)
        previous = taw
        raw = P * taw
        rain = 6.0 if i == 5 else 0.0
        # Test threshold before wetting. Use specified first dose and whole-mm
        # refill for subsequent events, not a hard-coded second date.
        due = dr >= raw
        net = (40.0 if i == 0 else float(round(dr))) if due else 0.0
        if net:
            fw = 0.8
        elif rain:
            fw = 1.0
        exposed = 0.92 - i * 0.06 / 9
        few = min(exposed, fw)
        kcb = 0.30 + i * 0.10 / 9
        kcmax = max(climate, kcb + 0.05)
        # Surface-layer drainage immediately follows early wetting.
        wet = rain + net / fw
        surface_dp = max(0.0, wet - surface)
        de = max(0.0, surface - wet)
        kr = min(1.0, (tew - de) / (tew - rew))
        ke = min(kr * (kcmax - kcb), few * kcmax)
        surface = min(tew, de + ke * eto / few)
        balance = dual_root_zone_day(
            eto=eto,
            kcb=kcb,
            ke=ke,
            taw=taw,
            p=P,
            depletion=dr,
            rain_net=rain,
            irrigation_net=net,
        )
        start, ks, kc, etc, dp, end = (
            balance[k] for k in ("start", "ks", "kc", "etc", "dp", "end")
        )
        # Compare current engine on identical forcing and doses, independently
        # carrying its own state. Never feed the reference state back to it.
        early = root_zone_day(
            eto, kcb + ke, rain, early_dr, taw, P, 1.0, irrigation=net
        )
        row = dict(
            day=i + 1,
            eto=eto,
            depth=depth,
            taw=taw,
            raw=raw,
            prior=dr,
            rain=rain,
            net=net,
            start=start,
            ks=ks,
            kcb=kcb,
            kr=kr,
            ke=ke,
            kc=kc,
            etc=etc,
            dp=dp,
            end=end,
            surface_end=surface,
            surface_dp=surface_dp,
            immediate_prior=early_dr,
            immediate_etc=early["actual_etc"],
            immediate_dp=early["deep_percolation"],
            immediate_end=early["depletion"],
        )
        for key, series in PRINTED.items():
            row["printed_" + key] = series[i]
            row["delta_" + key] = row[key] - series[i]
        yield row
        dr, early_dr = end, early["depletion"]


def report(stream):
    rows = list(replay())
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for r in rows:
        writer.writerow({k: round(v, 7) for k, v in r.items()})


if __name__ == "__main__":
    report(sys.stdout)
