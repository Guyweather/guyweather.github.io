# Why the December ET₀ comparison differs by site

On December 1–6 the largest contribution to the higher ET₀ errors at Annai, Karasabai and Surama came from the humidity substitution. The pooled wind benefit was concentrated at Lethem and Rupunau. These are exploratory findings on six days, insufficient to change any site rule. Check humidity against later independent periods before considering a change.

Each value is a change in mean absolute ET₀ error in mm/day against the ERA5-derived reference. Negative values indicate lower error. Start from raw GFS and replace temperature with adjusted LSTM temperature, humidity with LSTM humidity and wind with the existing MLP plus Karasabai fallback. Keep GFS radiation and elevation fixed. Average each variable's incremental change over all six possible orders of substitution (Shapley contributions). This accounts for interactions in the calculator. It does not identify physical causes or measure independent forecast skill.

| Site | Temperature | Humidity | Wind | Net change |
|---|---:|---:|---:|---:|
| Aishalton | −0.02118 | −0.02829 | −0.05118 | −0.10066 |
| Annai | −0.01961 | +0.19153 | +0.04885 | +0.22077 |
| Karasabai | +0.00411 | +0.16249 | −0.06805 | +0.09854 |
| Lethem | −0.07402 | −0.29896 | −0.53552 | −0.90850 |
| Rupunau | −0.07972 | −0.18502 | −0.20866 | −0.47340 |
| Surama | −0.01081 | +0.13074 | −0.08165 | +0.03828 |
| All | −0.03354 | −0.00459 | −0.14937 | −0.18749 |

The three contributions sum to the net change before rounding. This diagnostic evaluates eight combinations for each of the same 252 rows as the [ET₀ comparison](temperature_eto.md). Both endpoints and all sums are checked per row. Run from the repository root using the same pinned environment with ARCHIVE set to the absolute path of the original training ZIP.

```sh
set -e
cd research
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python - "$ARCHIVE" <<'PY'
from itertools import permutations
from unittest.mock import patch
import pandas as pd
import temperature_eto as t
import sys


# Run all eight combinations on the same days. Keep radiation unchanged.
def analyse(archive):
    models = t.load_models(archive)
    offsets = t.calibration(t.weather(archive), t.ANCHOR)
    original = t.daily_eto
    calls = []

    def capture(*args):
        calls.append(args)
        return original(*args)

    with patch.object(t, "daily_eto", capture):
        frame = t.recent(models, offsets)
    t.evaluate(frame, 6)
    assert len(calls) == len(frame) * 4
    rows = []
    for i, r in enumerate(frame.itertuples()):
        ref, base, old, new = calls[i * 4 : i * 4 + 4]
        day, raw, flux, lat, elev, source = base
        assert day.isoformat() == r.day and flux == new[2]
        ai = new[1]
        errors = {}
        for mask in range(8):
            hourly = {
                dt: tuple((ai if mask & (1 << j) else raw)[dt][j] for j in range(3))
                for dt in raw
            }
            v = original(day, hourly, flux, lat, elev, source)["eto_mm_day"]
            errors[mask] = abs(v - r.reference)
        assert abs(errors[0] - abs(r.raw - r.reference)) < 1e-10
        assert abs(errors[7] - abs(r.adjusted - r.reference)) < 1e-10
        values = [0.0, 0.0, 0.0]
        for order in permutations(range(3)):
            prev = 0
            for j in order:
                nxt = prev | (1 << j)
                values[j] += (errors[nxt] - errors[prev]) / 6
                prev = nxt
        assert abs(sum(values) - (errors[7] - errors[0])) < 1e-10
        rows.append([r.site, *values, errors[7] - errors[0]])
    frame = pd.DataFrame(
        rows, columns=["site", "temperature", "humidity", "wind", "net"]
    )
    table = frame.groupby("site").mean()
    table.loc["All"] = frame.iloc[:, 1:].mean()
    return table


if __name__ == "__main__":
    print(analyse(sys.argv[1]).round(5).to_string())
PY
```
