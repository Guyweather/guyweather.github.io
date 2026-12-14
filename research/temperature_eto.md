# Temperature adjustment and daily reference evapotranspiration

This exploratory follow-up tests whether the [temperature result](temperature_check.md) improves FAO-56 ET₀. The reference is ET₀ computed with ERA5 inputs and the same calculator. No measurements of water use or station validation are implied.

| Mean absolute error in mm/day | Raw GFS | Original AI with wind fallback | Same AI with adjusted temperature |
|---|---:|---:|---:|
| December 1–6 | 0.940 | 0.862 | 0.752 |
| Six full local days from each of 21 earlier weeks | 1.253 | 0.606 | 0.573 |

**The lower pooled error masks site differences.** In December the adjusted model improved on the original AI in 42/42 site and nominal offset groups, yet beat raw in only 18/42. Raw had lower site-average MAE for Annai, Karasabai and Surama. The largest benefit versus raw was at Lethem. The adjusted December result still underestimated ET₀ by 0.579 mm/day on average. The earlier comparison improved on the original AI in 42/42 and raw in 41/42. See [all groups](temperature_results/eto.csv). Positive bias means above the ERA5-derived reference. MSE is in squared mm/day.

## Design

- Each seven-day UTC period supplies six complete Guyana days. The final local day would require weather and radiation from the following UTC period. Exclude it uniformly. Compare 252 December rows (36 distinct site-days) and 5,292 earlier rows (756 distinct site-days). Nominal leads share reference data.
- Use 24 instantaneous hours starting at 04 UTC with preceding-hour mean radiation ending at 05 UTC through 04 UTC next day. Verify time, units, elevation, coordinates and series completeness. December [Open-Meteo solar responses](validation_retained/20261214/dec_flux.zip) have archive SHA256 900f90b5e84a119f086773fd8bae2532567c93599b618f5d3471b5d3a565951c.
- Hold humidity, wind, solar radiation and elevation fixed between the two AI versions. Retain raw Karasabai wind at offsets 5 and 6. Only temperature changes. Apply each week's site and nominal offset adjustment separately. Compare to raw GFS and the ERA5 reference using the same daily calculation.
- These are retrospective comparisons with unverified forecast availability. No changes to public results, production model selection, crop coefficients or irrigation scheduling. The results do not justify switching methods by site on six days of evidence.

Use the [pinned environment](phase1_review.md) and original training ZIP. Run offline from the repository root.

```sh
set -eo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
python research/temperature_eto.py "$ARCHIVE" "$out/eto.csv"
cmp research/temperature_results/eto.csv "$out/eto.csv"
(cd research && python -m unittest test_temperature_eto)
```
