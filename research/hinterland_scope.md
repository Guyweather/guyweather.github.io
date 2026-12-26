# Guyana hinterland pilot and wider weather coverage

The first research cohort uses the existing six Region 9 sites in [pilot.json](pilot.json). It is provisional pending confirmation of participating communities. The pilot filter shows Aishalton, Annai, Karasabai, Lethem, Rupunau and Surama. All 40 raw forecast sites remain accessible. No pilot designation represents scientific approval. Field checks use research inputs only. The public homepage remains separate.

## Add a Guyana weather location

1. Confirm the name, region and coordinates. Add a unique entry to [locations.json](locations.json) with name, region, lat and lon. The preview assumes Guyana time and local calendar days.
2. Run the following from the repository root with the [review environment](phase1_review.md).

```sh
python research/build_preview.py
bash research/check_phase1.sh
python research/browser_field_link.py
```

3. Review both preview builds and the generated pilot module. A new weather location must remain outside the field form, research server and model publication permissions. Check live provider coverage separately before release. Test data must never enter the production registry.

## Extend decision support

A second geographic cohort needs separate evidence for forecast timing, independent skill by site and forecast lead, local crop calendars and coefficients, soil conditions and observed water balance. Keep model identifiers and evidence distinct across sites. Do not assign another site's calibration based on administrative region or proximity. The existing model cohort and archived weather order are fixed. A change to that cohort requires a matching research archive and model review.

A new crop needs a documented reference profile and tests. Sensor readings would need units, measurement depth, timestamps and quality checks. Neither sensors nor new regional models are enabled by the pilot filter. Expansion outside Guyana would also require local time, units and provider checks.
