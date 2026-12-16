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
