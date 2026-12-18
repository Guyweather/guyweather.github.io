# Second explicit forecast cycle and repeatable six-hour checks

Open-Meteo GFS Seamless for the December 14 18 UTC initialization returned no data on an earlier request. The [successful response](validation_retained/20261215/20261214T18Z.json) arrived December 15 at 00:20:23 UTC. This records retrieval, not first availability. The [locked digest](validation_retained/20261215/20261214T18Z.lock.json) binds the original response files, UTC receipts, trusted training ZIP, temperature and humidity offsets and ordered predictions. No public forecasts or schedules changed.

## What is tested

- Days 1–4 use 18 through 23 UTC, December 15–18. Six sites × four days × six hours × four variables gives 576 values. Wind uses the MLP. Rain remains raw. The LSTM requires 24 uninterrupted hourly inputs at the same nominal offset, each received before its own valid time and by the decision cutoff. Day 1 at 18 and 19 UTC lacks enough timely history, so temperature and humidity stay raw then.
- Days 5–7 cover only wind at 18 and 21 UTC, December 19–21. Of 36 targets the Karasabai day 5 and 6 values remain raw. No corrections apply to days 8–10. Total across both windows is 264 LSTM, 176 MLP and 172 raw. The adjusted comparison uses the fixed November offsets on the 264 LSTM targets only.
- The 612 targets are distinct from the [earlier cycle](single_runs.md) and its [wind extension](late_wind.md). The two cycles share weather and history. They are not independent samples. Temperatures and humidity are compared before and after adjustment on the same targets. Do not count those comparisons as extra observations.
- The [timing comparison](late_wind.md) motivates testing hours 24d through 24d+5 for nominal day d. The operational adapter in forecast_features.py instead caps that day at 24d. This experiment does not loosen that rule or establish historical issue times. Independent assessment of the timing mapping is required. B001 stays open.

## Offline reproduction

Use the [pinned environment](phase1_review.md) and original trusted training ZIP. From the repository root run the following.

```sh
set -e
folder=research/validation_retained/20261215
origin=2026-12-14T18:00Z
python research/cycle_review.py "$ARCHIVE" "$origin" "$folder" verify
(cd research && python -m unittest test_cycle_review test_single test_late_wind)
```

After December 19 00 UTC and complete ERA5 availability, use the same saved reference directory as the first cycle. For wind on days 5–7 wait until after December 22 00 UTC and use the late wind reference directory. These commands validate the lock, URL, dates, receipt, locations, units and coverage before printing paired MAE, signed bias and RMSE. The value arm denotes the original candidate and the adjusted arm uses the fixed offsets. The scoring paths have only synthetic test evidence until references arrive.

```sh
python research/cycle_review.py "$ARCHIVE" "$origin" "$folder" score --references "$EARLY_REFERENCE"
python research/cycle_review.py "$ARCHIVE" "$origin" "$folder" score-wind --references "$LATE_REFERENCE"
```

## Later cycles

For later explicit six-hour UTC boundaries, use an isolated working copy of the source directory containing prior receipts. Set origin to the exact initialization. The collect mode requests only that cycle, stages it outside the final filename and validates all six sites before saving. It refuses an invalid existing receipt and never overwrites one. The freeze mode needs the latest five consecutive cycles, rejects late or inconsistent receipts and creates a new lock exclusively before the first target. Commit the evidence before the first target for external timestamp verification. Never regenerate a lock on mismatch. These are manual research commands. No automated collection or approval is implied.

```sh
python research/cycle_review.py "$ARCHIVE" "$origin" "$folder" collect
python research/cycle_review.py "$ARCHIVE" "$origin" "$folder" freeze
```
