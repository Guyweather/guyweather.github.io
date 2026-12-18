# Temperature correction beyond the original archive

The [plan committed before December data retrieval](https://github.com/Guyweather/guyweather.github.io/blob/3e9d9a3f36b9c029780380eeaa8b9770d773d876/research/temperature_plan.md) specified a correction for persistent temperature bias. The adjustment subtracts each site's mean LSTM error at the same nominal forecast offset over November 1–14. It uses 336 hours for each of [42 offsets](temperature_results/offsets.csv). The saved model stays frozen. All times are UTC.

## December 1–7 results

Each comparison covers the same 7,056 rows, representing 1,008 distinct site-hours across six sites repeated at seven offsets. The December inputs overlap the prior download for November 30. All overlapping series matched exactly. The preceding 23 forecast hours supply LSTM history. ERA5 is the reanalysis reference. Errors are forecast minus ERA5, in °C.

| Method | Mean absolute error | Mean signed error | Root mean square error |
|---|---:|---:|---:|
| Raw GFS Seamless | 1.4070 | −0.1987 | 1.7811 |
| Unchanged LSTM | 1.3129 | −1.0465 | 1.5247 |
| Equal blend | 1.1883 | −0.6226 | 1.4224 |
| Bias adjustment | 0.8949 | +0.4137 | 1.2013 |

The primary criterion passed. Adjusted MAE fell 36.4% versus raw and 31.8% versus the unchanged LSTM. The correction overshot on average. Raw forecasts had smaller absolute pooled bias. In [group comparisons](temperature_results/groups.csv) adjusted MAE beat raw in all 42 groups and beat the LSTM in 38. Surama at offsets 1, 3, 6 and 7 regressed versus the LSTM. The same rule was retained across all sites.

[Historical sensitivity](temperature_results/periods.csv) uses 21 non-overlapping weeks from July 2 to November 25. Each uses its own earlier 14-day calibration ending 16 complete days before the start. Adjusted MAE beat raw in 21 weeks and the LSTM in 19. The two exceptions started August 6 and 13. These periods share calibration data and are descriptive. The exploratory November 26–30 comparison excludes 23 warm-up hours and should not count as new confirmation. Its eligible adjusted MAE was 0.7016 versus 1.5754 °C for LSTM.

This shows a persistent error component can be reduced. Its physical cause is unresolved. Retrospective Previous Runs data do not establish historical forecast issuance, ERA5 availability at decision time or field accuracy. B001 remains open. No operational recalibration, deployment or change to irrigation or other variables.

## Reproduce

Use the [original training archive and pinned dependencies](phase1_review.md) from the repository root. The [new source bundle](validation_retained/20261214/december.zip) retains the November 30–December 7 Open-Meteo requests and responses. SHA256 is d158a20bb7e3e7ad386b500fc6e928a325ace26a49326db634d404cf39c9f9ac.

```sh
set -eo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
python research/temperature_check.py "$ARCHIVE" "$out/results"
for f in offsets periods groups; do cmp "research/temperature_results/$f.csv" "$out/results/$f.csv"; done
python research/temperature_shadow.py "$ARCHIVE" verify
(cd research && python -m unittest test_temperature test_november)
```

## Separate prospective test

The [secondary digest](temperature_results/shadow.json) reuses 144 temperature targets from the original December 15–18 cohort. It adds no independent observations. The first 36 stay raw. The remaining 108 subtract the same November offsets stored at six decimals from locked four-decimal LSTM outputs and round to four decimals. The original locks remain unchanged. Compare paired MAE and bias by day against raw and the unchanged model. Do not regenerate any lock.

Only after December 19 00 UTC and complete ERA5 availability, reuse the saved [original score directory](single_runs.md) with `python research/temperature_shadow.py "$ARCHIVE" score original_score_directory`. The value arm is the original locked result. The score path has been tested with synthetic references only. No additional requests or scheduled jobs are needed for this comparison.
