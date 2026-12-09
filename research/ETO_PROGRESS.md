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
