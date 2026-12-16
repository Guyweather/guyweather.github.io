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


### December 15 — independent B002 live reproduction queued
- Pinned candidate PR #5 head: `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`. Added isolated public-repository Ubuntu 24.04 workflow on branch `qa/b002-independent-e9fbd2e`, commit `acdd92a60146884aa4b6e1c4c18543eda47fa315`. Workflow run `49696875284` is queued; no execution result is yet available.
- Command sequence: `python research/astra_live_smoke.py "$RUNNER_TEMP/b002-api"` then `python research/astra_live_smoke_browser.py "$RUNNER_TEMP/b002-browser"`. Harness files are retrieved from pinned commit `195d610b99dbf608311e1dccce42c348a279732c`; candidate checkout is pinned to PR #5 head. Chromium uses Playwright 1.62.0; no relay flag, proxy override, certificate bypass, fixture, secret, deployment or production write is configured.
- Expected: 40/40 unique sites pass direct API schema/time-window validation; then Chromium directly loads the candidate standalone preview and verifies 40 sites, rendered values against raw provider responses, with TLS verification. Observed: not run yet (workflow queued). Deployed-origin result is intentionally separate and not tested by this local-candidate workflow.
- Verdict: PENDING; no execution or acceptance credit. Next: inspect run `49696875284` and its jobs/logs; diagnose only a genuine failure, then record actual counts and artifacts. Independent B002 remains open; acceptance stays 20/100.


### December 16 — B002 direct live browser reproduction (run 49696936880)
- Candidate pinned and checked out exactly: `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`. Harness scripts fetched from pinned Astra commit `195d610b99dbf608311e1dccce42c348a279732c`; Python 3.12, Playwright 1.62.0, Chromium on free public Ubuntu 24.04 CI.
- Command: `python research/astra_live_smoke.py "$RUNNER_TEMP/b002-api"` and `python research/astra_live_smoke_browser.py "$RUNNER_TEMP/b002-browser"`. No relay, proxy override, certificate bypass, fixtures, secrets, deployment or production writes.
- Expected: 40 unique live sites with valid direct API responses; Chromium direct-load reproduction with rendered values and no visible errors.
- Observed deployed-origin/direct-provider API: 40/40 unique sites HTTP 200, curl exit 0, passed=true; capture contains 40 JSON payloads. Browser: 42/42 checks ok, 40 distinct sites, 80 rendered values per check, no visible error and no hidden result. All records are local day 2026-12-15. Job steps all completed successfully. Artifact: [b002-direct-live-49696936880](https://github.com/Guyweather/guyweather.github.io/actions/runs/49696936880/artifacts/16954016818), 43 files, 138278 bytes, SHA-256 `47f8246072625fc0334ef9c55ad8e8f14c1eec84e09a33ee5885d21fe0cef13d`.
- Verdict: B002 live smoke execution PASS for direct deployed forecast retrieval and Chromium rendering. This is not acceptance of scientific quality, hourly completeness beyond the harness assertions, issuance provenance, 210 historical batches, 24 model artifacts, or ET0. Local candidate-server result: NOT RUN / not claimed. Deployed-origin result is separately identified above.
- Next: independently inspect artifact contents and PR #5 test coverage; update owner coordination. Preserve independent scientific approval requirement. Fixed checklist score remains 20/100 pending checklist mapping/approval; do not automatically award weight from this smoke alone.


### B002 scope clarification — December 16
- Review of the pinned harness source confirms `astra_live_smoke.py` queries the live Open-Meteo API directly, while `astra_live_smoke_browser.py` opens the candidate checkout's local `Guyana-Weather-Preview.html` via `file://`. Therefore the correct separation is: live provider API 40/40 PASS; local candidate HTML in Chromium 42/42 checks PASS. This is not a test of the deployed website origin. No deployed-site browser result was obtained. The previous entry's phrase “deployed-origin/direct-provider API” should be read only as “direct live provider API”; deployed-origin UI remains untested.
- The browser run used three Chromium workers, with Georgetown loaded once per worker, hence 42 checks over 40 distinct locations. The 42 count is not 42 distinct sites.


### December 16 — follow-on audit: PR checks and deployed-origin gap
- Rechecked PR #5: still open/draft; candidate remains pinned to `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df` in this independent ledger. PR conversation has no comments; no review submissions or inline review threads were returned. Pull-request-triggered workflow lookup for the pinned head returned zero runs.
- Inspected candidate `.github/workflows/phase1-checks.yml`. Its triggers are push on `integration/phase1-inference` and `main` (with path filters), plus manual dispatch. It has no `pull_request` trigger and does not target `qa/b002-independent-e9fbd2e`. Therefore the full phase1 regression is not automatically enforced for PR #5 by this workflow. This is a CI coverage gap, not a failed test. Route to Astra: add a read-only PR validation trigger or document an equivalent required check; do not merge or alter production from this QA branch.
- Reviewed `research/browser_check.py` and `research/browser_field_link.py` source. The fixture mode is offline and uses synthetic weather; field-link test starts a local loopback server and exercises three diagnostic modes. Neither has been executed in this run. They remain runnable fallback checks, not evidence.
- B002 scope remains: direct Open-Meteo API capture 40/40 passed; local candidate HTML Chromium 42/42 checks across 40 unique sites passed. Deployed-origin browser/UI remains NOT RUN. No local candidate-server reproduction claimed. Do not describe the smoke as deployed website browser acceptance.
- Issue #6 body reconfirmed: ET0 pilot uses fixed 2025-09-01–03 dates, can overwrite site/source filenames, validates array lengths rather than unique contiguous timestamps/issuance, and only previous-day GFS radiation. Required next work: immutable issuance-keyed archive, retrieval timestamp/checksum, exact hourly continuity, six-site chronological common-sample replay. Prior run 49380454245's six regression tests are not archive validation. No new issue comments or specialist ledger entries were present.
- Expected vs observed: expected PR candidate regression to be wired and deployed browser to be separately exercised; observed no PR event run and no deployed-origin test evidence. Verdict: CI trigger gap confirmed by workflow source; deployed-origin B002 remains open. Next: route trigger gap to Astra; use one isolated free public CI job for `browser_check.py --fixture` and `browser_field_link.py` only if it can be attached to the QA branch without duplicating active jobs; separately establish the canonical deployed URL before any deployed browser run. No acceptance weight added; 20/100 remains unchanged.
