# December 16 · Phase 1 evidence for Integration and QA

## Raw weather and publication

Direct tests used TLS verification, unmodified live Open-Meteo GFS responses and no forecast relay. The [API](validation_retained/20261216/night/api.json) and [standalone browser](validation_retained/20261216/night/preview.json) tests used the two original files from 195d610b99dbf608311e1dccce42c348a279732c referenced in the independent QA workflow. The [public browser](validation_retained/20261216/night/public.json) test also verifies the returned homepage bytes against the repository and records provider body hashes. The public index is the raw site. The standalone file is local and has no deployment claim.

| Surface | Result | SHA-256 of tested HTML |
|---|---|---|
| Direct provider | 40/40 complete, HTTP 200 | n/a |
| Public https://guyweather.github.io/index.html | 42/42 loads, 40 locations | ddbdd2cd7ef58ede8a3f45320ec450bf8defa1a7bedbb903a150497a30b996ad |
| Local Guyana-Weather-Preview.html | 42/42 loads, 40 locations | f3c77b846e0c47ff5d78810d1ba9423439a6a1bfef76081c0db06572b871c680 |

Each browser run compares 80 three-hour records per location including preceding three-hour rain sums and raw days 8–10 against the actual response. Three tabs start at Georgetown, so each surface has 3,200 distinct site-times. No accuracy or uptime conclusion follows from a single sweep. The offline evidence test checks recorded results only. No sensitive field inputs are stored.

The release matrix tests 1,600 site/variable/day combinations with approvals absent, revoked, duplicated candidates and synthetic scope controls. The same gate with no approval returns no derived values for the two locked sets (1,224 records). The existing static homepage directly displays raw data only. No authorized model release, actual approval, or live AI publication is simulated by the tests.

## Exact replay

Both prior GitHub jobs used the same Ubuntu image and thread settings. The failed job did not log the mismatching row or CPU model. With oneDNN restricted to SSE4.1 on AMD EPYC 9V74 the first lock had exactly one difference, Surama relative humidity at 2026-12-16 20 UTC (64.1500 to 64.1501), matching the reported maximum difference. This is a local reproduction of the symptom. It cannot establish which row changed on GitHub. A separate MKL_CBWR=AUTO experiment moved a second-lock value from 82.1979 to 82.1980. The audit now caps MKL, ATen and oneDNN at AVX2, selects the Haswell OpenBLAS path, clears the MKL override and limits numerical threads to one before import. Detailed mismatch reporting and a one-unit negative test preserve the original hash and exact-byte requirement. Neither committed forecast was changed.

See [enhanced soil assumptions](field_integration.md). No acceptance points assigned here.

## Reproduction

From the checkout with the existing pinned dependencies and original training ZIP, use a new scratch directory outside the checkout. The last three commands require network access. Do not substitute a relay, fixture or certificate bypass.

```sh
sha256sum index.html Guyana-Weather-Preview.html
python -m unittest research.test_night_evidence
node research/test_publication_matrix.mjs
bash research/check_phase1.sh
bash research/review_archives.sh "$ARCHIVE"
python research/browser_field_link.py
scratch=$(mktemp -d)
python research/astra_live_smoke.py "$scratch/api"
python research/astra_live_smoke_browser.py "$scratch/preview"
python research/public_origin_check.py "$scratch/public"
```

## Follow-up checks

The first version of the gate accepted a positive and a revoked decision together. Approvals now represent one current decision per location, variable, lead and model version. A missing, conflicting or duplicate decision withholds that result. Both input orders and duplicate approvals are tested across all 1,600 cases. A separate offline browser replay adds untrusted decision fields to the weather response and checks every rendered raw value against the unchanged hourly inputs. No outside service can supply an approval through this response path. These are controlled tests only.

After the change, the direct standalone 42-load sweep was repeated on the revised HTML recorded above. The public homepage and API schema are unchanged. The recorded [field check](validation_retained/20261216/nightdata.json) names the earlier tested commit. The 06 and 12 UTC wind captures have different receipt times. Both are replayed against the original model. They do not establish sustained refresh or prospective skill.
