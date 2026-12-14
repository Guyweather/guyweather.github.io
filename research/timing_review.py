"""Reproducible timing sensitivity for QA. Does not infer issue or receipt times."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd
from eto_window import weather
from forecast_features import VARIABLES, SITES

BOUNDARY = pd.Timestamp("2026-06-01")
END = pd.Timestamp("2026-11-26")
HOUR = pd.Timedelta(hours=1)
KEYS = ["location", "lead", "time"]


def screened(frame, gap):
    if gap not in (0, 7, 14):
        raise ValueError("Invalid gap")
    hours = int((END - BOUNDARY) / HOUR)
    if (
        len(frame) != 42 * hours
        or frame.duplicated(KEYS).any()
        or set(frame.location) != set(SITES)
        or set(frame.lead) != set(range(1, 8))
        or not frame.time.isin(pd.date_range(BOUNDARY, periods=hours, freq="h")).all()
    ):
        raise ValueError("Incomplete panel")
    # Earliest nominal source hour among the 24 inputs. Gap is in whole days
    # after the validation interval and before this nominal source hour.
    first = frame.time - 23 * HOUR - pd.to_timedelta(frame.lead, unit="D")
    x = frame[first >= BOUNDARY + pd.Timedelta(days=gap)].copy()
    if (
        not np.isfinite(x[[*VARIABLES, "a0", "a2", "a3", "f0", "f1", "f2", "f3"]])
        .all()
        .all()
    ):
        raise ValueError("Nonfinite panel")
    return x


def comparison(x, j):
    raw = x["f" + str(j)]
    if j == 1:
        return raw
    ai = x["a" + str(j)]
    if j == 3:
        return ai.mask((x.location == "Karasabai") & x.lead.isin([5, 6]), raw)
    return ai


def results(frame):
    groups = []
    for gap in (0, 7, 14):
        x = screened(frame, gap)
        for j, v in enumerate(VARIABLES):
            raw = x["f" + str(j)] - x[v]
            ai = comparison(x, j) - x[v]
            report = x[KEYS].assign(
                raw=raw.abs(), candidate=ai.abs(), raw_sq=raw**2, candidate_sq=ai**2
            )
            stats = report.groupby(KEYS[:2]).agg(
                n=("time", "size"),
                first=("time", "min"),
                last=("time", "max"),
                raw_mae=("raw", "mean"),
                candidate_mae=("candidate", "mean"),
                raw_rmse=("raw_sq", "mean"),
                candidate_rmse=("candidate_sq", "mean"),
            )
            for k in ("raw_rmse", "candidate_rmse"):
                stats[k] = np.sqrt(stats[k])
            groups.append(stats.reset_index().assign(gap_days=gap, variable=v))
    return pd.concat(groups, ignore_index=True)


if __name__ == "__main__":
    out = results(weather(sys.argv[1]))
    out.to_csv(Path(sys.argv[2]), index=False, float_format="%.6f")
    for (gap, v), g in out.groupby(["gap_days", "variable"]):
        print(
            gap,
            v,
            g.n.sum(),
            *(
                round(np.average(g[k], weights=g.n), 5)
                for k in ("raw_mae", "candidate_mae")
            ),
            int((g.candidate_mae < g.raw_mae).sum())
        )
