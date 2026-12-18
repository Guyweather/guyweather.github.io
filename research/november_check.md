# Post-archive replay, November 26–30, 2026

**Keep temperature correction out of production.** The saved temperature LSTM had higher pooled mean absolute error (MAE) than raw GFS on this five-day interval against ERA5. These dates follow the November 25 end of the pinned paired archive. This retrospective test uses the previously selected models without refitting or tuning. It does not establish operational issuance, field accuracy or independent acceptance.

## Results including fallback

| Variable | Raw MAE | Candidate MAE | Candidate mean bias |
|---|---:|---:|---:|
| Temperature (°C) | 1.55210 | 1.61129 | −1.08379 |
| Relative humidity (percentage points) | 8.54742 | 6.67088 | +1.49500 |
| 10 m wind (km/h) | 4.27935 | 2.08750 | −1.70942 |
| Hourly precipitation (mm), unchanged | 0.04159 | 0.04159 | −0.03147 |

Bias is forecast minus ERA5. Each row uses 5,040 pairs across six sites, seven nominal offsets and 120 UTC hours. There are only 720 distinct site-hours per variable. Errors are dependent. ERA5 is a reanalysis proxy. The comparison uses Open-Meteo Previous Runs GFS Seamless, with no attribution to a specific historical issue time.

- [Site and offset results](november_check.csv) separate raw fallback from modeled values. The first 23 hours per sequence stay raw for temperature and humidity. The next 97 use 24 consecutive input hours at the same site and offset. Of 42 groups, temperature MAE improved in 18 and humidity in 38. Wind improved in all 40 eligible groups. Karasabai wind remained raw at days 5 and 6. Rain remained raw everywhere.
- On the 4,074 eligible temperature pairs, MAE increased from 1.50223 to 1.57545 °C. Mean bias shifted from −0.31696 to −1.49052 °C. The LSTM had negative mean bias in all 24 [Guyana local hour groups](november_temperature.csv). This is an aggregate finding and does not imply every prediction was too cold.
- For context, [35 complete five-day periods](five_day_check.csv) counted back from November 25 each had lower pooled temperature and humidity MAE with the LSTM. Each period uses its last 97 hours for comparability. The first three days of June are omitted. Historical results reuse the verified batched replay and are descriptive. These periods are not 35 independent trials.
- The [input archive](validation_retained/20261214/november.zip) contains November 21–25 control requests and November 26–30 requests, retrieved December 14. SHA256 is 7ad7556f05952da9432b804d62049e030288a623114af38be5d02e34ad8e0967. The control matched the original paired archive on all 20,160 GFS entries and all 20,160 ERA5 entries including repeats across offsets. This checks the data path over the overlap. It does not identify the cause of the cooling bias.

Use the existing frozen December predictions for follow-up. Avoid fitting a correction to these five days or retrospectively adjusting the model-selection rules. No publication, irrigation decisions, retraining or change to the B001 gate.

## Reproduction

Use the [pinned environment and original archive](phase1_review.md). The following runs offline from the repository root.

```sh
set -eo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
python research/november_check.py "$ARCHIVE" "$out/sites.csv" "$out/temp.csv"
python research/five_day_check.py "$ARCHIVE" "$out/blocks.csv"
cmp research/november_check.csv "$out/sites.csv"
cmp research/november_temperature.csv "$out/temp.csv"
cmp research/five_day_check.csv "$out/blocks.csv"
(cd research && python -m unittest test_november)
```
