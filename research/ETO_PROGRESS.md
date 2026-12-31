# ET0 progress — 2026-12-06
Fetched eto.py and test_eto.py via GitHub connector (alternative to prior failed raw DNS). Locally transcribed code and executed all four existing ET0 unittest methods: OK. Example 18 returned 3.880040040741942 mm/day, Rn 13.282147070463965 MJ/m²/day. Invalid elevation 50000 reproduced TypeError due to complex pressure; added provisional physical range -500 to 9000 m; reran four tests OK and separately verified ValueError for -501, 9001, 50000. Commits 9c9d86e and aed20cd. Latest prior commit 27d3aca had no push runs returned. No live deployment.
## Issue ledger
| Issue | Evidence / attempts | Owner | Next action |
|---|---|---|---|
| Invalid elevation | TypeError reproduced; local checks passed after range guard | ET0 | Verify committed suite in CI; confirm actual site elevations |
| Local day and radiation | Not yet verified | ET0 | Implement complete 24-hour Guyana day aggregation with explicit interval-end radiation conversion |
| Historical ET0 skill | No paired radiation/elevation validation yet | ET0 + independent QC | Obtain GFS and ERA5 radiation and compare chronological holdout |
| Publication | No independent skill evidence | Integration | Keep disabled until gates pass |

## December 7 — real acquisition pilot
Local curl attempts to elevation and ERA5 archive endpoints both failed DNS (exit 6). Alternative: committed six-site three-day acquisition pilot a7f9723dadb9538d70786d4ef4305348e39090dd and public standard runner workflow a255fe71f05c4fc51d030686c0fef488a80d8742. Requests elevation, ERA5 meteorology/radiation and GFS previous-day 1–7 radiation; checks hourly length and radiation units, retains raw response and request URL, uploads partial successes and failures. Pilot dates September 1–3 2025 chosen for bounded test, not holdout skill. Initial push workflow lookup returned no runs; execution and actual data not yet verified. Next inspect CI, resolve provider unsupported variables or units if necessary, then extend to chronological holdout and aggregate complete local days. No publication, no regression rerun this session. Owner ET0.

## December 9 — verified retry acquisition
Inspected run 47976891210 job 147176362514 logs: all 18 requests received (six elevations, six ERA5, six GFS), 19 files uploaded including failure ledger; successful job. Artifact 16131695092, SHA256 3e3f7933d50b8f107054ef0a086483890980486fe1121fd18e340759d287d071, expires December 15. Pilot only, not holdout coverage. Next consume immutable artifact, verify finite values and interval semantics, aggregate complete Guyana days and compare ERA5 ET0; coordinate nominal lead provenance with validation. No deployment.

## December 13 — pilot metrics persistence
HEAD 9747e6e4683be2adf42301866bedd955c99bf00f returned no push workflows. Direct git ls-remote failed exit 128 (DNS); connector read/write succeeded. Re-executed local eto_pilot_metrics.py against retained eto_pilot_sensitivity.csv: 84 method/site/offset groups, n=2 each; cmp against retained metrics CSV exited 0 (byte identical). Committed analysis script 5cb7793af07d2da83469ce360687563d44efe0ed. Research-only radiation sensitivity uses ERA5 meteorology in both methods, not complete GFS or AI forecasts. No full regression or new reference acquisition this run. Owner ET0: recover artifact 16131695092 before expiry, persist paired pilot inputs and acquire matching GFS meteorology; independent QC owner: confirm timestamp and issuance semantics and provide common chronological AI holdout. No publication or paid jobs initiated.

## December 15 — independent isolated regression checks (pinned PR #5 head)

Pinned PR #5 head verified from GitHub API: `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df` (open, draft; not merged). Source and tests were fetched at that immutable ref through the GitHub connector, transcribed without modifying repository files, and executed in an isolated local Python directory.

| Check | Source/test blob SHA | Command | Expected | Observed | Verdict |
|---|---|---|---|---|---|
| Core FAO-56/fallback/invalid-input/elevation | eto.py `04796f2e16fb572d8d4bd186d46f0a071a77c762`; test_eto.py `e308967f7237e0850c1dd3b7b94458d1dab43780` | `python -m unittest test_eto -v` | 5 tests; Example 18 ET0 3.88 ±0.05 and Rn 13.28 ±0.15 | 5/5 pass; ET0 3.880040040741942 mm/day; Rn 13.282147070463965 MJ/m²/day | PASS (isolated copied-source execution) |
| Guyana local-day aggregation/radiation | eto_daily.py fetched at pinned ref; test_eto_daily.py `3457e63f517fdc35e1cc519db39910078115a86b` | `python -m unittest test_eto_daily -v` | Complete 24-hour local day; interval-end radiation; 8.64 MJ/m²/day; reject missing/misaligned hours | 1/1 pass; 8.64 MJ/m²/day and all rejection cases passed | PASS (isolated copied-source execution) |

Execution identifier: local isolated processes; no GitHub Actions run ID was created. The fetched implementation/test blob SHAs identify the inputs. These isolated checks do not count as execution of the complete requested command and do not validate retained archives.

### Remaining Phase 1 ET0 checks / evidence boundary

- Not run: `python -m unittest test_eto test_eto_daily test_eto_window test_phase1_eto` as a single repository-level suite. The complete retained archive and all dependencies were not materialized into this isolated directory; no result is claimed for test_eto_window or test_phase1_eto.
- Not run: `single_audit.py` or `cycle_review.py` against retained ZIP inputs. Immutable receipt, server timestamp, issuance, full-hour coverage and source checksum checks remain unverified in this execution.
- Not reconciled: all 1,056 unique site-days and seven leads in eto_window.csv. The test asserts 1,056 unique (site, day) groups; do not misstate this as 1,056 × 7 records. Reconstruct all site/lead/day rows from the retained archive and verify common chronological samples before accepting the aggregate.
- FAO-56 Example 18 is a benchmark calculation, not field validation. The six-site acquisition is pilot evidence only; ERA5 comparisons are reanalysis evidence; no field-measured ET0 validation is established.
- Next: obtain the complete immutable retained archive and dependencies through a verified free route; run the full four-module command once; run both audit scripts against exact retained receipts; independently reconstruct common chronological samples and reconcile every site/lead/day, preserving raw rainfall, issuance, days 8–10, fallback and uncertainty. Integration remains sole CI/merge authority; independent approval is still required. No issue #6 update, production edit, merge, release, paid job or fixture publication was made.


## December 15 — archive summary reconciliation and existing free CI evidence

PR #5 was rechecked through the GitHub API: head remains `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`, open and draft. No head movement or merge.

### Existing standard Linux CI (reused; no new job)

- Run `49548845025`, job `152557276457`, workflow **Phase 1 candidate checks**, head exactly the pinned SHA, Ubuntu 24.04, completed success (2026-12-15 13:16:23–13:19:08 UTC). Completed steps include dependency installation, offline-input/water-balance/preview checks, retrieval and integrity verification of the original training ZIP, reproduction of historical comparisons, and rebuilding ET0 from both original sources. This is a verified successful workflow run, but the step names alone do not prove execution of the requested four-module unittest command or either audit script; do not award that credit.
- Run `49548845074`, job `152557276187`, Ubuntu latest, pinned head, completed success; isolated agricultural/publication regression only.
- No duplicate workflow was launched.

### Independent structural/numerical reconciliation of committed summary table

Fetched `research/eto_window.csv` at the pinned PR head; blob SHA `62bffed72e45c34a9ff11f558673a9dc6e44698d`. Executed an independent in-memory parser/reconciler against the complete CSV text (no Python archive replay):

- Expected: 6 sites × 7 leads = 42 site/lead rows; 176 days in every row; 1,056 distinct site-days (not 7,392 distinct site-days); all publication flags false.
- Observed: 42 rows, exactly Aishalton, Annai, Karasabai, Lethem, Rupunau and Surama; leads 1–7; 176 days/row; all flags false. The declared 1,056 site-day count follows six sites × 176 days. The table has 7,392 site-day/lead comparisons.
- Weighted summary reconstructed from rounded group metrics: raw MAE 1.22505981, candidate MAE 0.64363820, fallback MAE 0.64326216 mm/day; pooled RMSE reconstructed from rounded group RMSE 1.53086716 and 0.86212811 mm/day. Candidate MAE is lower in 41/42 groups.
- These figures reproduce the rounded summary in `research/eto_window.md`; because the CSV contains rounded group statistics, pooled values are approximate. This is a structural/summary-table reconciliation, not a fresh reconstruction from raw hourly archive inputs, nor an execution of `test_eto_window`.

### Evidence boundary / next action

The 176-day comparison is retrospective ERA5 reanalysis-reference evidence, not field validation and not proof of forecast issuance. The September 2025 six-site acquisition remains pilot evidence. No field-measured ET0 reference has been established. Immutable receipts and issue timestamps for the retrospective window remain unverified by this reconciliation. The four-module unittest suite, `single_audit.py`, `cycle_review.py`, and full raw-archive reconstruction remain outstanding. Next retrieve/materialize the exact retained ZIPs and pinned environment through a free, permitted route; execute the full suite and audits against them, then reconcile raw common chronological samples. Issue #6 remains unchanged; independent approval withheld. No production changes, merge, release, fixture publication or paid compute.


## December 16 — isolated archive check blocked; regression handoff prepared

PR #5 was re-read from GitHub: head is still `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`, open, draft and unmerged. Issue #6 was re-read and remains open and unchanged.

### First unfinished check attempted in isolation

Target: `cd research && python -m unittest test_eto_window -v` (the first unfinished module after the already-recorded core and daily checks).

The exact pinned `test_eto_window.py` source was fetched (blob SHA `ada0695ecd4b8adef40c6161ff864c0bf01ec875`). It requires:
- `research/validation_retained/20261214/eto_daily.csv.gz` (SHA-256 `b6a8aead52f2c73f677ea7922b812709c2cb814b149fcf2c1cf6c725ed0c8f9a`);
- `research/validation_retained/20261214/flux.zip` (SHA-256 `2c360bbe49cedfd4ab4d75d42234d85f7c5b9948ac891359165f9c1b0a503dcb`);
- the pinned training ZIP and Python dependencies.

Free local execution was attempted using the container's standard Python URL retrieval against the raw GitHub source. It failed before downloading with `URLError: [Errno -3] Temporary failure in name resolution`. No test process started; no pass/fail or execution credit is claimed. The previous successful Phase 1 CI run does not execute this test: its verified job steps contain no `test_eto_window`, `single_audit.py` or `cycle_review.py` invocation. No new or duplicate CI job was started.

### New runnable regression committed on a separate test branch

Because the raw archive and local network route were unavailable, added a standard-library-only summary contract regression (not an archive substitute and not fixture publication):

- Branch: `qa/issue6-eto-window-contract`, based on pinned PR #5 head.
- File: `research/test_eto_window_summary_contract.py`.
- Commit SHA: `8407feeb72194ec1f1d002ccf0bcd46e96527095`.
- Command: `python -m unittest research.test_eto_window_summary_contract -v`.
- Expected: 3 tests checking six named sites, seven leads, 42 unique site/lead summary rows, 176 declared days per row (6 × 176 = 1,056 expected site-days, explicitly not proof of date uniqueness), 41/42 lower candidate MAEs with Surama lead 1 as the exception, and all publication flags false.
- Observed: source/table requirements were authored from the pinned CSV schema and existing committed values. The new test was **not executed** because the local runtime could not resolve GitHub and the connector is not a Python execution environment. Verdict: runnable regression prepared; execution pending. This summary-only test cannot satisfy raw archive or chronological reconciliation.
- Next: Integration may run this exact command in its sole authorized free CI slot or a free local standard Linux environment, then run the original `test_eto_window` with the exact retained archives. Do not merge or treat the new test as independent approval.

### Issue #6 gap disposition

The four provenance/coverage defects in the issue remain unresolved: fixed-date pilot acquisition and overwritten source/site filenames; length-only checks rather than unique contiguous timestamp validation; no explicit issuance/forecast-origin proof; and no complete common-sample six-site chronological replay from immutable, checksum-addressed receipts. The 2025 three-day acquisition remains pilot evidence; the June–November comparison remains retrospective reanalysis; field-measured ET0 evidence is absent. The summary CSV does not close any of these archive gaps. Issue #6 was deliberately not edited because no new raw-archive validation result exists.

No change to PR #5, no main-branch regression execution, no paid compute, new CI job, production edit, merge, release, self-approval or fixture publication. Phases 2 and 3 remain paused. Preserve all raw sites, 210 batches, 24 artifacts, six Region 9 sites, raw rain, days 8–10, fallback, issuance, common chronological samples, uncertainty and conservation in the next full replay.


## December 16 — verified free CI reuse on isolated ET0 regressions

PR #5 was re-read: head remains `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`, open/draft/unmerged. Issue #6 was re-read; it remains open and unchanged.

### New execution evidence (existing push-triggered runs; no job dispatched by this review)

The test-branch commit `8407feeb72194ec1f1d002ccf0bcd46e96527095` triggered two already-configured public Ubuntu workflows. GitHub run metadata and job steps were fetched and inspected:

- Run **49708530542**, job **153123023082**, workflow `.github/workflows/eto-daily-regression.yml`, conclusion **success**. The exact checked-in workflow command is `cd research && python3 -m unittest -v test_eto test_eto_daily`. Expected: both modules complete successfully. Observed: job and all steps completed successfully. Verdict: **PASS for core + daily modules at commit 8407feeb**. This is new CI execution evidence; it does not include `test_eto_window` or `test_phase1_eto`.
- Run **49708530536**, job **153123023972**, workflow `.github/workflows/agriculture-tests.yml`, conclusion **success**. Inspected workflow YAML shows the command is `python -m unittest -v test_eto test_crop_water` in `research`. This independently corroborates the core ET0 module, but is not an ET0-window or archive audit.

The new summary-contract test `research/test_eto_window_summary_contract.py` (blob SHA `cfaf63c30da283e461b2d19acdbd91d90ca27148`) was **not** executed by either workflow: their checked-in commands do not name it. Its command remains `python -m unittest research.test_eto_window_summary_contract -v`; execution pending. Do not count its commit or the unrelated successful job as a test pass.

### First unfinished check / current blocker

The next requested isolated check remains `cd research && python -m unittest test_eto_window -v`. Its pinned source requires the retained `flux.zip` (SHA-256 `2c360bbe49cedfd4ab4d75d42234d85f7c5b9948ac891359165f9c1b0a503dcb`) and `eto_daily.csv.gz` (SHA-256 `b6a8aead52f2c73f677ea7922b812709c2cb814b149fcf2c1cf6c725ed0c8f9a`), plus dependencies. GitHub's repository connector can read text and metadata but cannot supply binary artifacts to the Python runtime; the prior local network attempt failed DNS resolution. No test process started. No pass/fail claimed. No duplicate CI or paid route was initiated.

### Issue #6 disposition and next step

The four archive/issuance defects remain unresolved: (1) pilot acquisition is fixed-date and filenames can be overwritten rather than immutable per issuance; (2) length checks do not establish unique contiguous hourly timestamps; (3) forecast issuance/origin and retrieval provenance are not fully demonstrated; (4) complete six-site chronological common-sample raw archive replay remains outstanding. The 3-day September 2025 acquisition is **pilot** evidence; the June–November comparison is **retrospective reanalysis**; **field-measured ET0 evidence is absent**. The 1,056 site-day figure in the summary is a declared six-sites × 176-days count, not proof of unique raw dates. No issue edit is warranted.

Next: Integration, as sole CI authority, should arrange one permitted free Linux execution of `python -m unittest test_eto_window -v` against the exact retained archives, followed by `single_audit.py` and `cycle_review.py`; then run the requested four-module suite and independent raw CSV reconciliation. Preserve all source/receipt hashes, timestamps, site/day/lead identities, raw rain and days 8–10, fallback, issuance, uncertainty and conservation. No fixtures, publication, production changes, merge, release or self-approval. Phases 2/3 remain paused.


## December 16 — fresh isolated ET0 spot-check and live repository re-pin

Live GitHub reads in this run confirmed PR #5 is still open/draft/unmerged at head `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`; PR-triggered workflow-run query for that exact head returned zero runs. Issue #6 remains open, unchanged, and still describes the four unresolved archive/provenance defects. The pinned workflow `.github/workflows/phase1-checks.yml` does not invoke the requested four-module unittest command, `single_audit.py`, or `cycle_review.py`.

### Free local isolated checks (fresh run; copied/transcribed source)

The GitHub connector returned the exact pinned source and test contents. Since it does not expose a local checkout, I transcribed the fetched implementations/tests into `/tmp/eto_check` and executed them with system Python. This is a local copied-source reproduction, not a byte-for-byte checkout execution and not GitHub CI. No Actions run ID exists; local execution ID: `container /tmp/eto_check / 2026-12-16`.

| Check | Fetched repository blob(s) | Local command | Expected | Observed | Verdict |
|---|---|---|---|---|---|
| Core ET0 | `eto.py` 04796f2e16fb572d8d4bd186d46f0a071a77c762; `test_eto.py` e308967f7237e0850c1dd3b7b94458d1dab43780 | `python -m unittest test_eto -v` | 5 tests; Example 18 ET0 3.88 ±0.05, Rn 13.28 ±0.15 | 5/5 pass | PASS, copied-source reproduction only |
| Guyana daily aggregation | `eto_daily.py` 8ab8cfdc28625d2ca81d6556abacaedb25cfbb47; `test_eto_daily.py` 3457e63f517fdc35e1cc519db39910078115a86b | `python -m unittest test_eto_daily -v` | 1 contract test; 24 local hours, interval-end radiation, 8.64 MJ/m²/day, reject missing/misaligned inputs | 1/1 pass | PASS, copied-source reproduction only |

Local copied-file SHA-256 values: eto.py cd1f744e2cc3c784c7a50acef9e3390ff474d84731577e9ec84fc91e6fd13450; test_eto.py b25d18e62af346eed77c7c594750f8397f93474e40b70a7ded86bd7c35f384ba; eto_daily.py 54725044a13edf57f1e089435270a726a7cc70bfcc7f4a1f6b04fa7e66536d3d; test_eto_daily.py 5061e40bbb12d506cf5e852cb95501f0c896525e4c9bab190c5d5f014a78e923. These hashes identify the local transcriptions, not GitHub blob hashes.

FAO-56 Example 18 was recalculated separately from the fetched implementation's equations and inputs (Tmin 12.3°C, Tmax 21.5°C, RHmin 63%, RHmax 84%, wind10 10 km/h, latitude 50.8°, elevation 100 m, day 187, Rs 22.07 MJ/m²/day): observed ET0 = 3.880040040741942 mm/day and net radiation = 13.282147070463965 MJ/m²/day. Expected rounded values 3.88 and 13.28; both within the pinned test tolerances. This is benchmark arithmetic, not field evidence.

### First remaining archive check and blocker

Next unfinished check remains `cd research && python -m unittest test_eto_window -v`. The test imports `crop_registry`, `crop_water`, `eto_window`, pandas and reads two archives with fixed SHA-256 expectations. Repository metadata shows retained files under `research/validation_retained/20261214`, but the directory's committed `flux.zip` and `eto_daily.csv.gz` Git blob IDs are not the expected file SHA-256 values; Git blob SHA is not interchangeable with archive SHA-256. The connector's fetch endpoint rejects binary content and no local checkout/network route is currently available. Therefore the exact archive bytes have not been obtained or hash-verified in this run; test_eto_window, test_phase1_eto, single_audit.py and cycle_review.py remain unexecuted. No claim of archive pass/fail.

The summary CSV is present (blob 62bffed72e45c34a9ff11f558673a9dc6e44698d) and contains 42 site/lead rows (six sites × seven leads), each declaring 176 days; this arithmetic gives 1,056 site-days but does not independently prove 1,056 unique raw dates. It represents 7,392 site-day/lead comparisons. No new raw replay was performed.

Evidence classification remains: September 2025 three-day acquisition = pilot; June–November ERA5 comparison = retrospective reanalysis; field-measured ET0 evidence = absent. Issue #6 was not edited because no new archive/issuance result closes any gap. No CI job, charge, production edit, merge, release, fixture publication or self-approval. Next: Integration (sole CI owner) must arrange one permitted standard Linux execution using exact retained binary archive hashes and dependencies, then the full four-module command, both audit scripts, and independent unique chronological site/day/lead reconciliation. Preserve all 40 raw sites, 210 batches, 24 artifacts, six Region 9 sites, raw rain, days 8–10, fallback, issuance, uncertainty and conservation; Phases 2/3 remain paused.


## December 16 — automation re-pin and independent summary-table recalculation

Live GitHub API reads in this run: PR #5 is open, draft and unmerged at exact head `e9fbd2e1ec5ee283cfc0fc311cc691752e3889df`; PR-event workflow-run query for that SHA returned zero runs. Issue #6 remains open with no comments and its four stated archive/provenance defects unchanged. No issue edit made.

The pinned `research/eto_window.csv` was fetched as UTF-8 (Git blob SHA `62bffed72e45c34a9ff11f558673a9dc6e44698d`) and independently parsed in a fresh JavaScript execution. Expected/observed: 42 site/lead summary rows / 42; six sites each with seven rows / all six present; leads 1–7 / all present; 176 declared days per group / 176; candidate MAE lower than raw in 41 groups / 41; only non-improving group Surama lead 1 (raw 0.65695706, candidate 0.66386403); publication flags false / all false. Recomputed day-weighted summary MAEs: raw 1.2250598076190473, candidate 0.6436382042857142, fallback 0.6432621649999999. These are summary-table calculations, not raw archive replay. The 42 × 176 group-day counts imply 1,056 site-days only if each site's day set is common; uniqueness/chronology still requires the underlying daily file.

Archive route check: pinned retained directory lists `flux.zip` (337,487 bytes; Git blob `fa3fd1770fa61486db5fc9cb45a897ebafbc13de`) and `eto_daily.csv.gz` (150,357 bytes; Git blob `83336dff442b344668dfd51268ae1fdb6d371a43`). The retained-manifest expected SHA-256 values are not proven by these Git blob IDs. Attempt to retrieve expired pilot artifact 16131695092 returned GitHub 404. Current artifact 16197511721 is named `independent-all-model-metrics`, not the required raw flux archive. No archive bytes were hash-verified and no Python archive test or audit script was executed in this run.

Verified test handoff branch exists: `qa/issue6-eto-window-contract`, head `8407feeb72194ec1f1d002ccf0bcd46e96527095`, parent pinned PR head; commit contains `research/test_eto_window_summary_contract.py`. This is an unrun summary-contract regression, not an archive test. No new CI was triggered.

Next action: Integration (sole CI authority) to retrieve the exact retained archive bytes via a currently valid free public artifact/standard Linux route, verify both required SHA-256 digests, then run `cd research && python -m unittest test_eto test_eto_daily test_eto_window test_phase1_eto` and both `single_audit.py` and `cycle_review.py`. Preserve raw chronology, receipt hashes, issuance, rainfall, days 8–10, fallback, uncertainty and conservation. Pilot remains September 2025; June–November is retrospective reanalysis; field-measured ET0 evidence remains absent. No production edits, merges, releases, fixture publication, paid jobs or self-approval. Phases 2/3 paused.


## December 17 01:06 UTC — independent source and hosted execution disposition

PR #5 open/draft at 6ab843e758f978e4668b1cd2b755da5913eaa725. PR run 49931199162 and push run 49931188302 completed successfully. Job 153894901187 logs identify merge checkout 0deef1a with candidate SHA, test_fao56_example18, test_competing_writer_keeps_first_receipt and all three 8407fee summary tests passing; 106 tests, 7392 daily pairs, 42 groups, 41 lower MAE, 1056 unique site-days. This supersedes earlier pending archive execution entries, not scientific approval. Independent source arithmetic: June 2–November 24 inclusive = 176 days; 6 × 176 × 7 = 7392, and uniqueness plus exact domain sets in summarize imply the full Cartesian sample. FAO56 benchmark is separate from issuance; previous independent arithmetic 3.88004 mm/day. CI block intervals for relative MAE reduction: 7d 40.43–53.98%, 14d 38.84–54.85%, 28d 36.35–56.28%. These are retrospective ERA5 comparisons only.

Issue #6 remains open. single_collect.py and single_audit.py enforce immutable first receipt, body digest, site/unit checks and exact 240-hour continuity; cycle_review.py enforces first-target receipt/freeze cutoff. Historical issuance not established. Focused source counterexample: eto_window.summarize(frame.assign(raw_rain_mm=-1)) returns the same summary as summarize(frame) for any valid frame; summarize validates only reference/raw/candidate/wind_fallback, not raw_rain_mm. compare() rejects negative rain before aggregation, so this is a downstream validation gap, not evidence of corrupted retained data. Integration relay to Astra: add negative/nonfinite rain mutation regression to summary contract or document that summarize is ET0-only and require separate raw-rain validation at ingestion. No duplicate run requested. Six-site prospective reference outcomes and independent field calibration remain outstanding; 40-site raw coverage is separate. Handoff 008 cycle transition remains developer evidence. No acceptance points, production edits, merge or deployment; phases 2/3 paused.


## December 19 — independent daily crop-demand linkage (Integration & QA)
Pinned PR #5 head 51eb5e38a9c2727ee21a822b89e09143e53e333c; candidate branch research/astra-phase1-1219 returns identical weekly_eto.csv blob 376be679172872f8770ff22ca14d3dec146ec6b2. Independently parsed complete CSV in JavaScript: 1056 rows, 1056 unique site/day keys, zero missing/nonfinite paired ET0 values, zero mismatches between day_after_issue and (Date.parse(day)-Date.parse(issue_utc))/86400000. weekly_review.md documents Guyana local-day boundaries; date-label test is not a fresh hourly replay. Existing job 154504857138 confirms independent hourly reconstruction. Three push workflows 50329210626, 50329210678, 50329210632 succeeded. crop_water.py blob 374aafdc7a02870d98f88f552745210e414e3aeb computes potential=kc*eto and rejects missing/nonfinite inputs. Independent common constant Kc sensitivity (illustrative, not crop calibration): Kc 0.5, 1.0, 1.2 yields mean GFS-minus-ERA5 potential ETc +0.542351, +1.084702, +1.301643 mm/day; MAE 0.621579, 1.243158, 1.491789 mm/day respectively. Reproduce on pinned checkout: python -c 'import csv,statistics as s; r=list(csv.DictReader(open("research/weekly_eto.csv"))); e=[float(x["gfs_mm_day"])-float(x["era5_mm_day"]) for x in r]; print([(k,s.mean(k*x for x in e),s.mean(abs(k*x) for x in e)) for k in (.5,1,1.2)])'. Executed equivalent JS arithmetic, not that Python command. Positive bias implies higher potential crop demand, not necessarily higher actual irrigation (rain, stress, soil storage and efficiency intervene). No paired field irrigation validation, prospective skill or uncertainty calibration established; six sites only. Retain 10/10 original retrospective scope; no new points, release or implementation changes. Preserve all raw forecasts and existing holds. No duplicate dispatch.


## December 25 — independent review of new local-day ET0 sensitivity
Candidate weekly_eto.csv unchanged blob 376be679172872f8770ff22ca14d3dec146ec6b2; PR #5 draft/unmerged head 91ab25dd356be496b218dee0da5a75cef78cbd8a. Existing retrospective calculations not repeated; actual job 154504857138 confirms 1056 hourly reconstructed pairs. New [job 160091299191](https://github.com/Guyweather/guyweather.github.io/actions/runs/51784475145/job/160091299191) checked out e79d366479733e28109c03acd3c6b3cd59f1d151 and executed `python3 panel_eto_impact.py`. Source blob a503e443309cfa175a8e9195da3d9cd8cdb9781a pairs two complete Guyana local days per issue/site, common raw wind and interval-end radiation, same elevation, checks radiation equality, publication false. Log: 276 comparisons / 42 unique site-days, signed candidate-minus-raw ET0 -0.6819823533962149 mm/day, mean absolute change 0.6821655455883558, range -1.5256240942383865 to +0.014802530044943696. Independent JS arithmetic from logged aggregates: `[.5,1,1.2].map(k=>[k,k*(-0.6819823533962149),k*0.6821655455883558])` gives [[0.5,-0.34099117669810747,0.3410827727941779],[1,-0.6819823533962149,0.6821655455883558],[1.2,-0.8183788240754579,0.818598654706027]] (Kc, signed potential ETc change, absolute change; mm/day). Illustrative common Kc, not irrigation or reference error; repeated issues weight dates unequally. No fresh binary replay or independent missing-hour mutation test. [Rehearsal job 160092786856](https://github.com/Guyweather/guyweather.github.io/actions/runs/51784931498/job/160092786856) checkout 371124af84dd60248150bcf96be43ca25b8f5d18 reports WAIT target hours. Integration & QA: hold prospective ET0 skill until all 28 captures and 336 forecasts/54 distinct site-days have complete matching ERA5 inputs, independently check local day/hour alignment, finite values and units, raw vs candidate paired errors with site-day weighting and common Kc. ERA5 is not field approval. Retain 10/10 retrospective only; no new points, implementation, dispatch, schedule, deployment or release changes. Preserve raw 40 sites, six pilots, rain, days 8–10, locks, physical constraints, uncertainty and fallback; phases 2–3 paused.

## Dec 26 03:51 UTC · Seven-day draft verification

PR #5 head 6f6e4fa0b0879d59df3e962a8f4527eb85fb635d, [actual job 160437028246](https://github.com/Guyweather/guyweather.github.io/actions/runs/51892519205/job/160437028246) at test merge 10304e8e44172958cb09aed27bbc7fafab463fa1. Draft only.

- Hosted hourly reconstruction passed for 1,056 GFS/ERA5 pairs. I independently parsed weekly_eto.csv (blob 376be679172872f8770ff22ca14d3dec146ec6b2) with Python 3 csv and datetime. Unique keys by site, UTC issue and day offset. Confirmed date = issue date + offset, finite nonnegative mm/day, no publication or availability flag. For seven-day sensitivity used the same illustrative cassava ages 15–21 for each pair. Executed arithmetic `v[i]=(gfs-era5)*(.30+max(0,i-6)/60)`, i=1…7. Across 150 complete site-weeks the mean of weekly sums is +2.290183 mm and mean absolute weekly difference 2.324932 mm. Day seven alone gives +0.347771 and 0.427406 mm/day. Excluded six last single-day groups from both. Positive means GFS-based potential demand higher than ERA5. No water application inferred.
- Independent raw Lethem hourly reconstruction using archived 15 Dec 00 UTC, 04 UTC day start, previous-hour radiation and rainfall aligned through following 04 UTC, solar sum ×0.0036 and km/h ÷3.6 before wind-height conversion. All seven ET0 values matched the fixture within 1e-10 mm/day. Dec 22 ET0 9.021585 × Kc 0.316667 gives potential ETc 2.856835 mm/day. Removing the last required meteorological, radiation or rain sample from test_field_diagnostic.FieldTests stopped evaluation for accurate and enhanced. Hosted test_no_truncated_schedule passed. Keep retrospective 10/10 only. No prospective approval or field claim.

## Dec 26 23:49 UTC · Independent year-boundary receipt check

Reviewed consumer 50020be4e6a418381d9dde31aa34d5ca86815adb against PR #5 6f6e4fa0b0879d59df3e962a8f4527eb85fb635d. Original [timed](https://github.com/Guyweather/guyweather.github.io/actions/runs/51983782628/job/160726067022) and [primary](https://github.com/Guyweather/guyweather.github.io/actions/runs/51992865497/job/160754916632) jobs for 26 Dec 18 UTC slot, 12 UTC issue. Executed `python3 independent.py` as a separate local verifier. For each 20261226T12Z.json CLOCK_FILE, checked part offsets, encoded length, decoded gzip envelope SHA and inner body SHA. Independently indexed actual hourly labels for 27 Dec–2 Jan at 04 UTC + hours 0–23 (temperature, RH, wind) and + hours 1–24 (interval-ending solar and rain). Used the PR ET0 kernel with local day-of-year resetting to 1, summed solar ×0.0036 and rain via math.fsum. Both sources yielded the same 42 site-days and compact JSON SHA256 c311a5d83f659c30a68972122623afe67ad090f2d1ef7d05dae5414ac927cfab, exactly matching both routes in [replay](https://github.com/Guyweather/guyweather.github.io/actions/runs/52026966969/job/160864095924). No year-boundary mismatch. Shared ET0 kernel, independent time aggregation. No new live timing, field or prospective skill credit. No release changes.

## 27 December 00 UTC · Year-boundary provisional receipt

[Actual worker](https://github.com/Guyweather/guyweather.github.io/actions/runs/52026047121/job/160861174998) and [consumer](https://github.com/Guyweather/guyweather.github.io/actions/runs/52028445669/job/160868868315) at e15aec871c23f78758f29e18cc1d5e1a08ae3db5. Research review against PR #5 head 6f6e4fa0b0879d59df3e962a8f4527eb85fb635d. No approval or publication.

Executed independent scratch `python3 verify.py` on original decoded Dec 26 18 UTC GFS envelope. Checked chunk offsets and SHA256 of envelope and body. Direct 04 UTC starts, 24 instantaneous hours, following 24 radiation and rain intervals, solar ×0.0036 and local day-of-year with PR ET0 kernel. All 42 dates/site pairs from Dec 27–Jan 2 reproduced digest 20a5379157dcb539bbc76f8b8ba5b6d1c68ac15693380660512bf60e930533fd. Live provisional, 17.412794 s after delivery. Await final reconciliation. Separate historical weekly_eto.csv day_after_issue=7, 150 pairs at common Kc 0.8. Mean 0.8 × (GFS−ERA5) = +0.878580 mm/day, MAE 1.079762 mm/day. Retrospective scope only, no prospective skill claim.


## December 29 18 UTC — live seven-day ET0 receipt reconciliation

PR #5 remains draft/open at 6f6e4fa0b0879d59df3e962a8f4527eb85fb635d. Candidate weekly_eto.csv unchanged (376be679172872f8770ff22ca14d3dec146ec6b2); do not repeat retrospective calculations. Original consumer jobs [161962443551](https://github.com/Guyweather/guyweather.github.io/actions/runs/52363861269/job/161962443551), [162330264540](https://github.com/Guyweather/guyweather.github.io/actions/runs/52473407959/job/162330264540), [162512097499](https://github.com/Guyweather/guyweather.github.io/actions/runs/52527472311/job/162512097499) all checkout e15aec871c23f78758f29e18cc1d5e1a08ae3db5 and execute `python3 consume_refresh.py live "$ROUTE" "$SOURCE_RUN"`. Source research/consume_refresh.py blob f97f6c8052f928d3ff384644e9f6ca16b5629127 calls daily_eto raw_gfs and sums following 24 rain intervals. Actual CONSUMED records final=true, publication_allowed=false, automatic_approval=false; Dec28 18Z missing marker and Dec29 06Z failure both selected primary; Dec29 12Z selected timed. All report 42 site-days. Independent JS date-domain arithmetic `6*(1+(Date.parse(last)-Date.parse(first))/86400000)` gives 42 for Dec29–Jan4 and Dec30–Jan5, matching reported counts; this does not prove individual keys or values. ET0/rain digests respectively e0c60686987f1010724d47a6030e91b24e522f896d57410a1a1d47f256c865ef, fc4099aeec830bfebd0db3ed4483fc06efb0508e31d58a6731e14a51857f783d, 0602860423e24d7b610b8e86b5da66e75f9a174fceaf8be724d7364dfc5b6e09. No fresh hourly binary replay or independent digest reconstruction; first provider availability null. Integration & QA: retain both incident exceptions, do not treat final reconciliation as timely acquisition or prospective skill. For prospective ET0 acceptance obtain complete matching ERA5 inputs and independently replay paired local-day errors and common Kc after locked targets finish. Retain 10/10 retrospective only; no new points, field/scientific approval, implementation, dispatch, schedule, merge or release changes. Preserve raw 40 sites, six pilots, rain, days 8–10, locks, physical constraints, uncertainty and fallback; phases 2–3 paused.


## December 31 — independent prospective ET0 reference eligibility check

PR #5 remains draft/unmerged at 6f6e4fa0b0879d59df3e962a8f4527eb85fb635d; weekly_eto.csv unchanged at 376be679172872f8770ff22ca14d3dec146ec6b2. Reuse December 19 retrospective common-Kc evidence, no repeat. [Actual coverage job 164059703776](https://github.com/Guyweather/guyweather.github.io/actions/runs/52986949562/job/164059703776), handoff runtime 35cd473efb78669001127780ef68b467a21dafcd, ran `python3 -m unittest test_era5_coverage` (3 passed) and `python3 era5_coverage.py`: 1296/2808 present, 1512 missing, all six sites and both temperature/RH fields missing Dec 26 00Z–Dec 31 06Z exclusive. [Original diagnostic job 163847340045](https://github.com/Guyweather/guyweather.github.io/actions/runs/52922994428/job/163847340045) ran `python3 -m unittest -bv test_score_forward_panel` (8 passed), `python3 collect_panel.py`: WAIT. Incomplete ERA5. No partial score.

Independent executed JS domain test against candidate eto_panel_reference.py blob 80043d301f775ef794b115407231a5aa5b5c59f3: `for(let i=0;i<28;i++)for(let k=48;k<=96;k++){let t=Date.UTC(2026,11,19,12)+(6*i+k)*3600000;if(new Date(t).getUTCHours()===4){dates.add(new Date(t).toISOString().slice(0,10));pairs+=6}}` (dates initialized Set, pairs=0). Result 336 pairs, nine dates Dec22–30, 54 site-days. Applying `Date.parse(day)+28*3600000<=Date.UTC(2026,11,26)` yields only Dec22–24 (18 site-days) potentially complete for temperature/RH; Dec25–30 (36) blocked, including Dec25 whose local day crosses the missing UTC boundary. Wind and interval-ending radiation availability not established by this two-variable job; no ET0 reference values or paired ETc errors inferred. Integration & QA: await complete four-field reference including final 04Z radiation interval on Dec31; verify all 54 site-days and 336 locked pairs, site-day weighted errors and common Kc signed bias, no partial scoring or imputation. No fresh binary replay. Retain 10/10 retrospective only, no scientific/field approval or implementation, dispatch, schedule, merge, deployment or release changes. Preserve all raw sites, six pilots, raw rain, days 8–10, locks, physical constraints, uncertainty and fallback; phases 2–3 paused.
