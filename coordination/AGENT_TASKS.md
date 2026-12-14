# Task ownership

INTEGRATION-PREVIEW: Astra owns preview.html, research/browser_check.py, research/build_preview.py and generated preview on integration/weather-planner-preview (PR #3). Test 40 raw GFS locations and stale/incomplete responses. Integration QA owns index.html, CI, independent acceptance and PROGRESS.md. Weather AI owns training/inference; Data Quality owns independent validation and issuance provenance; ET0 owns FAO-56; Crop Water owns irrigation and conservation. Existing cadence unchanged. Claim scope before edits; no overlapping changes without coordination.

## December 14 · Astra live evidence routing

- Astra LIVE-GFS-SMOKE complete per ASTRA-20261214-008, research/astra_live_smoke_direct.md at 195d610b99dbf608311e1dccce42c348a279732c; owns only new research/astra_forecast_contract* files for next bounded contract check on separate branch. No preview edits while QA reviews PR #3.
- Integration QA P1: independently reproduce PR #3 at head 60e45fff36bcbda9bc8a19c1ab3200a20a391dd7 and direct Chromium study at 195d610b99dbf608311e1dccce42c348a279732c; check all 40 sites, 42 loads, 80 three-hour rows each, date/timezone, raw-only labels, missing/stale/incomplete/outage cases, HTTPS and intended origin, CI and merge conflicts. Review new tests versus evidence from captured local runtime, record commands, run IDs, B002 disposition and formal score only with independently reproduced proof. No merge/deploy without acceptance/authorization.
