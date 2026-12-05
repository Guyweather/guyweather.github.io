# Guyana Weather with AI — Region 9 progress

Updated December 5, 2026. AI scope: Aishalton, Annai, Karasabai, Lethem, Rupunau, Surama. All 40 website locations retain raw GFS.

Historical collection: **0 of 210 Region 9 batches verified** (0% verified; actual cache coverage pending). Prior nationwide 28.9% is superseded. Run 4 reached Bartica and saved a 19,320,554-byte cache before its 300-minute timeout; repeated Open-Meteo read timeouts were confirmed. Preserve that cache.

| Milestone | Status |
|---|---|
| Website | Complete |
| 40-location configuration | Complete |
| Six architectures (Ridge, RF, XGBoost, LightGBM, MLP, LSTM) | Code committed; runtime verification pending |
| Region 9 data collection | Pending verification |
| QC and preprocessing | Pending |
| 24 trained candidates | Pending |
| Independent validation | Pending |
| AI integration | Pending |
| Six-hour updates and monthly retraining | Pending |
| Operational tests | Pending |

[Training code](research/train.py) now filters the six target locations and emits batch progress. LSTM uses 24-hour same-lead historical forecast sequences; operational availability and alignment must be verified before deployment. Raw fallback remains mandatory. No trained models claimed.

[Workflow runs](https://github.com/Guyweather/guyweather.github.io/actions)
