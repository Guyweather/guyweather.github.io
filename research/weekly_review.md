# GFS reference evapotranspiration for six Guyana sites

## What the comparison measures

The [daily panel](weekly_eto.csv) pairs GFS and ERA5 on 1,056 distinct site-days. The [independent calculation](qa_weekly.py) rebuilds the reference from the hourly weather and radiation archives and the forecast from the raw GFS responses. The two implementations agreed within 0.000000005 mm/day at stored precision. This agreement tests computation. ERA5 is a reanalysis and supplies no field calibration.

| Site | Days | Mean absolute error, mm/day | Mean GFS minus ERA5, mm/day |
|---|---:|---:|---:|
| Aishalton | 176 | 1.209 | +1.082 |
| Annai | 176 | 0.962 | +0.801 |
| Karasabai | 176 | 0.783 | +0.534 |
| Lethem | 176 | 1.996 | +1.942 |
| Rupunau | 176 | 1.757 | +1.738 |
| Surama | 176 | 0.751 | +0.411 |
| All six | 1,056 | 1.243 | +1.085 |

Overall RMSE was 1.551 mm/day. Lethem and Rupunau warrant particular attention. The comparison cannot identify which dataset better describes field conditions. No correction was fit, selected or deployed using these results.

## Method and limits

The sample uses the Monday 00 UTC issue each week from June 1 through November 23, 2026. Each issue supplies the following Tuesday through Monday, truncated at November 24. The 26 single-run responses cover each local date from June 2 through November 24 once per site. Instantaneous observations use 04 UTC through 03 UTC the next day. Radiation and rainfall intervals end at 05 UTC through 04 UTC the next day. The [archive](validation_retained/20261217/weekly.json.gz) preserves URLs, timestamps, original bodies and checksums. GFS Seamless and ERA5 via [Open-Meteo](https://open-meteo.com/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The run identifiers document the selected historical issues. All were retrieved December 17, after the target dates. The tests do not establish what a live user would have received before each target or fix timing for the earlier AI training set. The earlier seven-offset analysis used different inputs, so its AI scores cannot be compared directly to this table. The shorter [pre-target sample](controlled_review.md) remains separate.

## Reproduction

Use the pinned training archive, existing dependencies and a new scratch directory. The calculation is offline. The acquisition helper pack_weekly.py is for a separate new download only. New retrieval timestamps will differ.

```sh
work=$(mktemp -d)
python research/weekly_eto.py > "$work/weekly.csv"
cmp research/weekly_eto.csv "$work/weekly.csv"
python research/qa_weekly.py "$ARCHIVE" --out "$work/qa.csv"
(cd research && python -m unittest test_weekly_eto test_research_clock)
```
