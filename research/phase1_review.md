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

## One-command offline check and site breakdown

With the dependencies above, run from the repository root on Linux.

```sh
ARCHIVE=/absolute/path/weather-training-results.zip CHROME_BIN=/absolute/path/chromium bash research/check_phase1.sh
```

Omit ARCHIVE to skip only the expensive historical replay. The script explicitly reports the skip. It checks the retained [two-cycle archive](validation_retained/20261213/expansion.zip) against the SHA-256 recorded for [run 49054524986](https://github.com/Guyweather/guyweather.github.io/actions/runs/49054524986), then checks the 720 record pairs, regressions, both offline browser builds and field exports. With ARCHIVE set it reproduces and compares both CSVs byte for byte. See prior portability warning. Inspect any numerical differences before changing expectations.

[Site results](phase1_site_errors.csv) contain one row per site, nominal previous-day lead, split and variable. Model columns are MAE, including the documented LSTM boundary fallback. The choice minimizes pooled validation MAE including raw GFS. Positive mae_reduction means lower error than raw GFS, in the variable's units. Each cell has 3,624 validation or 4,272 test hours. The held-out test period did not determine model choice.

Temperature and humidity improved in all 42 site/lead combinations on both splits. The wind MLP improved in 42 validation and 40 test combinations. At Karasabai nominal days 5 and 6, test MAE increased by 0.0612 and 0.0102 km/h respectively. Retain raw wind there pending new evidence. Raw hourly rainfall had the lowest test MAE in all 42 combinations. No new model choice was fitted to these exceptions. These are descriptive differences against ERA5 without significance testing. The two-cycle archive does not establish issuance history for the training table. Independent validation is outstanding.

## Reproduction handoff for Integration and QA

The December 14 branch includes a [local Python version list](phase1_requirements.txt) and [SHA-256 manifest](phase1_inputs.sha256). Tested locally with Python 3.12.16, Node 24.24.0, Chromium 133.0.6943.0 and Linux Bash with gzip and sha256sum. The public [Actions job](../.github/workflows/phase1-checks.yml) uses Node 22, Python 3.12 and the Chromium build from Playwright 1.62.0. For disconnected testing, pre-stage the Linux wheels, Chromium with system dependencies, Node and original ZIP on the test machine. In a clean Python 3.12 virtual environment, set WHEELHOUSE, ARCHIVE and CHROME_BIN to their absolute locations.

```sh
set -eo pipefail
python -m pip install --no-index --find-links "$WHEELHOUSE" -r research/phase1_requirements.txt
sha256sum -c research/phase1_inputs.sha256
echo "e27c85e99192d3170a5c4f1b1b0b7c1fb96a9154bf20eacf1f402f8c3ca5d723  $ARCHIVE" | sha256sum -c -
ARCHIVE="$ARCHIVE" CHROME_BIN="$CHROME_BIN" bash research/check_phase1.sh
```

Training artifact 15943989706 is available from the original workflow until 5 March 2027 according to GitHub at inspection. The per-model digests are in [the replay table](phase1_replay.csv). The original [ET₀ artifact 16131695092](https://github.com/Guyweather/guyweather.github.io/actions/runs/47976891210) and the three-day matching weather subset are retained in this branch. The full run regenerates the weather extract from the training ZIP and compares it byte for byte after decompression. Skipping the large archive still runs the ET₀ pilot from the two retained inputs.

The pilot uses Open-Meteo ERA5 and GFS Seamless previous runs at six Guyana sites for September 1–3, 2025 UTC. Only September 1 and 2 are complete Guyana days. Temperature, humidity and wind use UTC hours 04 through 03 the next morning. Shortwave radiation uses preceding-hour means ending at 05 through 04 UTC. Requested coordinates and common elevation are checked. Provider grids may differ. The reconstructed ERA5 and GFS ET₀ both use the project FAO-56 implementation, so differences measure input sensitivity. No station observations or independent ET₀ reference implementation are available in this pilot. All 84 comparisons are in the training period, span only 12 distinct site-days and have no verified issue timestamps. No AI prediction is used in this comparison.

Shadow.forecast is the policy-aware offline interface. It bypasses the model loader for rain, days beyond seven, non-Region 9 sites and Karasabai wind on nominal days 5 and 6. Shadow.predict remains a research comparison method. The public website continues to show raw forecasts only. The historical previous-day offsets do not prove the underlying GFS issuance, data availability or native grid. Never generate operational receipts from these rows. B001 stays open pending independently reconciled origin data and a prospective evaluation. B002 requires separate deployed-origin verification.

### CPU portability

Use an AVX2-capable x86-64 machine for the command-line replay. [Run 49376981458](https://github.com/Guyweather/guyweather.github.io/actions/runs/49376981458) reproduced all four variables against the original metrics, then failed the additional exact file comparison at byte 3328 of line 29, the last printed decimal of the LSTM wind validation MAE. The command now pins the oneDNN and PyTorch CPU paths to AVX2 and the math libraries to one thread. The original checked-in reference CSVs, model files, numerical tolerances and byte comparisons are unchanged. These settings apply to the replay process only.

### Diagnostic precision revision · 14 December

[Run 49380454216](https://github.com/Guyweather/guyweather.github.io/actions/runs/49380454216) exposed a recurrence at byte 3328 after CPU pinning. The reported first difference is on the final printed decimal of the wind LSTM validation MAE. The complete differing runner CSV was not retained. The underlying platform-specific cause is unresolved.

The diagnostic CSVs now use double precision for LSTM input scaling and inference using the same stored weights. The [original float32 report](phase1_float32.csv) remains the reference for the original inference path and the extended ET₀ study. For each full replay the new code runs both precisions. It verifies the original aggregate LSTM scores to absolute 1e-6, matches every predicted value to the single-window check's existing absolute 1e-4 and relative 1e-5 limits, requires identical sequence masks and raw fallback values, and checks the new metrics against the original training artifact. The byte comparisons remain in place for the new double precision reports.

Locally the largest change in a printed aggregate metric was 0.0000022 and in a grouped MAE was 0.0000033. Tabular model metrics, pooled choices and the signs of every grouped MAE reduction matched the [previous reports](https://github.com/Guyweather/guyweather.github.io/tree/41d3a96dec60279214732c50d0c6bf5b59c39558/research). No model weights, training data, deployment policy, ET₀ daily values or site recommendations changed. This is an implementation check pending independent review.
