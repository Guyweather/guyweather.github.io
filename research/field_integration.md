# Local field integration and review priorities · December 15

The local research preview connects checked field inputs to archived raw GFS weather, FAO-56 ET₀, crop demand and the existing diagnostic scheduler. No AI correction or watering advice is released. The public homepage is unchanged.

## Reproduce

Use the [pinned environment](phase1_review.md), Node 22 and Chromium. From the repository root run

```sh
python research/build_preview.py
git diff --exit-code -- Guyana-Weather-Preview.html
python research/browser_field_link.py
bash research/check_phase1.sh
python research/cycle_review.py "$ARCHIVE" 2026-12-15T00:00Z research/validation_retained/20261215 verify
```

For interactive local use run `python research/local_field.py` and open the printed loopback address. Choose one of the six Region 9 sites. Check field inputs, then supply four local stage lengths. Advanced and Enhanced also require explicit starting soil data, root depth, depletion fraction, gross capacity, infiltration limit, runoff fraction and capillary contribution. Use authorized research inputs only. No field submissions are stored or sent to an external service. The separate live forecast requests location coordinates from Open-Meteo.

The December 15 00 UTC cycle was received at 11:16:41 UTC. The historical scenario uses December 16–21 Guyana days, with weather from local midnight and rain and solar intervals ending one hour later. The fixed inputs use one root depth and runoff fraction across all six days. Rain bounds equal the raw point forecast. Enhanced measurements are checked without assuming an extra calibration. The server returns a six-day research table with raw rainfall, ET₀, Kc and potential crop demand. Soil modes also show rainfall entering the soil. No scheduled irrigation dates or quantities leave the local calculation. It checks conservation for every soil-mode day. The static builds do not run a Python server or return irrigation recommendations.

The [third forecast lock](validation_retained/20261215/20261215T00Z.lock.json) adds 612 targets. There are 288 LSTM, 176 MLP and 148 raw values. Software tests do not measure forecast accuracy. The December 15 06 UTC request returned HTTP 400 during this collection and was excluded.

The preview refreshes raw GFS six hours after a successful load if visible and checks again on resume. Manual refresh stays available. At Guyana midnight results expire. This is browser refresh only. Scheduled AI collection, training, model replacement and rollback require separate operational verification. The web publication filter now also blocks Karasabai wind days 5 and 6 and temperatures outside the existing physical limits.

## Independent review priorities for December 15–18

The [fixed checklist](https://github.com/Guyweather/guyweather.github.io/blob/main/PROGRESS.md) credits only accepted milestones. This document assigns no points.

1. Integration can reproduce the 40-site live check separately from the three-mode workflow. Test saved and invalid inputs, outages, stale results and the six-hour refresh. Record the intended release origin and distinguish local builds from deployed behavior.
2. ET₀ reviewers can reproduce the [176-day archive](eto_window.md) with the original weather and flux sources and check local dates, elevation, radiation and calculation accuracy independently. Verify completeness against the agreed coverage before acceptance.
3. Crop reviewers need independent field evidence. Match dated crop stages, rainfall, water applied, soil characteristics, root depth and changes in measured moisture to the same fields. Document units, gaps and uncertainty. Compare held-out measurements with predicted changes. The 18 synthetic site and mode combinations only establish software behavior.
4. AI and validation reviewers should resolve the [timing discrepancy](explicit_replay.md) and assess leakage and skill separately. The first prospective reference window closes December 19 00 UTC. Complete ERA5 may arrive later. Do not retune against the locked results.
5. Integration must verify operational refresh and monthly retraining, promotion denial, rollback and publication behavior on a controlled release candidate before recording the corresponding points. Do not enable derived advice to satisfy a test.

The 20 accepted points plus all five remaining items outside AI issuance/skill and crop field validation total 70. At least one of those two 15-point decisions is necessary for 75. Pending decisions stay pending even when a deadline passes.


## December 16 update

Each day the model subtracts scenario runoff from raw GFS rainfall. The soil accepts at most the stated infiltration budget. Excess stays outside the root zone with no surface carryover. Irrigation can consume only the remaining infiltration budget, subject to gross capacity and efficiency. Deep percolation is accounted for separately. This daily assumption needs local validation, especially for ponding or heavy storms.

Reproduce with the commands above. The zero-infiltration regression starts with 40 mm depletion, 8 mm rain, 2 mm runoff and 5 mm crop demand. The corrected model ends at 45 mm depletion. The previous model incorrectly returned 39 mm. A seeded test checks 100 ten-day sequences. The hourly comparison independently groups the archived hours at six sites and uses the same ET₀ equation. It tests aggregation and integration only. The mobile check clears results on edits and expired snapshots. Field accuracy and production approval remain open.

## Enhanced soil screen · December 16

Use dry bulk density in g/cm³, total porosity as a volume fraction and organic matter as a dry mass fraction, all from the same soil horizon. The [University of Wisconsin soil physics notes, section II](https://soilsfacstaff.cals.wisc.edu/facstaff/hickey/Soils_523/PartI/p1_section2/) give reference particle density ranges of 2.60–2.75 for mineral material and 1.20–1.50 for organic material, and the relation between porosity and dry bulk density.

For a unit mass with organic fraction f and additive solid volumes, specific solid volume is (1−f)/mineral_density + f/organic_density. Divide the solid fraction (1−porosity) by that volume to get bulk density. Both component minima give the lower bound and both maxima give the upper bound. Endpoints are inclusive with 1e−12 relative arithmetic tolerance. This is a research applicability screen. Soils outside those component ranges or with incompatible sampling methods require local review. Do not change a measurement to make it pass. The screen has no local calibration or accuracy credit.

The old 1.25 g/cm³, 0.48 porosity, 2% organic fixture is now a negative test. The positive example uses 1.35 g/cm³ with otherwise identical inputs. Both the browser and the Python diagnostic check the domain. A blocked form must not export or calculate a schedule.
