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

### Integration issue ledger — December 6, 10:50 Guyana time

- Integration owner: isolated AI publication contract implemented in research/publication_gate.mjs (abb8f375d0f7dd7cf40efb03932fc006f83dc903), tests in research/test_publication_gate.mjs (6edfc6a61671a9ffd2eaa415e09b9a2269844c3e). Local Node execution printed 13 publication gate checks passed. Synthetic raw 40-record array preserved by reference; default empty approvals rejects derived output. Scope, units, finite values, timestamp/lead consistency and matching model approval checked. Contract uses ceil(elapsed hours/24), provisional until actual issuance semantics confirmed. Approval evidence string is not independently authenticated; trusted manifest generation, duplicate handling, actual payload adapter and CI wiring remain required. No website deployment.
- AI owner: AI_PROGRESS.md confirms isolated skill gate and 8 local checks; pooled training still not integrated. Next export paired predictions and verify issuance alignment.
- ET0 and crop owners: existing numerical CI evidence unchanged. ETO_PROGRESS.md and CROP_WATER_PROGRESS.md returned 404 at inspected paths; next obtain actual workstream reports and integrate agricultural contracts.
- Validation owner: VALIDATION_PROGRESS.md returned 404 at inspected path; paired artifact QC still unverified. Days 8–10 archive investigation must not delay existing validation.
- CI: push workflow query for 206d0a750f259ee79f94ffc90471f79cc6ae6c0f returned no runs; existing agriculture workflow only triggers on its listed Python files. Next add Node regression job and inspect actual raw forecast schema before wiring any publication path. Six-hour derived refresh and monthly retraining remain pending.

### Infrastructure ledger — December 6, 15:53 Guyana time
- Integration owner retrieved artifact 15943989706 via GitHub connector. Local SHA256 matches published e27c85e99192d3170a5c4f1b1b0b7c1fb96a9154bf20eacf1f402f8c3ca5d723; ZIP CRC test returned None (no corrupt entries), 27 entries including 24 model files and paired.parquet. Local pyarrow, duckdb, fastparquet and polars absent. Prior offline installation failures recorded by validation owner.
- Repository metadata confirms public visibility. Added isolated standard Ubuntu runner workflow .github/workflows/artifact-audit.yml at dda5ca5cedad072160f414e3111de609a76513d9, pinned Python dependencies, read-only permissions, existing artifact download and 42-group audit. No retraining or deployment. CI execution/result pending; next inspect run and logs, fix failures, hand real metrics to validation owner. Artifact integrity does not establish model validity.
- AI and ET0 reports confirm isolated sequence and elevation safeguards; crop report still 404. All derived publication remains withheld.

### Infrastructure resolution — December 6
- CI run [47694170169](https://github.com/Guyweather/guyweather.github.io/actions/runs/47694170169), job 146223232180, completed successfully: pinned PyArrow installation, existing artifact download and actual paired-data audit all passed. No retraining. Parsed JSON directly from job logs; summary: {"groups":42,"missing":0,"extra":0}. Other audit fields: {"duplicate_rows":0,"invalid_time":0,"missing":{"location":0,"lead":0,"time":0,"temperature_2m":0,"precipitation":0,"relative_humidity_2m":0,"wind_speed_10m":0,"f0":21672,"f1":21672,"f2":21672,"f3":21672},"bounds":{"temperature_2m":0,"f0":0,"precipitation":0,"f1":0,"relative_humidity_2m":0,"f2":0,"wind_speed_10m":0,"f3":0}}.
- Validation owner: use job logs for all per-location/lead raw baseline metrics; audit is descriptive across available dates, not chronological holdout or AI skill evidence. No output artifact was uploaded; next persist machine-readable audit and verify issuance/split provenance with AI owner. Keep publication disabled. Crop report now available; paddy tests await CI. Integration owner next wire regression CI and audit output retention.

### Integration duplicate-key regression — December 6, 20:50 Guyana time
- Inspected all four owner ledgers and head e3ce7d6 (no push runs returned). Validation baseline JSON persisted; 4,272 finite evaluation pairs per group/variable, split and issuance still unverified. ET0 local-day code committed; crop paddy CI and AI prediction export pending.
- Reproduced ambiguous duplicate derived publication using Node 22.16.0: assertion actual 2 vs expected 0. Root cause filter accepted each eligible row independently. Fixed by counting eligible keys (location, variable, parsed issuance and valid time) and dropping all ambiguous candidates, retaining raw array unchanged. Local equivalent source regression printed 17 publication gate checks passed, including equivalent timestamp spelling, distinct times and raw preservation. Commits 592b4cf70d4e7cb16c30d003235755139c6163f2 and 775d622c5b49eedc7f2fdf657d2aa6c50bba512a. No real approval manifest or deployment. Duplicate policy is conservative and only applies to eligible rows. Next: wire isolated CI for committed tests, retain audit JSON as artifact, verify actual raw payload adapter and trusted approval manifest. Owner integration. Push run query for test commit: [].

### Integration CI handoff — December 6, 22:50 Guyana time
- Inspected AI, ET0, crop and validation ledgers. Validation split diagnostic exists but has no actual artifact execution; previous audit workflow lacked report retention. Updated existing workflow (27ec52fd5cf855d99d25e47e5baf598093ad35bd) to execute split_missingness against existing paired.parquet, assert row conservation, retain JSON and CSV reports for seven days and print split totals. Push run 47738254611 in progress, no result yet. No retraining.
- Added isolated agricultural/publication regression workflow (a7eabcd5eed179f1cee975241bc90cd2fe8f8bb9), public standard runner only, read-only permissions, explicit committed ET0, crop, paddy and Node gate tests. Push run query initially empty; inspect again before dispatching to avoid duplicate jobs. No test pass claimed this run.
- Three irrigation modes now acceptance requirements: baseline conditional demand, accurate measured soil water balance, enhanced additional soil properties with physical consistency. UI and scheduler not yet implemented; await crop owner data contract. Preserve raw 40 locations and withhold derived publication. Next inspect both CI runs, fix actual failures, hand split report to validation owner and coordinate mode-specific schema. Owner integration.

### Verified CI results — December 6, 23:52 Guyana time
- Audit run 47738254611, job 146363265513 completed successfully; actual split diagnostic conserved 1,068,480 rows. Training 736,848 rows, 21,672 missing per forecast variable (2.9412%); validation 152,208 rows and test 179,424 rows, zero missing forecast values. All missingness is in training; issuance alignment and leakage remain unverified. Independent audit artifact 16024094435 (8,386 bytes), SHA256 2a85783a732c6aed9e40ad9d0820688adacb6cfa949a7c34f1caa2bc398bc6cf, expires Dec 14 UTC. Validation owner should consume monthly CSV before expiry and persist scientific findings. No duplicate CI or retraining needed.
- Regression run 47738265310, job 146363296825 completed successfully; logs show 12 Python tests OK and 17 publication gate checks passed. Numerical regression only, not field validation or operational promotion. Node 20 action deprecation warning noted; future action upgrade requires compatibility check.
- Inspected all four owner ledgers; AI prediction export/issuance, ET0 radiation/elevation, crop registry and scheduler remain outstanding. Three-mode UI remains pending crop contract. No derived publication. Next: verify raw payload adapter and mode-specific input contract; coordinate actual prediction export and archive retrieval. Owner integration.

### Irrigation input contract — December 7, 02:54 Guyana time
- Inspected all four owner ledgers and latest head 95a6c51; AI tabular export helper exists, actual artifact execution/LSTM pending; crop scheduler and ET0 field inputs still pending. Prior audit/CI evidence retained.
- Added isolated research/irrigation_inputs.mjs and test_irrigation_inputs.mjs (3ab31c991931cb9b3e44f5be93d590c9ad556c10, 0e59fd500ee839103637bf46865025d173bec5d8). Local identical source executed with Node: 13 checks passed, including three valid modes and rejection of missing moisture, invalid date, percentage/fraction confusion, inconsistent retention, missing relevant groundwater depth, and out-of-scope location. No committed CI execution yet. Contract uses fractions for volumetric moisture, efficiency, porosity and organic matter; slope percent, depth metres, conductivity/infiltration mm/h, bulk density g/cm3. Groundwater relevance explicitly declared. Provisional contract pending crop owner alignment; does not validate crop registry membership, field provenance, weather, or scheduler outputs. No live UI or deployment. Next wire test into regression workflow and align schema with crop owner; preserve raw 40 locations. Owner integration.

### Irrigation regression CI wiring — December 7
- Inspected AI, ET0, crop and validation ledgers. Actual audit confines missing forecasts to January 2024 (21,672 per variable); cause and issuance provenance remain unverified. No duplicate artifact audit or retraining. AI paired export runner still pending; ET0 radiation and crop scheduler pending.
- Existing agricultural regression workflow omitted irrigation input tests and path triggers. Added both in commit 1050f175e2860f96ce24af568998f5b54044aa9b. Executed fetched validator source in isolated JavaScript runtime against the 13 committed test cases: 13/13 passed. Push CI run 47825002174 observed in progress; committed CI pass not yet claimed. Public standard runner, existing read-only permissions and concurrency preserved. Next inspect CI result and align input schema with crop scheduler; no publication or raw forecast changes. Owner integration.

### Committed regression verification — December 7, 09:50 Guyana time
- Run 47825002174 job 146648906762 completed successfully; inspected job logs for actual regression results. Input validation CI wiring verified. No publication or model promotion. Next: align crop scheduler contract and build staged UI; AI actual paired prediction export and issuance audit remain blockers. Owner integration.

### December 7 — irrigation conversion guard
- Inspected four owner ledgers. Reproduced finite area 1e308 accepted by old validator despite overflow in litres conversion; added finite area*10000/efficiency guard in ee52ee6364cc6b25c4f7976ebae42eed152649eb. Re-executed fetched source and all 15 assertions in isolated JS runtime (first harness lacked console; rerun omitted logging). Test commit dd32b5183a59e23d1ca8e8ab5822c7b79f67097c. This is a necessary numeric guard, not a bound on actual scheduler output. CI pending; integration owner to inspect run and coordinate scheduler output validation. AI actual export, issuance, ET0 radiation and crop scheduler still pending. No deployment or raw changes.

### December 7 — 13:51 Guyana time: conversion guard CI verification
- Inspected all four owner ledgers. Push run 47871070315, job 146810382409 completed successfully; inspected regression job logs. Conversion guard committed tests verified in CI. No duplicate jobs, retraining or deployment. AI actual prediction export and issuance provenance, ET0 radiation/elevation and crop scheduler remain pending; integration next align scheduler output contract and staged UI. Owner integration.

### December 7 — per-hectare conversion guard
- Inspected four owner ledgers; validation added synthetic paired metrics, actual predictions still pending. Reproduced old validator accepting area 1e-300 ha and efficiency 1e-310 despite per-hectare conversion overflow. Added independent finite 10000/efficiency guard; all 16 assertions passed in isolated JS using fetched source and equivalent assertion harness. Commits 000c65367b4dcc30198f41cc0df8831dfb93305d and 475166d2c6f5ba526781fca40abaa1132f32d17c. CI pending. Guard is necessary, not sufficient for arbitrary scheduler depths. Owner integration; next verify CI and scheduler output contract. ET0 radiation, crop scheduler, AI actual export and issuance remain pending with respective owners. No deployment or retraining.


### December 8 — actual saved-model prediction export verified
- Integration inspected AI, validation and crop ledgers; research/ET0_PROGRESS.md returned 404 and repository search for ET0 progress returned no results. ET0 acquisition run 47968354005 remains failed; owner to recover missing requests without repeating successful ones.
- AI export run 48004067864, job 147265930875, completed successfully. Inspected actual logs: original artifact digest matched; each of temperature, precipitation, humidity and wind exports has 331,632 rows and 84 groups. Artifact 16142002749 (49,574,942 bytes), SHA256 8dc1a01005c7d3c7e0b6e8c9891f0815dcf2115132c4ec6eb239ec5e69c34944, expires December 22 UTC. Validation owner: consume this existing artifact now, compare common paired rows by location/lead/split, check rainfall and issuance; do not duplicate export. LSTM and issuance provenance remain pending; no promotion.
- NOAA archive pilot run 47975990781 job 147173363443 completed successfully, artifact 16130166572 expires December 15 UTC. Validation owner must inspect actual index coverage; successful workflow is not coverage evidence.
- Next integration deliverable: staged scheduler contract/UI against fixtures; no deployment or raw forecast changes. This run verified existing CI and recorded handoff, not new implementation or field accuracy.

### December 8 — staged schedule presentation contract
- Inspected all four owner ledgers. Independent audit reports strict MAE improvement temperature 42/42, RH 42/42, wind 40/42, rainfall 0/42; issuance unverified, all 168 promotion labels blocked. Keep raw rainfall. LSTM export run 48042499199 job 147395141847 failed at Python execution after successful dependencies and both artifact downloads; AI owner to diagnose traceback and fix without retraining. ET0 owner still needs missing acquisition recovery. Crop series regression 48029557675 passed; root-zone series remains diagnostic, scheduler pending.
- Implemented fixture-only schedule presentation contract 5930c2a0a5dbc1a2d9ce446320912bc0686a35e3 and tests 745782f14234f77637d8f34d30f9f1271f7261b0. Executed identical source and assertions in isolated JS: 11 passed, including all modes, dates, zero days, units, uncertainty and fixture isolation. No live UI or CI verification yet. Contract is provisional, not full input validation or crop scheduler; requires existing irrigation_inputs validator before UI connection. Next integration: staged UI and CI wiring; crop owner align date/net_mm/reason/uncertainty/source fields. No fixture publication, raw changes, retraining or derived deployment. Ledger read via generic contents endpoint returned plain text instead of JSON; dedicated fetch_file supplied blob SHA.

### December 8 — staged schedule CI and acceptance ledger
- Inspected all four owner logs at their actual paths. AI owner fixed LSTM duplicate lead projection (0f49ffaf5f07b37583ba04b31bf6c260af4f9255); actual rerun pending. ET0 acquisition recovery remains outstanding; crop scheduler pending. Independent audit intervals wholly below zero: temperature 42/42, RH 41/42, wind 36/42, rainfall 0/42; all promotion blocked by issuance.
- Reproduced CI coverage omission by inspecting existing workflow: neither schedule path trigger nor test command present. Executed fetched staged schedule and committed assertions in isolated JS (11 checks passed). Added both trigger and command to existing free public regression workflow in 4c8b3f2f3736a3be919b6296920482a3ae20b152; push lookup {"workflow_runs":[{"id":48064172048,"name":"Isolated agricultural and publication regression","status":"in_progress","conclusion":null,"run_number":8,"jobs_url":"https://api.github.com/repos/Guyweather/guyweather.github.io/actions/runs/48064172048/jobs","logs_url":"https://api.github.com/repos/Guyweather/guyweather.github.io/actions/runs/48064172048/logs","workflow_id":443618120}]}. CI pass not yet claimed. No duplicate workflow or deployment. Next inspect CI and build staged three-mode form with input validator and fixture-only schedule adapter.

### Fixed-weight acceptance checklist (integration proposal, December 8)
Weights sum to 100; count only fully accepted items, not partial implementation. Do not change weights without documented scope revision. Scientific validation and deployment are separate gates.

| Acceptance item | Weight | State / evidence |
|---|---:|---|
| Raw 40-location forecast preservation and operational smoke | 10 | Pending full smoke |
| Historical paired data audit | 10 | Accepted: 47694170169 and 47738254611 |
| All 24 saved model exports | 10 | Accepted: 48004067864 and 48097762643; fallback flagged |
| Independent skill and issuance validation | 15 | Partial: audit 48016415116; issuance blocked |
| ET0 complete acquisition and independent validation | 10 | Partial: 47968354005 failed |
| Crop scheduler and physical/field validation | 15 | Partial: 48029557675 regression only |
| Three-mode UI, input and schedule end-to-end | 15 | Partial: isolated input and schedule tests only |
| Six-hour refresh and monthly retraining | 10 | Pending operational verification |
| Promotion gates and publication smoke | 5 | Partial: isolated gates only; no derived deployment |

Accepted weight: 20/100 under this conservative proposed checklist; not an estimate of effort expended. Owner integration maintains evidence; respective scientific owners must close their gates. No fixture publication.

### December 8 — staged controller and all-model audit
- Read all four owner ledgers; corrected crop path to research/CROP_WATER_PROGRESS.md and ET0 path to research/ETO_PROGRESS.md. All-model audit 48126334261 job 147690218934 completed successfully including pinned dependencies, audit and artifact upload; metrics and issuance not yet verified. LSTM export 48097762643 completes 24-model export gate; 1932 raw fallback rows per variable explicitly flagged. Strict accepted weight 20/100, not development effort.
- Schedule adapter alone accepts incomplete soil inputs; composed existing validator and staged adapter in 8ae99082b4cd7a4a8ee89cb6aa2d0c1085022c12, tests 7a6ac3a58afe7f438765ba6da7cc30db654d7f1d. Executed fetched source plus controller and eight assertions in isolated JS: all passed (area change, missing soil, unsupported location, nonfixture/missing weather, zero day). No operational advisory, no live form. Next integration: wire controller tests into existing CI and build progressive form. ET0 owner recover failed acquisition; crop owner scheduler; validation owner inspect all-model metrics and issuance. No deployment or retraining.

### December 8 — controller CI coverage
- Inspected all four owner ledgers. AI export and all-model audit evidence unchanged; ET0 acquisition and crop scheduler remain open. Guessed controller paths returned 404; resolved actual names from test commit 7a6ac3a58afe7f438765ba6da7cc30db654d7f1d and fetched all four modules. Reproduced missing controller path trigger and test command in existing regression workflow; added both in 0b2c8c1b10b471cda1be361257c9c96bf9c03f98. Structural assertions passed for both additions and four source files retrieved. Push lookup: {"workflow_runs":[]}. No new numerical or browser test pass claimed. Owner integration: inspect CI, build progressive form; ET0 owner recover acquisition, crop owner scheduler, validation owner issuance and all-model metrics. Strict acceptance unchanged 20/100. No deployment or retraining.

### December 10 — farmer form staging CI
- Reconciled branch integration/farmer-form-reconciled was 2 ahead, 0 behind main 5b0e1ce at inspection. Prior isolated 11 checks reported; push lookup for 6ee9fbe returned no runs. Reproduced missing path trigger and test command in agricultural-regression.yml. Added both on staging only, commit 5c7d84e83e278f2d78bb3620bb0d9e92fde2f63d; structural checks passed. Existing public-only standard runner and read-only permissions retained. CI result pending verification; do not dispatch duplicate. Owner integration: inspect push run, then browser fixture integration; no publication. Strict acceptance remains 20/100. Owner ledger reconciliation outstanding this run.

### December 13 — staging regression evidence reconciliation
- Verified run 48572540071, job 149244196452: completed successfully, regression step 5 success. Staging regression only; browser-level end-to-end and live scheduler integration remain unverified. No duplicate CI requested. Fixed-weight acceptance remains 20/100. Integration owner next: browser fixture integration and refresh/retraining orchestration; no derived publication or fixture deployment.

### December 14 — developer evidence pending independent review

[Draft PR #4](https://github.com/Guyweather/guyweather.github.io/pull/4) adds forecast screening, midnight expiry and a research input adapter. [Reproduction steps](https://github.com/Guyweather/guyweather.github.io/blob/c6f7ad4d37e891e8f86ba958fb01f47771cf44b8/research/forecast_hardening.md) cover both builds. Four local Chromium runs passed with 40 sites and 3,200 rows per run using fixtures and captured responses. Local Python tests passed 25/25 alongside eight candidate checks and five JavaScript suites. A synthetic Lethem case exercised interval recovery through daily ET₀ and crop water balance. Real archive verification, independent model skill checks and operational advice remain open. No release or acceptance change. Fixed-weight acceptance remains 20/100.

### December 14 — Phase 1 developer replay pending QA

[PR #5](https://github.com/Guyweather/guyweather.github.io/pull/5) reproduced [24 saved models and four raw comparisons](https://github.com/Guyweather/guyweather.github.io/blob/f0835f3e6fefc10e6c40eb9c8b26465f773517ad/research/phase1_replay.csv) twice against ERA5. Archived test MAE fell for temperature, humidity and wind using validation-selected models. Raw GFS had lowest rainfall MAE. Actual forecast issuance remains unverified. Thirty local Python tests and four offline browser runs passed. Three browser field exports exercised synthetic Lethem ET₀ and crop diagnostics. Independent acceptance remains 20/100. No production change.

### December 14 — site and lead diagnostics pending independent review

[PR #5 developer evidence](https://github.com/Guyweather/guyweather.github.io/blob/b39d6b75c02b27860d427fd5b27221e034de4b60/research/phase1_review.md) includes 336 grouped rows and a reproducible offline check. On archived test MAE, validation-selected temperature and humidity models improved 42/42 groups each and wind improved 40/42. Karasabai wind at nominal days 5 and 6 worsened. Raw rainfall had lowest test MAE throughout. Two-cycle expansion ZIP retained on the candidate branch. Independent acceptance remains 20/100.

### December 14 · Requested Integration QA run, B002 still open

The manual task ran in the implementation conversation. This is a technical reproduction only. No independent review, acceptance, deployment or change to the 20/100 score. [Recorded browser and offline results](coordination/b002_inline_20261214.json).

- Tested PR #3 at 60e45ff and PR #4 at c6f7ad4 in isolated checkouts. Rebuilding the standalone previews left both trees unchanged. Each passed the modular and standalone browser checks on both fixture and captured data, plus 21 and 25 Python tests respectively. GitHub returned mergeable for PRs #3, #4 and #5. No merge attempted.
- Using the [direct browser harness](https://github.com/Guyweather/guyweather.github.io/blob/195d610b99dbf608311e1dccce42c348a279732c/research/astra_live_smoke_browser.py) from each checkout root, Chromium loaded each local standalone build for PR #3, #4 and #5 (6f15b53). Each sweep passed 42/42 live loads across 40 sites with 80 rows per site, TLS verification, no replay and no clock override. The extra two loads reflect repeated Georgetown starts.
- Public https://guyweather.github.io/index.html returned HTTP 200 and matched main index.html byte for byte. Repeated the same live sweep using the public URL and its existing version-one raw forecast notices instead of the preview notices. 42/42 passed. Verified dates, times, four displayed values and three-hour rain totals against provider responses. The public preview.html and Guyana-Weather-Preview.html paths returned HTTP 404. The public homepage is the earlier version. These checks cannot establish deployed candidate behavior or predictive accuracy.
- [Phase 1 run 49405578983](https://github.com/Guyweather/guyweather.github.io/actions/runs/49405578983) job 152066735846 at 6f15b53 passed 60 Python tests and both 40-site fixture builds. [Agriculture run 49405578873](https://github.com/Guyweather/guyweather.github.io/actions/runs/49405578873) also passed. [Timing and humidity evidence](https://github.com/Guyweather/guyweather.github.io/blob/6f15b53bb58f8f962d9b6e2c69a93d32a8514c01/research/scientific_review.md) reproduced offline. B001 lacks actual historical availability. Next independent action remains Integration review of B002 and Data Quality review of B001 via the existing assignments. No duplicate CI or schedule changes.


### December 14, 22:55 Guyana time — independent CI log review
- Integration retrieved decoded job 152066735846 from [run 49405578983](https://github.com/Guyweather/guyweather.github.io/actions/runs/49405578983) for candidate 6f15b53bb58f8f962d9b6e2c69a93d32a8514c01. Logs explicitly show 60 Python tests, six strict sequence, eight candidate, 16 irrigation input, 17 publication and 11 schedule checks; both browser builds report coverage 40 and pass metadata, bounds, expiry, retry, malformed data, outage and three field modes. PyArrow 26.0.1 and Playwright 1.62.0 installed successfully. This is independent inspection of existing developer CI, not an independent live reproduction. Transitive dependencies not fully pinned; Node action deprecation warning observed. Open PRs #1–#5 remain; use #5 as consolidated candidate, no duplicate jobs or merges. No production files edited. B001/B002 remain open, score 20/100 unchanged. Next: independently reproduce live B002 on isolated branch after checking workflow timeout and public standard-runner eligibility; retain evidence, no deployment. Phase 2/3 suspended.


### Integration QA — 2026-12-15 11:54 UTC
Independent log review, run 49405578983 / job 152066735846, candidate 6f15b53bb58f8f962d9b6e2c69a93d32a8514c01: replay reports 1,068,480 rows, 21,672 incomplete (2.03%); ET0 pilot 84 comparisons but only 12 unique site-days, MAE 0.689006 mm/day. XGBoost serialized-model compatibility warning observed. These are reproducibility results, not independent scientific acceptance. B001/B002 remain open; no acceptance increment. Next: independently audit missingness by site/lead/split and reproduce live browser checks in isolated bounded free CI. No production changes or deployment authorized.


### December 16 — independent review of successor 9c3e126
- PR #5 head 9c3e126d9107874a2627ffa35b0bbc0aef0cf053; PR run 49802539191 job 153438174726 completed success; decoded checkout explicitly merges this head into c6f7ad4d (test merge 2ff0a80). Push run 49802525065 success. Earlier PR run 49799525621 job 153427737242 also completed success. No new jobs dispatched.
- Source review: check_phase1.sh invokes unittest discover -v; decoded logs show 100 tests, CW-001 missing day-two cap and zero cap, late target suppression and late LSTM history raw fallback, cycle storage continuity and no overwrite, field cycle boundary/outage and receipt clock tests all ok. Independent decision: these named regression contracts pass on successor, superseding stale specialist execution blockers; not field or operational approval. review_archives.sh checks retained SHA256, exact daily replay and complete site/date/lead grid; logs report 7392 pairs, 42 groups, 41 lower MAE, 1056 unique site-days, retrospective only. Accept retrospective coverage/reproduction as a subcheck, not issuance or field validity.
- Independently re-read run 49737914966 job 153219368280 logs: checkout exact e9fbd2e1ec5ee283cfc0fc311cc691752e3889df, 40 fixture sites and three six-day loopback modes passed. Successor developer logs show both 40-site fixture builds and three modes, stale snapshot rejection. Main PROGRESS records developer public index.html 42/42 at earlier version, preview paths 404. Independent live-origin candidate browser gap remains; no deployed candidate or release approval. No new independent execution claimed.
- Fixed weight remains 20/100: full raw operational smoke gate not closed on successor; pilot, field accuracy, prospective AI skill, sustained refresh and monthly operational retraining, and release gates remain open. Raw rainfall and days 8–10 unchanged. No production edits or deployment.
