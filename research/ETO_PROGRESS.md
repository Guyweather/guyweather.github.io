# ET0 progress — 2026-12-06
Fetched eto.py and test_eto.py via GitHub connector (alternative to prior failed raw DNS). Locally transcribed code and executed all four existing ET0 unittest methods: OK. Example 18 returned 3.880040040741942 mm/day, Rn 13.282147070463965 MJ/m²/day. Invalid elevation 50000 reproduced TypeError due to complex pressure; added provisional physical range -500 to 9000 m; reran four tests OK and separately verified ValueError for -501, 9001, 50000. Commits 9c9d86e and aed20cd. Latest prior commit 27d3aca had no push runs returned. No live deployment.
## Issue ledger
| Issue | Evidence / attempts | Owner | Next action |
|---|---|---|---|
| Invalid elevation | TypeError reproduced; local checks passed after range guard | ET0 | Verify committed suite in CI; confirm actual site elevations |
| Local day and radiation | Not yet verified | ET0 | Implement complete 24-hour Guyana day aggregation with explicit interval-end radiation conversion |
| Historical ET0 skill | No paired radiation/elevation validation yet | ET0 + independent QC | Obtain GFS and ERA5 radiation and compare chronological holdout |
| Publication | No independent skill evidence | Integration | Keep disabled until gates pass |
