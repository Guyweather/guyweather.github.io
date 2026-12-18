# Phase 1 evidence for independent review

Developer evidence only. The [independent audit](validation_issuance_provenance_20261207.md) found no issue column in the paired training archive. Historical forecast availability and leakage clearance remain unresolved. The added tests isolate sensitivity to the split boundary. They do not authorize scientific acceptance, deployment or irrigation advice.

Run from the repository root with the [pinned dependencies and trusted original ZIP](phase1_review.md). This command requires no network, does not change reference files and stops on the first mismatch.

```sh
bash research/reproduce_science.sh "$ARCHIVE"
```

It checks the saved archive hash before loading models, compares the generated CSVs byte for byte, reproduces the earlier ET₀ report and verifies the December forecast digests. Existing independent reviewers retain authority over scientific conclusions.

## Validation boundary

[Previous Runs](https://open-meteo.com/en/docs/previous-runs-api) specifies nominal day offsets. For a valid hour t and nominal day d, this sensitivity calculation uses t minus 23 hours minus 24d hours as the earliest nominal source hour of a 24-hour sequence. Require this hour to be at least the chosen gap after June 1 00 UTC, immediately following the validation period. Use identical retained rows for every comparator through November 25. Zero gap still excludes early June boundary rows. Exact model initialization, publication and first receipt are separate facts. None is backfilled.

Weighted mean absolute errors from the [504 group results](timing_review.csv), using the original saved models without the subsequent temperature or humidity adjustment. The two numbers in each cell are raw and candidate.

| Gap | Rows per variable | Temperature °C | RH percentage points | Wind km/h |
|---|---:|---:|---:|---:|
| 0 days | 174,426 | 1.621 / 1.055 | 9.399 / 5.721 | 3.771 / 2.201 |
| 7 days | 167,370 | 1.618 / 1.056 | 9.493 / 5.721 | 3.795 / 2.207 |
| 14 days | 160,314 | 1.629 / 1.062 | 9.550 / 5.752 | 3.829 / 2.219 |

For all three gaps temperature and RH MAE fell in 42 of 42 groups. Wind MAE fell in 40. Karasabai days 5 and 6 stayed raw. Rain stayed raw everywhere. Gaps share most observations. They are sensitivity analyses with the same ERA5 reanalysis proxy. They cannot establish actual model availability, independence of repeated targets or a new untouched test.

## Exploratory humidity correction

The previous [input comparison](eto_contributions.md) identified a humidity problem using December 1–6, so reusing those dates for development cannot independently confirm improvement. For each site and nominal lead, subtract the preceding calibration period's mean signed humidity error and clip to 0–100%. Use the same 336 calibration hours and 16-day gap as the [temperature analysis](temperature_check.md). December uses November 1–14. Keep the temperature adjustment, radiation and wind policy fixed. No station data or irrigation decisions are involved.

| Metric | Raw GFS | Before RH adjustment | After RH adjustment |
|---|---:|---:|---:|
| RH MAE in percentage points, December 1–7 | 7.688 | 6.641 | 5.511 |
| ET₀ MAE in mm/day, December 1–6 | 0.940 | 0.752 | 0.629 |
| ET₀ MAE in mm/day, 126 earlier local days | 1.253 | 0.573 | 0.549 |

[Group results](humidity_results/comparison.csv) and [November offsets](humidity_results/offsets.csv). December RH bias changed from +4.572 to −2.574 percentage points. ET₀ bias changed from −0.579 to −0.280 mm/day. Against the previous candidate, December RH improved in 37/42 groups and ET₀ in 39/42. Adjusted December ET₀ beat raw in 30/42 groups. At Annai raw site-average error remained lower (0.540 versus 0.587 mm/day). No site switches. Each of the 21 historical weeks contributes six complete local days, with shared reference data across leads.

## Prospective comparison

The [secondary RH lock](humidity_results/shadow.json) uses the existing 144 December 15–18 humidity targets from the December 14 12 UTC cycle. Day 1 keeps 36 raw values. Days 2–4 adjust 108 locked LSTM outputs with the saved six-decimal offsets and round to four decimals. The source lock, temperature lock and late wind lock are unchanged. This adds no independent observations. Report paired MAE, bias and RMSE by day against raw and the unchanged LSTM. No refitting or retrospective replacement of the lock.

Once the original [ERA5 scoring directory](single_runs.md) exists after December 19 00 UTC and reference availability, run the following offline. The value arm denotes the original locked result.

```sh
python research/temperature_shadow.py "$ARCHIVE" score original_score_directory --humidity
```

The separate [late wind comparison](late_wind.md) requires its own complete reference window after December 22 00 UTC. No elapsed date alone establishes approval.
