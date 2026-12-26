# Guyana Weather with AI
## Phase 1 evidence brief · 14 December 2026

**Decision for funders** · Continue research and independent validation. The preview remains restricted to raw forecasts. Public AI corrections and irrigation advice have no release approval.

The project now runs repeatable tests automatically on relevant changes to the Phase 1 candidate. [The first successful hosted run](https://github.com/Guyweather/guyweather.github.io/actions/runs/49376516105) exercised both browser builds, water balances and archived model comparisons. The tests can be [reproduced offline](research/phase1_review.md) with the original inputs. Automated regression and independent scientific approval are separate steps.

### What the historical comparison shows

Six Region 9 sites were assessed over seven nominal forecast offsets. Each variable has 179,424 test rows from June 1 through November 25, 2026, with repeated valid times across offsets. Models were chosen by pooled mean absolute error in the earlier validation period. The table compares test errors against ERA5 reanalysis. Lower is better.

| Variable | Raw GFS error | Selected approach and error | Site and offset results |
|---|---:|---:|---|
| Temperature | 1.619 °C | LSTM 1.052 °C | Lower error in 42 of 42 |
| Relative humidity | 9.318 percentage points | LSTM 5.690 percentage points | Lower error in 42 of 42 |
| Wind speed | 3.745 km/h | MLP 2.187 km/h | Lower error in 40 of 42 |
| Hourly rainfall | 0.132 mm | Raw GFS 0.132 mm | Raw had the lowest error in all 42 |

The wind exceptions were Karasabai on nominal days five and six. Raw wind is retained there in the candidate. The improvements describe this archive only. The archive lacks verified issue times and cannot establish the accuracy farmers would receive in real time.

[All model comparisons](research/phase1_replay.csv) · [Site and offset details](research/phase1_site_errors.csv)

### What changed for agricultural planning

The original two-day pilot has been extended to **176 complete days across all six sites**. From June 2 through November 24, 2026, AI-corrected weather inputs reduced the mean absolute error of reference evapotranspiration (ET₀) from 1.225 to 0.644 mm/day against ERA5-derived ET₀. The comparison covers 7,392 pairs over 1,056 distinct site-days. Error fell for 41 of 42 site and forecast-offset combinations. Surama at the first offset was slightly worse.

The scheduler passed 59,136 daily balance checks using recorded weather inputs and hypothetical field parameters. Field performance and irrigation savings remain unverified. This historical evaluation does not establish that each input was available at forecast time.

[Methods, uncertainty and limitations](research/eto_window.md) · [All 42 comparisons](research/eto_window.csv) · [Initial pilot](research/phase1_eto.csv)

### What must happen before release

| Decision | Evidence still needed |
|---|---|
| Enable AI corrections | Verify forecast issuance and availability, rule out leakage and confirm performance on genuinely new data |
| Issue irrigation advice | Independently validate ET₀ over a longer period and evaluate soil and crop water balances against field data |
| Release the integrated website | Reproduce the checks independently, verify deployed service behaviour and refresh cycles, and obtain final approval |

The [project checklist](https://github.com/Guyweather/guyweather.github.io/blob/main/PROGRESS.md) records 20 accepted points out of 100 at the date of this brief. It counts fully accepted milestones. The team has no verified measure of the fraction of engineering effort remaining.
