"""Exploratory humidity adjustment. No site selection or publication."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd
from temperature_check import window, DAY, KEYS, VARIABLES, calibration, load_models
from temperature_eto import recent, historical, evaluate, ANCHOR, weather


def offsets(history, start):
    x = window(history, start - 30 * DAY, 336)
    for column in ("a2", VARIABLES[2]):
        if not x[column].between(0, 100).all():
            raise ValueError("Invalid humidity")
    return (
        (x.a2 - x[VARIABLES[2]]).groupby([x.location, x.lead]).mean().rename("rh_bias")
    )


def summarize(frame, metric, period):
    rows = []
    for (site, lead), g in frame.groupby(["site", "lead"]):
        for arm in ("raw", "baseline", "adjusted"):
            err = g[arm] - g.reference
            rows.append(
                dict(
                    metric=metric,
                    period=period,
                    site=site,
                    lead=lead,
                    arm=arm,
                    n=len(err),
                    mae=err.abs().mean(),
                    bias=err.mean(),
                    rmse=np.sqrt((err**2).mean()),
                )
            )
    return pd.DataFrame(rows)


def paired(a, b, n):
    evaluate(a, n)
    evaluate(b, n)
    if not a.drop(columns="adjusted").equals(b.drop(columns="adjusted")):
        raise ValueError("Comparators differ")
    return a.rename(columns={"adjusted": "baseline"}).assign(adjusted=b.adjusted)


def run(history, models, target):
    temp = calibration(history, ANCHOR)
    rh = offsets(history, ANCHOR)
    hourly = []
    d = paired(recent(models, temp), recent(models, temp, rh, hourly), 6)
    h = paired(historical(history), historical(history, offsets), 126)
    x = pd.DataFrame(
        hourly,
        columns=["site", "lead", "time", "reference", "raw", "baseline", "adjusted"],
    )
    if (
        len(x) != 7056
        or x.duplicated(["site", "lead", "time"]).any()
        or not x.adjusted.between(0, 100).all()
    ):
        raise ValueError("Invalid hourly panel")
    result = pd.concat(
        [
            summarize(x, "RH", "december"),
            summarize(d, "ET0", "december"),
            summarize(h, "ET0", "historical"),
        ]
    )
    print(result.groupby(["period", "metric", "arm"])[["mae", "bias"]].mean())
    print(
        result.query("period=='december' and metric=='ET0'")
        .groupby(["site", "arm"])
        .mae.mean()
        .unstack()
    )
    target.mkdir(exist_ok=False)
    result.to_csv(target / "comparison.csv", index=False, float_format="%.6f")
    rh.to_csv(target / "offsets.csv", float_format="%.6f")


if __name__ == "__main__":
    run(weather(sys.argv[1]), load_models(sys.argv[1]), Path(sys.argv[2]))
