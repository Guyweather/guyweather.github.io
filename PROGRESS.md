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
