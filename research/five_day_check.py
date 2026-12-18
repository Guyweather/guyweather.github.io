"""Descriptive non-overlapping five-day comparisons ending November 25."""

import sys
import pandas as pd
from eto_window import weather, MET
from forecast_features import SITES


def blocks(d):
    start = pd.Timestamp("2026-06-04")
    elapsed = (d.time - start) / pd.Timedelta(hours=1)
    use = (elapsed >= 0) & (elapsed < 35 * 120) & (elapsed % 120 >= 23)
    x = d.loc[use].copy()
    x["start"] = start + pd.to_timedelta((elapsed[use] // 120) * 5, unit="D")
    if (
        x.duplicated(["location", "lead", "time"]).any()
        or set(x.location) != set(SITES)
        or set(x.lead) != set(range(1, 8))
        or len(x) != 35 * 42 * 97
        or not x.groupby(["start", "location", "lead"]).size().eq(97).all()
    ):
        raise ValueError("Incomplete blocks")
    tables = []
    for j, v in zip((0, 2), MET[:2]):
        raw = x["f" + str(j)] - x[v]
        candidate = x["a" + str(j)] - x[v]
        errors = pd.DataFrame(
            dict(
                start=x.start,
                variable=v,
                raw_mae=raw.abs(),
                candidate_mae=candidate.abs(),
                raw_bias=raw,
                candidate_bias=candidate,
            )
        )
        tables.append(errors.groupby(["variable", "start"]).mean().round(4))
    return pd.concat(tables)


if __name__ == "__main__":
    table = blocks(weather(sys.argv[1]))
    print((table.candidate_mae > table.raw_mae).groupby(level=0).sum())
    print(table.groupby(level=0).min())
    table.to_csv(sys.argv[2])
