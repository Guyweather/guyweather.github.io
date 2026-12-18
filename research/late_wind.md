# Days 5–7 wind input comparison and prospective test

The [first comparison](single_runs.md) suggested that hours divisible by three might be more reproducible. We repeated the same four-variable comparison on all four UTC initialization times on August 15 and November 10, 2026, across six Region 9 sites. [Original Open-Meteo GFS Seamless responses](validation_retained/20261214/late_runs.zip) were retrieved retrospectively. The archive SHA256 is 1c22ce8fd2a0f787ae116828d632d5c5ee8f1b9faf94035253737ddfc47d80c8.

| New dates, hours 24d through 24d+5 | Exact on all inputs | Within all four diagnostic tolerances |
|---|---:|---:|
| Days 1–4 | 1,152 / 1,152 | 1,152 / 1,152 |
| Days 5–7, offsets 0 and 3 | 277 / 288 | 288 / 288 |
| Days 5–7, offsets 1, 2, 4 and 5 | 159 / 576 | 165 / 576 |

[Breakdown](late_audit.csv). Tolerances are 0.05 °C, 0.05 mm, 0.5 relative humidity percentage points and 0.05 km/h. Wind exceeded its tolerance on 384 of the 576 intervening hours. These comparisons do not establish how the provider computes intervening values or when each forecast first became available.

## Effect on the wind model

We ran the saved MLP twice per eligible row, swapping the four inputs from Single Runs for those from the training archive at the same location, valid time and nominal day. We held calendar features and coordinates fixed and excluded Karasabai days 5 and 6. No target observations were used. The [sensitivity table](wind_sensitivity.csv) gives mean and maximum absolute differences in km/h and counts changes after rounding predictions to four decimals.

Across both samples the raw wind speed matched exactly on 512/512 aligned rows. Other inputs still changed 33 of those predictions, by at most 0.083396 km/h. At intervening hours 759/1,024 predictions changed. That measures sensitivity to the input source. It cannot demonstrate a forecast improvement. No interpolation, rounding of inputs, or replacement of missing history was used.

## Separate prospective comparison

The [wind digest](late_wind_lock.json) uses the same December 14 12 UTC initialization and 20:25 UTC input cutoff as the [original test](prospective_lock.json). Its 36 values are for 12 and 15 UTC December 19–21 only. The 32 eligible MLP values use unmodified single-run features. Four Karasabai day 5–6 values retain raw wind. We evaluate paired mean absolute error against hourly ERA5 wind in km/h separately by nominal day and model, including the raw comparator for every case. ERA5 is a reanalysis proxy. This single cycle cannot establish general skill. B001 remains open. No changes to rainfall, hourly LSTM coverage, public forecasts, scheduling or acceptance.

Use the [pinned environment and archive](phase1_review.md) from the repository root.

```sh
set -eo pipefail
out=$(mktemp -d)
python research/late_audit.py "$ARCHIVE" "$out/new.csv"
cmp research/late_audit.csv "$out/new.csv"
python research/wind_sensitivity.py "$ARCHIVE" "$out/wind.csv"
cmp research/wind_sensitivity.csv "$out/wind.csv"
python research/prospective_check.py "$ARCHIVE" verify
python research/late_wind.py "$ARCHIVE" verify
(cd research && python -m unittest test_single test_late_wind)
```

After December 22 00 UTC and complete ERA5 availability, run `python research/late_wind.py "$ARCHIVE" score new_output_directory`. This checks the lock before fetching references and saves the response, source and paired results. Do not regenerate either lock on a mismatch. Only synthetic reference scoring has been tested so far.
