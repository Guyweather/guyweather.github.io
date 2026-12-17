# Phase 1 verification · 17 December 2026

## Public weather and release controls

The [retained capture](validation_retained/20261217/responses.json.gz) pairs the actual provider response bodies, URLs and UTC receipts with the table rows read in Chromium on https://guyweather.github.io/index.html. The direct run verified the homepage bytes against index.html. It used normal TLS checks, no relay and no simulated clock. Three tabs begin at Georgetown. The 42 successful loads represent 40 sites × 10 Guyana days × 8 samples = 3,200 distinct rows and 12,800 values. This is a point-in-time check of preservation, not forecast accuracy or evidence of an AI release.

The [offline recount](test_public_capture.py) checks the saved request locations, model, times, units, values, dates and three-hour precipitation sums using the standard library. The allowed difference is half the displayed 0.1 unit plus floating-point roundoff. The wrong URL, altered response, missing site, missing row and invalid displayed rain are negative controls. The captured HTML digest must be compared to the candidate before crediting a successor. The [publication matrix](test_publication_matrix.mjs) exercises the separate controls. No real approval record was supplied or changed.

Weather data via [Open-Meteo](https://open-meteo.com/) using NOAA GFS Seamless, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Display rows include conversions to local time, three-hour rainfall aggregation and rounding. Capture SHA-256 30494e3917bb40b4cf488e8a9fbd085d8a155a5e6e999ef72dd7d4e4efd0a9d8.

## Rainfall validation

The ET₀ daily comparison summary now rejects absent, non-numeric, negative, missing or infinite raw rainfall. The original acquisition already checked the hourly values. A valid zero remains valid. The rainfall change protects linked crop-water analysis and does not alter ET₀ or calibrate rain. All 7,392 daily comparisons must pass the checks.

## Corrected FAO-56 Examples 35 and 38

[FAO-56, Allen et al., corrected February 2006 examples in the USDA-hosted PDF](https://www.wcc.nrcs.usda.gov/ftpref/wntsc/waterMgt/irrigation/fao56.pdf#page=331), printed errata pages 169–173. PDF SHA-256 bba2b84e839336453556ebe8422dc862f10831deda1a8ab46bfd3a9092d8665a.

The [12-day replay](fao56_example38.py) interpolates basal coefficient and exposed fraction through day 10, extending their slopes two days. Root depth grows from 0.30 to 0.36 m and the new layer enters at field capacity. Rain and irrigation arrive early. The shallow layer drains immediately. In the root zone the dual method applies stress to basal transpiration and subtracts ET before calculating deep drainage. The original single-coefficient model drains before ET. The [comparison CSV](fao56_example38.csv) carries each method's depletion independently with the same imposed weather and applied water. It does not treat the existing scheduler as a validated dual-coefficient implementation.

The new research calculation triggers the first prescribed dose on day 1 and the next whole-mm refill on day 12. At printed precision the dual calculation matches all 12 daily evaporation coefficients, total crop coefficients, crop ET, starting and ending depletions. Root drainage agrees on 11 of 12 days. The regression flags day 1 as a known discrepancy and will fail if the disagreement set changes.

| Day 1 water depths in mm | Root drainage | Ending depletion |
|---|---:|---:|
| Corrected printed table | 12 | 0 |
| Dual equations with full precision | 11.1459 | 0 |
| Existing immediate-drainage model | 16.6000 | 5.4541 |

The initial depletion is 0.6 × 1,000 × (0.23 − 0.10) × 0.30 = 23.4 mm. With 40 mm net irrigation and 5.4541 mm crop ET, the equation gives 40 − 23.4 − 5.4541 = 11.1459 mm. This does not round to the printed 12. The 32 mm surface-layer drainage is a separate balance. On day 12 the respective end depletions are 7.9299 and 12.9579 mm. The source discrepancy and local drainage timing remain open for independent review. No change to the farmer-facing model, release status or field accuracy claim.

## Reproduce

From the candidate root with the existing project dependencies, run the following offline. The regular Phase 1 workflow discovers these tests.

```sh
python -m unittest research.test_public_capture -v
(cd research && python -m unittest test_eto_window test_fao56_example38 -v)
python research/fao56_example38.py | cmp - research/fao56_example38.csv
node research/test_publication_matrix.mjs
```

For a new direct public observation with Playwright Chromium installed, run `python research/public_origin_check.py "$(mktemp -d)/live"`. A new run must be assessed for its own time window. Do not overwrite the comparison records.

## Replay follow-up

Run 50033948991 passed the live site job. The separate model job on Intel Xeon 6975P-C differed by one stored decimal unit at zero-based indices 304 and 482 of the second lock. Both hashes of the original files still matched. AVX2 limits alone did not guarantee identical arithmetic.

Tracing the 16-to-1 final linear layer showed a CPU library matrix product. On the reference AMD EPYC 9V74 runner the result also depended on buffer alignment. The projection now specifies float32 multiplication and addition order explicitly for single-sequence inference. No weights, model inputs, forecast files, precision or comparison thresholds changed. To identify the reduction order, use aligned torch tensors of shapes (1,16), (1,16), (1,) with ones for the weights and zero bias. For each pair of positions set the inputs there to +1e10 and −1e10, a third position to 1 and all others to zero. Pairs that preserve 1 for every other position can be reduced first. Collapse each such pair and repeat. No stored forecast is used to derive this order.

Local cross-checks matched all 552 original pre-scaling projections and 1,024 synthetic aligned reference projections bit for bit. The synthetic digest in test_locked.py uses the specified random seed, a single thread and fixed aligned torch.empty buffers. Copy each row into those buffers and compute torch.nn.functional.linear on one row at a time. Check SHA-256 over little-endian float32 outputs. The same vectors exposed buffer-dependent differences when directly wrapping independently allocated NumPy slices. Independent processor coverage remains important.

The successor replay on Intel in job 154241899823 reproduced both original single-sequence forecast locks exactly. A later comparison of the historical ET₀ table differed at byte 189. The extended ET₀ calculation now uses a fixed float32 projection for batches too. Aligned reference probes showed groups of four rows use four-lane accumulation through all 16 terms, with up to three trailing rows handled individually. The batch regression covers the actual 1,024 and 153 row sizes with independent synthetic vectors. The historical CSVs, neural weights and exact comparisons are unchanged.

## Day-one precision sensitivity and signed browser test

The independent decimal calculation in test_drainage_precision.py uses 40 significant digits. With the original 23.4 mm depletion, even 5.45 mm ET (the low end consistent with the printed 5.5) gives at most 11.15 mm drainage. ET rounding alone cannot produce 12 mm. Rounding the starting depletion to 23 mm before subtraction gives 11.5459 mm, which rounds to 12. This is a possible explanation only. The test retains the original inputs, the 11/12 result and the unresolved discrepancy.

The modular Chromium fixture in browser_check.py loads release_preview.mjs only during offline testing. It compares a signed synthetic forecast beside the Lethem table, checks the unchanged raw table, and removes the comparison when verification fails or the view is cleared. The test independently supplies a temporary P-256 verification key and SHA-256 digest of the current decision. No key, decision or forecast is installed on the website. A real release would require independent custody of the signing key, a trusted current decision and revocation process, an authoritative issue time and approved connection to the public interface. The demonstration uses a fixed test clock and synthetic issue time. It does not establish operational provenance or scientific accuracy.
