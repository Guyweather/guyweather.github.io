# December 17 follow-up · Six pilot sites

## Wind after the original comparison period

The fixed wind MLP from the original pinned archive was run on seven 00 UTC GFS issues from November 26 through December 2, 2026. Each site has seven issue dates and seven lead days. We used exactly 24, 48, 72, 96, 120, 144 and 168 hours after each issue. The 14 Karasabai day-five and day-six exclusions retain raw GFS. There was no model selection or recalibration. These dates follow the original evaluation window, but they are retrospective and may overlap other diagnostic work.

| Site | Raw wind MAE, km/h | Candidate with fallback MAE, km/h |
|---|---:|---:|
| Aishalton | 3.535 | 2.674 |
| Annai | 3.161 | 2.600 |
| Karasabai | 6.259 | 4.347 |
| Lethem | 2.580 | 4.021 |
| Rupunau | 3.757 | 2.663 |
| Surama | 4.541 | 1.987 |
| Pooled | 3.972 | 3.049 |

Error fell for 28 site and lead groups, rose for 12 and stayed equal at the two exclusions. The 294 predictions cover 78 distinct site and time pairs. Each group has only seven predictions. Dates overlap between leads. No significance, verified availability at forecast time or operational skill claim follows. Lethem needs separate review. All adjusted wind values remain withheld. The experiment does not change public forecasts, rainfall or irrigation decisions.

[Rows](wind_followup.csv) · [Retained responses](validation_retained/20261217/followup.json.gz) · GFS Seamless and ERA5 from [Open-Meteo](https://open-meteo.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The reference is reanalysis. Timestamps in the files are UTC.

## Field validation

The controlled mobile browser exercises all three modes at all six sites on the refreshed snapshot. These checks use archived weather and synthetic plots. The private [field audit](field_holdout.py) accepts an anonymized CSV with [this header](field_holdout_header.csv). Keep field files outside the repository. One row represents a complete Guyana day on a held-out plot with a constant measured root depth. Both dates use YYYY-MM-DD. Supply measured local stage lengths, a supported crop ID, depth in metres and volumetric moisture fractions averaged over the same root zone at local midnight and the following midnight. Enter efficiency and depletion as fractions. All daily water amounts are in mm. Use measured inputs or documented independent estimates and leave unsupported rows out of the analysis with a record of exclusions. Never replace missing values with zero.

The audit forces actual gross water applied, checks the supported infiltration assumptions and compares predicted end-of-day storage with measured storage and a persistence benchmark. Its errors are in mm. This diagnoses a water balance, not the best irrigation time or a causal yield benefit. The field audit cannot confer approval. No field observations are included here.

## Reproduction

From the candidate root using the existing pinned archive and dependencies, run the following offline. The last command requires actual private data.

```sh
work=$(mktemp -d)
python research/wind_followup.py "$ARCHIVE" > "$work/wind.csv"
cmp research/wind_followup.csv "$work/wind.csv"
python research/browser_field_link.py
(cd research && python -m unittest test_wind_followup test_field_holdout test_research_clock)
python research/field_holdout.py "$PRIVATE_CSV"
```
