# Integration checkpoint · 13 December 2026 (Guyana)

Base cd90cb485191435ba8bc4b50071bad9e5d21b0f0. Review branch integration/weather-planner-preview.
No changes to index.html, the model cache, training outputs or automation schedules.
The acceptance ledger remains at 20/100. An independent estimate of total engineering effort is unavailable.

## Reproduce

From the repository root with Python 3.11+, Node 22 and Playwright Chromium installed, run

    python research/build_preview.py
    python research/browser_check.py
    cd research
    python -m unittest discover
    python ai_promotion.py
    for f in test_*.mjs; do node "$f" || exit 1; done

Open Guyana-Weather-Preview.html locally with internet access. Alternatively serve preview.html with the research modules over HTTP. The browser test uses two live locations by default. For a 40-location replay pass a same-day Open-Meteo response array ordered like locations.json as the first argument. Use PREVIEW_URL to test the standalone file. Keep captures outside the site.

## Evidence and ownership

- Integration QA can reuse the staged farmer parser and tests from integration/farmer-form-staging. Avoid applying those changes twice. At 375 px Chromium passed same-day replay for all 40 sites with eight 3-hour rows, ten day choices, midnight precipitation checks, variable changes, field modes and an outage. Live Georgetown and Lethem checks required a local browser certificate exception in this proxy environment. The shipped code does not disable TLS checks.
- Validation can retrieve the original expansion ZIP from PR #2. The Git round-trip SHA-256 matched and all 720 raw-to-pair provenance checks passed. Two cycles are insufficient for promotion.
- AI owner should reconcile the source issue and availability of each previous-day row before using forecast_features.py. The adapter checks the training column order against train.py. No mapping of previous-day indices to native cycles has been established. The rolling GFS website response lacks this evidence. Keep the whole website on raw GFS. Never infer issue time from retrieval. No automatic monthly training until there is an issue-aligned archive, split embargo, independent future holdout and a verified replacement/rollback path.
- The retained selected_test.csv has 168 blocked entries. Across 42 equally weighted site/lead cells per variable, 100 times one minus the ratio of mean MAEs gives temperature 35.06%, humidity 38.22%, wind 42.58% and precipitation −43.23%. Rain improved in zero cells. This comparison with ERA5 is retrospective.
- ET and crop owners can use field_diagnostic.py with complete local-day inputs for a single forecast cycle, explicit root depths, locally supplied growth stages and scenario water fluxes. Baseline gives crop demand only. Enhanced validates additional soil measurements without inferring hydraulic properties. No live form-to-scheduler connection, calibrated enhanced adjustment or paddy advisory. The web form checks inputs only.
