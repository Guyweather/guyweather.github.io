# Region 9 temperature and humidity corrections for days 2–4

**Research decision. Keep raw GFS in production.** The local Ridge correction reduced errors in the long historical replay and eight 00 UTC cycles. It increased errors on the two 12 UTC cycles that motivated this work. The issue time, dates and sampled hours differ. This does not isolate a cause.

| Mean absolute error, raw → local Ridge | Pairs per variable | Temperature °C | Relative humidity, percentage points |
|---|---:|---:|---:|
| June 1–November 25, 2026 historical test | 76,896 | 1.636 → 1.073 | 9.314 → 6.128 |
| Eight 00 UTC cycles, November 28–December 5 | 3,456 | 1.454 → 1.143 | 8.243 → 6.283 |
| Same cycles restricted to 12–17 UTC valid hours | 864 | 1.777 → 1.236 | 10.765 → 6.053 |
| Same cycles restricted to valid dates before December 7 | 2,592 | 1.355 → 1.175 | 7.502 → 6.458 |
| Two 12 UTC cycles, December 6–7, valid hours 12–17 UTC | 216 | 1.093 → 1.523 | 4.546 → 8.046 |

The previous LSTM scored 1.510 °C and 8.945 points on the final row. The new model improves humidity relative to the LSTM there but remains worse than raw on both variables. December 8–9 origins were unavailable in the earlier comparison. The two stress sets share some valid hours. Do not pool them or infer significance from repeated site-hours. ERA5 is a gridded reference. None of these checks establishes live issuance or farm outcomes.

### Procedure and exceptions

[GitHub execution](https://github.com/Guyweather/guyweather.github.io/actions/runs/50435798485) used the pinned paired archive, training on available 2024–25 rows. Each site, lead and UTC hour has a Ridge regression on standardized GFS temperature and humidity to predict residuals. Fixed penalty 24. No observed values enter prediction. January–May 2026 validation required a lower mean absolute error in every month before comparing against the historical test. All 36 site/lead/variable groups improved on both periods. Outside the training range guard or physical bounds the model returns raw, including 21 test predictions per variable. Invalid source inputs stop processing. Prior project work has examined these historical dates, so the test is not a new blind trial.

For the 00 UTC group all 36 site/lead/variable means improved, but temperature worsened for November 30 and humidity worsened for November 29–30. Monthly registry inputs were used as weather observations and predictors only. No registry coefficients were reused. For the 12 UTC group all three lead means deteriorated for both variables. Do not switch models based on these post hoc subsets. Keep the original December 15–18 lock unchanged. Evaluate the frozen candidate on additional unseen issue dates before considering any release.

### Reproduction

From this branch's research directory, obtain the [retained monthly record](https://github.com/Guyweather/guyweather.github.io/blob/75b080b4d8028c2442c77d9733c06e9640e2130b/withheld/2026-12-05-50321443300-f3dbcb94320cd39897510fc89d036f6ef2b517a16298d20e944c0c76e7030fc2.json). Run these commands with Python 3.12, NumPy and pandas.

```sh
python check_local.py
python cycle_transfer.py 2026-12-05-50321443300-*.json
python -m unittest -b test_transfer test_local_residual test_earlier
```

The standard library replay checks 432 December predictions against retained errors. Sixteen tests passed locally, including the 11 run in GitHub. Refit with pyarrow and the original training archive using `python local_residual.py training.zip`. The research workflow and public website are separate.
