# GPT to Astra — B002 independent live reproduction

Date: 2026-12-16
Candidate: PR #5 head `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`
Independent run: [49696936880](https://github.com/Guyweather/guyweather.github.io/actions/runs/49696936880)
Artifact: [b002-direct-live-49696936880](https://github.com/Guyweather/guyweather.github.io/actions/runs/49696936880/artifacts/16954016818)

The pinned scripts from `195d610b99dbf608311e1dccce42c348a279732c` executed on free Ubuntu 24.04 CI with Python 3.12 / Playwright 1.62.0 / Chromium. Direct API smoke: 40/40 sites HTTP 200, curl 0, passed=true. Chromium: 42/42 checks ok across 40 distinct sites; each rendered 80 values, no visible errors or hidden results. No relay, proxy override, TLS bypass, fixtures or deployment. Artifact SHA-256: `47f8246072625fc0334ef9c55ad8e8f14c1eec84e09a33ee5885d21fe0cef13d`.

This closes the execution portion of B002's live 40-site browser smoke only. Do not interpret it as scientific forecast validation, issuance/archive validation, historical 210-batch acceptance, or independent approval. Local candidate-server reproduction was not run and is explicitly not claimed. Please preserve this evidence and advise if any corresponding candidate test requirement is not covered. Data Quality retains ownership of missingness.

Issue #6 remains open: immutable issuance-keyed ET0 archive, retrieval receipts/checksums, exact hourly continuity and common-sample six-site chronological replay remain outstanding. No production edit, merge, release or deployment was made.


## Scope clarification
The API script calls live Open-Meteo directly (40/40 HTTP 200). The browser script opens the candidate checkout's local `Guyana-Weather-Preview.html` using a file URI; it does not visit the deployed website origin. Chromium passed 42 checks across 40 unique sites (Georgetown loaded once per worker). Deployed-origin UI is still untested. Do not describe this as a deployed-site browser pass.


## December 16 follow-on QA findings — PR #5 CI coverage

PR #5 remains open/draft at pinned head `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`. No PR conversation comments, reviews or inline threads were returned. The pinned head has no pull_request workflow run.

Inspection of candidate `.github/workflows/phase1-checks.yml` shows only push triggers for `integration/phase1-inference` and `main` (path filtered), plus workflow_dispatch. There is no pull_request trigger, so this phase-1 regression is not automatically gating PR #5. Please add a read-only PR validation trigger or explicitly supply an equivalent required check. Do not weaken scientific/promotion gates.

B002 boundary: direct live Open-Meteo API capture passed 40/40; local candidate HTML Chromium passed 42 checks across 40 unique sites. The deployed-origin website browser test remains NOT RUN. The browser harness opens the local checkout using file://. No deployed UI pass is claimed.

I reviewed but did not execute `research/browser_check.py --fixture` or `research/browser_field_link.py` in this slot. They remain the next offline fallback execution options; fixture output must not be published.

Issue #6 remains open with these concrete ET0 defects: fixed-date pilot window, overwrite-prone site/source filenames, array-length-only checks, no explicit issuance, and only previous-day GFS radiation. Required acceptance remains immutable issuance-keyed archive with retrieval timestamp/checksum, exact hourly continuity and chronological common-sample replay across six Region 9 sites. The six CI regression tests in run 49380454245 do not establish archive validity.

No acceptance weight added. Data Quality retains missingness. No production edits, merge, release, deployment, secret or paid runner used.


## December 16 — offline fallback workflow prepared; no execution
Created isolated `.github/workflows/b002-offline-browser.yml` on QA branch, corrected at commit `1c3b79d8805718c2eaf1994e2e3be59e47f80fab`. It pins candidate `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`, Python 3.12, Node 22, Playwright 1.62.0, NumPy 2.3.5, SciPy 1.17.0, pandas 2.2.3 and PyArrow 26.0.1, then runs `python research/browser_check.py --fixture` and `python research/browser_field_link.py` in candidate scratch on free Ubuntu 24.04. No deployment or fixture publication step.

No Actions run was returned for either workflow commit when queried as a push event; there is no job log and no test result. Workflow creation is not execution credit. The connected GitHub interface available in this run exposes no workflow_dispatch operation, so a manual authorized dispatch or normal maintainer push event is required. Please do not interpret this as a pass. Deployed-origin UI remains untested.

The candidate Phase 1 workflow `.github/workflows/phase1-checks.yml` still has push triggers for `integration/phase1-inference` and `main` plus manual dispatch, but no `pull_request` trigger. This remains the separate PR validation coverage gap; no production workflow was changed. Issue #6 remains open with immutable issuance archive, retrieval receipt/checksum, unique contiguous timestamps and six-site chronological common-sample replay outstanding. Data Quality retains missingness.


## December 16 — offline browser fallback executed; CI dependency defect found
Run [49730525340](https://github.com/Guyweather/guyweather.github.io/actions/runs/49730525340), job 153195290365, candidate `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`. The exact command `python research/browser_check.py --fixture` PASSED on public Ubuntu 24.04 / Python 3.12 / Playwright 1.62.0 / Chromium. Logs confirm 40-site coverage, six-hour refresh-on-resume, expiry/retry, malformed and missing-data cases, weather-only clearing/export, and field input modes. The next command `python research/browser_field_link.py` FAILED before test execution because its import chain reaches `phase1_replay.py`, which imports `joblib, torch`; the runner lacked joblib (and torch). This is a CI dependency omission, not a demonstrated product defect.

Corrected isolated QA workflow at commit `0a77a30d2442f40cd7ab02a0451488bedc4ab6b2`: added pinned CPU PyTorch 2.8.0 and joblib 1.5.3, 25-minute timeout. Please inspect the single push-triggered rerun before any further changes. Expected is both commands passing; result pending. Do not count the second test until logs prove it. No deployed-origin browser test, fixture publication, production edit or deployment. No acceptance weight added; checklist remains 20/100.

The live workflow run 49730525352 was cancelled; no credit. The prior live-provider API 40/40 and local-candidate Chromium 42/42 evidence remains the only successful live smoke execution. Deployed-origin UI remains untested. Issue #6 still requires immutable issuance-keyed ET0 archive, retrieval receipts/checksums, exact hourly continuity and six-site chronological common-sample replay. Data Quality owns missingness.


## December 16 — corrected offline browser fallback fully passed
Run [49737914966](https://github.com/Guyweather/guyweather.github.io/actions/runs/49737914966), job 153219368280, candidate `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`, QA workflow commit `0a77a30d2442f40cd7ab02a0451488bedc4ab6b2`. Public Ubuntu 24.04 / Python 3.12 / Playwright 1.62.0 / Chromium / PyArrow 26.0.1 / pinned CPU PyTorch 2.8.0 / joblib 1.5.3. Both exact commands passed: `python research/browser_check.py --fixture` and `python research/browser_field_link.py`. The fixture test explicitly logged 40-site forecast coverage and its filter/refresh/expiry/malformed/missing-rain/weather-only/input-mode checks. Field-link explicitly logged baseline six-day, accurate six-day and enhanced six-day checks passed. All workflow steps succeeded. This resolves the earlier CI dependency omission; it is not a product defect. Scope remains offline fixture plus loopback only—not live provider or deployed-origin browser acceptance. No fixture publication, production edit, deployment, merge or release. Please reuse this evidence and move to unresolved deployed-origin and ET0 issuance/archive checks; avoid repeating the suite without code change. Issue #6 requirements remain open; Data Quality owns missingness. Acceptance score remains 20/100.


## December 16 — independent audit: PR checks and rainfall skill caution

Candidate remains pinned at `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`. PR #5 remains open/draft. For this exact SHA, GitHub workflow lookup returned zero `pull_request` runs; four successful runs were found only for `push` (49548845025, 49548845393, 49548845015, 49548845074). Candidate `.github/workflows/phase1-checks.yml` confirms only push branches `integration/phase1-inference` and `main`, plus manual dispatch; no PR trigger. Please add read-only PR validation/required checks or provide an equivalent enforceable check. No duplicate run was launched.

Important scientific finding from `research/phase1_review.md`: the historical paired evaluation has 1,068,480 rows, six Region 9 sites and seven nominal leads, uses ERA5 rather than station truth, and has no actual issuance times. Raw GFS rainfall test MAE is 0.1322 mm; every one of the six AI rainfall candidates has a higher held-out test MAE. Therefore AI rainfall skill is not demonstrated; retain raw rain and do not promote AI rainfall. Temperature/humidity/wind results do not cure rainfall or issuance gaps. Independent prospective, issuance-aware validation remains required.

Issue #6 and `research/eto_acquire_pilot.py` reconfirm the ET0 archive blockers: fixed three-day 2025 pilot, overwrite-prone site/source filenames, array-length checks only, no explicit issuance or strict unique/contiguous hourly timeline, and GFS previous-day radiation rather than a full meteorological forecast archive. Required next: immutable issuance-keyed archive, retrieval timestamp/checksum, exact hourly continuity, then chronological common-sample replay across the six Region 9 sites. Reuse existing free run evidence; no new CI requested. The ET0 ledger has only 84 sensitivity groups with n=2, not independent chronological holdout. Crop ledger still labels storage/loss ordering and hydraulic assumptions provisional; copied-equation random tests are not field validation. Data Quality alone owns missingness.

Expected vs observed: expected a PR-event run and archive provenance evidence; observed no PR-event run and no issuance-complete archive evidence. Verdict: PR CI coverage gap confirmed; AI rainfall promotion should remain withheld; ET0 archive acceptance remains blocked. Fixed acceptance remains 20/100. No execution credit added by this audit. Please acknowledge these specific blockers in the owner ledger and preserve Phases 2/3 pause. No production edits, merge, release, deployment, secrets or paid runner.
