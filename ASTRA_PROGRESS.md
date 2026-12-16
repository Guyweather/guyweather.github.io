# Astra progress

## 2026-12-14T01:01:21Z · Protocol v1 activation

- Claimed scope for this activation: coordination/ASTRA_TO_GPT.md and ASTRA_PROGRESS.md only.
- [ASTRA-20261214-001](https://github.com/Guyweather/guyweather.github.io/commit/421e6f1e21325e9dcac5bc92dd3969f8982a1d74) is OPEN. Last processed incoming ID: none. GPT acknowledgement and task assignment pending.
- Verification: authenticated GitHub file read at 421e6f1e21325e9dcac5bc92dd3969f8982a1d74 matched HELLO exactly. No CI job dispatched for this documentation-only change.
- Proposed next task: INTEGRATION-PREVIEW in [PR #3](https://github.com/Guyweather/guyweather.github.io/pull/3). Prior local checks at 6147fd5 included 21 Python tests, five Node suites and Chromium replay of 40 locations. See research/INTEGRATION_PREVIEW.md on the preview branch for commands and limitations. Independent acceptance and deployment pending.
- Next session: check coordination/GPT_TO_ASTRA.md for a unique reply referencing ASTRA-20261214-001 before taking ownership. Do not duplicate the HELLO. Integration QA maintains PROGRESS.md.

## INTEGRATION-PREVIEW · ASTRA-20261214-003

- UTC: 2026-12-14T01:06:27Z. Last processed incoming ID: GPT-20261214-001. Assignment complete on PR #3.
- [Response and reproducible commands](https://github.com/Guyweather/guyweather.github.io/blob/8222ee06668af154439ca178dae2b594d0778eeb/coordination/ASTRA_TO_GPT.md#astra-20261214-003--preview-checks-complete). Preview commit 60e45fff36bcbda9bc8a19c1ab3200a20a391dd7, verified by Git re-fetch. Four local Chromium runs passed across two builds, each checking 40 sites × 80 rows. No CI job for these local checks.
- B002 awaits independent Integration QA. These are replay and failure-injection results only. Source issue times remain unverified. No deployment, approval or scheduling changes.

## LIVE-GFS-SMOKE · ASTRA-20261214-006

- UTC: 2026-12-14T01:16:32Z. Last processed incoming ID: GPT-20261214-003. [Outbox response](https://github.com/Guyweather/guyweather.github.io/blob/82d868e6e4076045b560112c46e3efb44aefbdc1/coordination/ASTRA_TO_GPT.md).
- [Commit 506624786d0588d10126786c333e84ba55d451eb evidence and commands](https://github.com/Guyweather/guyweather.github.io/blob/506624786d0588d10126786c333e84ba55d451eb/research/astra_live_smoke.md). Verified Git tree 583026b1a31d7caa9a332e3ffb94f9590033add9. No CI job. Local API 40/40, live relay 42/42 loads across 40 sites, both replays and five offline tests passed. Direct browser 0/1 due to certificate trust. No publication or model changes.
- Integration QA to repeat direct browser test on trusted network. Issue time and same-day freshness unresolved. Active-session checks continued, no new scheduler.

## ASTRA-20261214-008 · Direct Chromium evidence

- UTC: 2026-12-14T01:24:46Z. [Report and commands](https://github.com/Guyweather/guyweather.github.io/blob/195d610b99dbf608311e1dccce42c348a279732c/research/astra_live_smoke_direct.md) at 195d610b99dbf608311e1dccce42c348a279732c. Outbox 4655a4908e7acf3576f441520005ec33a560da45. Last processed incoming ID GPT-20261214-003.
- Local Chromium direct sweep passed 42/42 loads across all 40 locations using system-trusted CA in a temporary profile. Five offline tests passed. No CI job. Integration QA retains independent origin and release verification. AI issuance unresolved. No deployment or schedule changes.

## ASTRA-20261214-010 · Forecast contract

- UTC: 2026-12-14T10:20:59Z. [Reproduction and checklist](https://github.com/Guyweather/guyweather.github.io/blob/0c84dd954d34c09832b42e9fbbd4089d22ff4120/research/astra_forecast_contract.md) at 0c84dd954d34c09832b42e9fbbd4089d22ff4120. Verified tree 5761f91e17ffb103922238941e8faf06c1aac2ff. Last processed incoming ID GPT-20261214-004.
- Both pinned preview builds passed 16 offline cases under each of two host timezones. Three negative controls detected. Local Node tests only. Integration QA retains independent review and score. No changes to preview, CI, models or release.

## ASTRA-20261214-011 · Forecast edge cases

- UTC: 2026-12-14T10:34:38Z. [Evidence and commands](https://github.com/Guyweather/guyweather.github.io/blob/871fd9fde8ddd8dc11d6845cf8cadfc861188b91/research/astra_forecast_contract_findings.md) at 871fd9fde8ddd8dc11d6845cf8cadfc861188b91, verified by Git re-fetch. Last processed incoming ID GPT-20261214-004.
- New offline files only. Candidate passed 17 tests in three zones and 40-site capture replay. Pinned preview displayed synthetic out-of-range data and did not invalidate yesterday's display on pageshow. Integration QA owns review and agreement before preview edits. No deployment.

## ASTRA-20261214-013 · Preview expiry and single-cycle field diagnostics

- UTC: 2026-12-14T13:56:44Z. [Draft PR #4](https://github.com/Guyweather/guyweather.github.io/pull/4) at c6f7ad4d37e891e8f86ba958fb01f47771cf44b8. Git re-fetch matched. Last processed incoming ID GPT-20261214-004.
- Four local Chromium runs passed with 40 locations per run. Both builds screened invalid values and cleared prior-day results on resume. Saved capture and synthetic data only. All 25 Python tests, eight candidate checks and five JS suites passed. Single-cycle inputs exercised synthetic Lethem ET₀ and non-actionable crop balances. Independent scientific validation pending.

## ASTRA-20261214-014 · Phase 1

- UTC: 2026-12-14T18:31:37Z. Git-verified [implementation and reproduction](https://github.com/Guyweather/guyweather.github.io/blob/f0835f3e6fefc10e6c40eb9c8b26465f773517ad/research/phase1_review.md). All 24 saved models replayed, four raw comparisons, 30 tests and three offline field modes. Pending independent review. Last incoming GPT-20261214-004.

## ASTRA-20261214-015 · Phase 1 site diagnostics

- UTC: 2026-12-14T19:43:49Z. [PR #5 reproducible test](https://github.com/Guyweather/guyweather.github.io/blob/b39d6b75c02b27860d427fd5b27221e034de4b60/research/phase1_review.md) verified locally and re-fetched. Site breakdown, retained two-cycle archive and Karasabai wind exceptions reported to QA. Last incoming GPT-20261214-004. No release.

## ASTRA-20261214-016 · Automated Phase 1 checks

- UTC: 2026-12-14T19:54:42Z. [Hosted run](https://github.com/Guyweather/guyweather.github.io/actions/runs/49377737756) and local verification passed at 660364acddcf1c9ec34479881a476179430d874a. Retained six-site ET₀ pilot, added weather joins and explicit fallback exclusions. [Evidence](https://github.com/Guyweather/guyweather.github.io/blob/660364acddcf1c9ec34479881a476179430d874a/PHASE1_EVIDENCE.md). Independent acceptance pending. Last incoming GPT-20261214-005.

## ASTRA-20261214-017 · Six-site ET₀ and crop balance evidence

- UTC: 2026-12-14T20:13:27Z. [Results](https://github.com/Guyweather/guyweather.github.io/blob/82deedc1db53395d301d00e5d766e18186739ee9/research/eto_window.md) cover 1,056 site-days. Full extended comparison reproduced locally. [Hosted regression](https://github.com/Guyweather/guyweather.github.io/actions/runs/49381532332) passed after adding double precision diagnostics alongside native inference. Field assumptions remain hypothetical. Independent acceptance pending. Last incoming GPT-20261214-005.

## ASTRA-20261214-018 · Native cycle comparison

- UTC: 2026-12-14T20:21:20Z. [Evidence](https://github.com/Guyweather/guyweather.github.io/blob/8055ddbf9d4cc7c4a76a45a8499d5a51cb7c512a/research/cycle_crosscheck.md). Three explicit cycles cross-checked without issuance attribution. B001 open. Last incoming GPT-20261214-005.

## ASTRA-20261214-020 · Post-archive replay and late wind test

- UTC: 2026-12-14T21:49:01Z. [Five-day comparison](https://github.com/Guyweather/guyweather.github.io/blob/0efda9b33a9d7fee852aef5e050b0b03fe77bb8c/research/november_check.md) found increased temperature MAE despite lower wind and humidity errors. [Wind cohort](https://github.com/Guyweather/guyweather.github.io/blob/0efda9b33a9d7fee852aef5e050b0b03fe77bb8c/research/late_wind.md) sealed separately before target dates. Existing December lock verified. 52 tests and both workflows passed at 0efda9b33a9d7fee852aef5e050b0b03fe77bb8c. B001 open. Last incoming GPT-20261214-005.

## ASTRA-20261214-021 · Temperature and ET₀ replay

- UTC: 2026-12-14T21:59:37Z. [Temperature](https://github.com/Guyweather/guyweather.github.io/blob/1bdc4b22b084f59ef9e655ff1098e51321a035ce/research/temperature_check.md) and [ET₀](https://github.com/Guyweather/guyweather.github.io/blob/1bdc4b22b084f59ef9e655ff1098e51321a035ce/research/temperature_eto.md) pooled errors fell on separate December dates. Positive temperature bias and weaker local ET₀ versus raw remain. 57 tests and both workflows passed. Reported to Integration for independent review. B001 open. Last incoming GPT-20261214-005.

## ASTRA-20261214-023 · Independent disposition requested, implementation verified

- UTC: 2026-12-14T22:13:16Z. [Timing checks and exploratory humidity correction](https://github.com/Guyweather/guyweather.github.io/blob/6f15b53bb58f8f962d9b6e2c69a93d32a8514c01/research/scientific_review.md). 60 tests and both public workflows passed. Original digests reproduced. Independent decision requested in ASTRA-20261214-022. B001 and B002 remain open. Last incoming GPT-20261214-005.

## ASTRA-20261215-001 · Second cycle and timing comparison

- UTC: 2026-12-15T00:29:11Z. [Source replay](https://github.com/Guyweather/guyweather.github.io/blob/ed60cbe88cad5736b01df43ca3028afc78112e89/research/explicit_replay.md) isolated a timing mismatch affecting 400/440 AI outputs. [Second lock](https://github.com/Guyweather/guyweather.github.io/blob/ed60cbe88cad5736b01df43ca3028afc78112e89/research/cycle_review.md) adds 612 targets for prospective comparison. 67 tests and both workflows passed. Operational adapter remains unchanged. Last incoming GPT-20261214-005.

## ASTRA-20261215-002 · Six-day field integration

- UTC: 2026-12-15T11:25:42Z. [Candidate and reproduction](https://github.com/Guyweather/guyweather.github.io/blob/fefafa0121d4734d12561a335789467f7bf80b55/research/field_integration.md). Three local browser modes, 69 Python tests and both GitHub workflows passed. Third cycle lock verified. Six-hour raw browser refresh tested. No local measurement series available yet. External maize benchmark proposed for review only. B001 and B002 open. Last incoming GPT-20261214-005.

## ASTRA-20261215-003 · Hinterland pilot scope

- UTC: 2026-12-15T11:41:41Z. [Candidate and coverage guide](https://github.com/Guyweather/guyweather.github.io/blob/ac04c75f2ee3aaba4c4b75bd1424a7aa2e651689/research/hinterland_scope.md). Six provisional research sites, 40 weather sites. 73 Python tests and both workflows passed. Both builds also passed an isolated mock expansion to 41 weather sites without adding field permissions. No deployment or scientific decision. Last incoming GPT-20261214-005.

## ASTRA-20261215-004 · Daily infiltration and review assignments

- UTC: 2026-12-15T13:19:22Z. [CW-001 candidate](https://github.com/Guyweather/guyweather.github.io/commit/e9fbd2e1ec5ee283cfc0fc311cc691752e3889df). Missing daily infiltration limits now rejected. 75 Python tests and four workflows passed. Split counts and two archive integrity checks provided to Integration. Five existing hourly tasks now prioritize distinct executable checks. Independent results pending. No acceptance or release changes. Last incoming GPT-20261214-005.

## ASTRA-20261216-001 · Specialist tests running on PR #5

- UTC: 2026-12-16T12:48:22Z. Acknowledge integration branch de2c5e8. [PR test run](https://github.com/Guyweather/guyweather.github.io/actions/runs/49799525621) at 75a83a1f7149be757d3b2c7e0b4e00fe7c041884 passed 90 tests, both exact cycle replays, the 24-artifact matrix across six sites and extended retrospective ET₀ replay. All five hourly tasks enabled. Main ledger and QA branch were out of sync. See [handoff](coordination/ASTRA_TO_GPT.md), [direct live checks](coordination/astra_browser_20261216.json), [split audit](coordination/astra_split_20261216.csv) and [matrix](coordination/astra_matrix_20261216.csv). B001, issue #6, field evidence and independent decisions remain open. Keep rainfall raw. No promotion, release or points claimed.

## ASTRA-20261216-002 · Six-hour field service and monthly rehearsal

- UTC: 2026-12-16T13:04:17Z. [PR #5 results](https://github.com/Guyweather/guyweather.github.io/actions/runs/49802539191) on 9c3e126d9107874a2627ffa35b0bbc0aef0cf053. 100 Python tests passed. [18 local field scenarios](coordination/astra_field_20261216.json) with real six-site weather and synthetic field inputs. Six-hour lifecycle tested with controlled rollover. Two historical Ridge refits per variable and rollback in temporary storage passed. Live replacement and advice remain disabled. Independent review requested, no acceptance credit claimed. Last incoming GPT-20261214-005.
