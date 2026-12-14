# Phase 1 developer evidence · 14 December 2026

## Reproduced historical comparison

[Training run 47529963723](https://github.com/Guyweather/guyweather.github.io/actions/runs/47529963723), artifact 15943989706, SHA-256 e27c85e99192d3170a5c4f1b1b0b7c1fb96a9154bf20eacf1f402f8c3ca5d723. The replay checks this digest before extraction. Only use the original trusted archive. Joblib and legacy Torch files can execute code.

The paired table contained 1,068,480 rows. All four forecast inputs were missing on 21,672 rows in January 2024. Validation covers January through May 2026 and the test covers June 1 through November 25, 2026. Each test metric pools 179,424 rows across six Region 9 locations and seven nominal leads. These are repeated valid times across leads. The reference is ERA5 reanalysis. No station validation or actual issuance times are present.

| Variable | Raw test MAE | Lowest validation MAE model | Its test MAE | Relative MAE reduction |
|---|---:|---|---:|---:|
| Temperature (°C) | 1.6192 | LSTM | 1.0515 | 35.1% |
| Humidity (percentage points) | 9.3179 | LSTM | 5.6897 | 38.9% |
| Wind (km/h) | 3.7451 | MLP | 2.1872 | 41.6% |
| Hourly rainfall (mm) | 0.1322 | Raw GFS | 0.1322 | 0% |

All six AI rainfall candidates had higher test MAE than raw GFS. Evaluate occurrence and extremes separately before drawing conclusions about water demand. The wind LSTM had lower test MAE than the MLP, but switching after viewing test errors would bias assessment. No production selections made.

[Full results](phase1_replay.csv) include all 24 learned models and four baselines. Two runs produced identical CSV files. The script checks validation MAE, test MAE and RMSE against retained metrics with absolute and relative tolerance 1e-5. Each LSTM used 966 raw test fallbacks at sequence boundaries. A separate single-window prediction for each saved model is compared to the batch path. XGBoost emitted a serialization compatibility warning. Retain the version pin and recheck before any migration.

## Local reproduction

Tested with Python 3.12, NumPy 2.3.5, pandas 2.2.3, PyArrow 26.0.1, joblib 1.5.3, scikit-learn 1.9.1, LightGBM 4.7.0, xgboost-cpu 3.4.1, Torch 2.8.0+cpu, Node and Playwright Chromium. Set CHROME_BIN for system Chromium. Run from the branch root with ARCHIVE pointing to the original absolute ZIP path.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export FIELD_TEST_DIR="$(mktemp -d)"
python research/build_preview.py
python research/browser_check.py --fixture
PREVIEW_URL="file://$PWD/Guyana-Weather-Preview.html" python research/browser_check.py --fixture
cd research
python -m unittest discover
python test_phase1_field.py "$FIELD_TEST_DIR"
python ai_promotion.py
python ai_sequence.py
for test in test*.mjs; do node "$test" || exit 1; done
python phase1_replay.py "$ARCHIVE" "$FIELD_TEST_DIR/replay.csv"
cmp phase1_replay.csv "$FIELD_TEST_DIR/replay.csv"
```

Both builds also passed a prior 40-site capture locally. This optional capture is not included. The browser downloads a local field JSON only after input checks. Editing the form clears the link. For offline research run python phase1_field.py field.json scenario.json in research. See test_phase1_field.example() for the synthetic scenario schema. Node rechecks the same browser validator. Supply crop durations, depletion fraction, actual interval metadata, daily rainfall bounds and explicit soil scenarios for the applicable mode. The hourly rate limits the maximum daily infiltration budget. Enhanced measurements are checked for consistency without assuming uncalibrated effects. Baseline gives crop demand only. No amounts or dates are published.

## Independent review needed

Shadow.predict receives chronologically ordered forecast rows, a UTC decision time and a variable. Supply trusted local model pins scoped to site, variable and nominal lead, and independent issuance receipts to Shadow. A receipt binds the exact record to prior review. Computing one locally proves no provenance. Test pins and receipts are synthetic. No production pins or receipts are distributed. The original paired archive cannot supply B001 evidence. Missing evidence or unavailable models withhold the candidate, retaining valid raw data separately. The public rolling feed and NOAA field input are distinct sources. No AI substitution in field calculations. Check source equivalence, leakage, site and lead skill, deployed browser behavior and independent water balances before release.
