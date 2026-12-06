# Guyana Weather with AI — Region 9 progress
Updated December 5, 2026. AI scope: Aishalton, Annai, Karasabai, Lethem, Rupunau, Surama. All 40 website locations retain raw GFS.

Historical retrieval: **210/210 location-month batches processed (100%)** in [run 47529963723](https://github.com/Guyweather/guyweather.github.io/actions/runs/47529963723). This counts completed processing, not verified hourly coverage. Prior nationwide percentages are superseded.

| Milestone | Status |
|---|---|
| Existing website and 40 locations | Complete |
| Six architectures | Initial training workflow succeeded |
| Region 9 retrieval | 210/210 processed |
| Paired coverage and physical QC | Pending |
| 24 candidate models | Initial training succeeded; individual artifact inspection pending |
| Independent location/lead validation | Pending |
| Operational feature alignment | Pending |
| AI integration | Pending |
| Six-hour AI updates and monthly retraining | Pending |
| Operational tests | Pending |

[Training artifact](https://github.com/Guyweather/guyweather.github.io/actions/runs/47529963723/artifacts/15943989706). MLP convergence warnings require review. LSTM uses 24-hour same-nominal-lead historical forecast sequences, not a single issuance trajectory. Operational availability must be demonstrated before promotion. Days 8–10 remain raw-only. ERA5 is a reanalysis reference, not independent station observations. No AI deployment authorized until validation gates pass.

## Agricultural integration — December 6, 2026

- Isolated agricultural regression CI passed ([run 47624629772](https://github.com/Guyweather/guyweather.github.io/actions/runs/47624629772), commit `d5c478b1b79c322964cdb5bb6525fe56387b74a9`). This is a numerical regression gate, not a forecast skill or field validation gate.
- ET0: FAO-56 calculation and benchmark tests committed; elevation, radiation, complete local-day aggregation and chronological reference comparison remain pending.
- Crop water: core balance and growth-stage/root-depth regression tests committed; registry provenance, multi-day operation and field validation remain pending.
- AI: preserve initial artifacts and raw forecasts; independent paired coverage, feature alignment and per-location/variable/lead skill evidence remain mandatory.

### Integration acceptance contract (proposed; not yet enforced in code)

Every derived forecast must identify location, UTC issuance, valid time or Guyana local date, lead, variable, units, source/model version and validation evidence. Missing or nonfinite values must not silently become zero. Publish raw GFS for all 40 locations; derived products are restricted to the six named Region 9 locations. AI days 8–10 remain raw-only. ET0 requires complete daily inputs and explicit radiation source; crop water requires explicit crop/soil/initial-state inputs and validated weather drivers. Fail closed for derived products while preserving raw forecasts. Promotion requires independent chronological holdout evidence and successful integration smoke tests; numerical regression success alone is insufficient.

Next integration task: implement and test machine-readable publication gates against actual forecast payloads before connecting derived products to the website. Six-hour derived refresh and monthly retraining remain unimplemented/unverified.
