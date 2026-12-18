# Extended Region 9 ET₀ comparison · 14 December 2026

## Results

Six sites, 176 complete local days per site, seven nominal forecast offsets. The 7,392 comparisons represent 1,056 distinct site-days. Each forecast is compared against reference ET₀ computed from ERA5 using the same FAO-56 code. These data cannot establish field accuracy or operational availability.

| Inputs | MAE (mm/day) | RMSE (mm/day) |
|---|---:|---:|
| Raw GFS Seamless | 1.2251 | 1.5309 |
| Previously selected temperature, humidity and wind models | 0.6436 | 0.8621 |
| Same with raw wind retained at Karasabai offsets 5 and 6 | 0.6433 | 0.8622 |

The fixed-model comparison reduced mean absolute error by 47.46%. The [site and lead table](eto_window.csv) shows lower MAE in 41 of 42 groups. The exception was Surama at nominal offset 1, where MAE rose from 0.6570 to 0.6639 mm/day. No selection was changed after seeing these scores. The Karasabai exception was identified on the same test period in earlier wind work, so the fallback comparison is exploratory.

| Site | Raw MAE | Fixed-model MAE |
|---|---:|---:|
| Aishalton | 1.184 | 0.650 |
| Annai | 0.980 | 0.611 |
| Karasabai | 0.740 | 0.614 |
| Lethem | 1.956 | 0.676 |
| Rupunau | 1.750 | 0.630 |
| Surama | 0.741 | 0.680 |

## Sensitivity and limits

A circular block bootstrap with 5,000 draws resampled consecutive dates while keeping all sites and offsets together. The central 95% range for relative MAE reduction was 38.84% to 54.85% for 14-day blocks. Seven-day and 28-day blocks gave 40.43% to 53.98% and 36.35% to 56.28%. These ranges describe variation within the observed period. They do not account for source errors, missing seasons, model selection or forecast availability.

Removing the first seven eligible dates left 7,098 comparisons starting June 9. Raw and fixed-model MAE were 1.2175 and 0.6192 mm/day. This boundary check cannot recover missing issue timestamps. The models were originally selected by validation MAE. The test period has now been examined repeatedly. Require a new prospective sample with explicit forecast origins before promotion.

## Source and alignment

The original [training ZIP](https://github.com/Guyweather/guyweather.github.io/actions/runs/47529963723) supplies 179,424 hourly rows, the Lethem and other site coordinates, raw rain, and ERA5 and GFS Seamless weather for June 1 through November 25 UTC. Six archived elevation responses from the [pilot](phase1_review.md) supply local elevations. Twelve [Open-Meteo](https://open-meteo.com/) responses were acquired December 14 from the ERA5 archive and GFS Seamless previous runs endpoints. Each request and response is retained in [flux.zip](validation_retained/20261214/flux.zip). The [acquisition script](fetch_eto_window.py) documents the queries. Reproduction uses stored responses, avoiding new requests.

The temperature and humidity LSTMs and wind MLP must reproduce the existing pooled weather-variable scores before aggregation. Both GFS arms use identical uncorrected radiation. June 1 is excluded because of LSTM warm-up. November 25 lacks the following UTC morning. Daily instantaneous inputs run from 04 UTC to 03 UTC the next morning. Hourly radiation and rain use intervals ending at 05 UTC through 04 UTC the next day. A nominal previous-day offset can span multiple model cycles. The comparison does not infer an issue time, use an operational approval or authorize publication.

## Water balance checks

The new test exercises 6 sites × 7 offsets × 4 crop profiles × 2 weather paths × 176 consecutive days. It checks storage continuity, conservation, gross volume, daily infiltration and application limits, and non-actionable outputs. Weather and raw rainfall are archived. Soil, rooting depth, efficiency, infiltration budget, stage lengths and rainfall bounds are hypothetical regression inputs. The crop runs are engineering checks only. No irrigation dates or rates are issued.

## Reproduction

Use the [pinned environment and original training ZIP](phase1_review.md). From the repository root run the following in Bash.

```sh
set -eo pipefail
work=$(mktemp -d)
python research/eto_window.py "$ARCHIVE" research/validation_retained/20261214/flux.zip "$work/groups.csv" "$work/days.csv"
cmp research/eto_window.csv "$work/groups.csv"
gzip -dc research/validation_retained/20261214/eto_daily.csv.gz | cmp - "$work/days.csv"
(cd research && python -m unittest test_eto_window)
```

The full replay requires the pinned ZIP. Standard test discovery checks both new archive hashes, radiation metadata and continuity, daily table reconciliation, the block sensitivity calculation and the crop balance chains without network access.
