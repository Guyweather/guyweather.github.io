# Dated scheduler evidence

Use [PR #5 at 51eb5e3](https://github.com/Guyweather/guyweather.github.io/commit/51eb5e38a9c2727ee21a822b89e09143e53e333c). Copy test_dry_tomato.py alongside crop_water.py. In research, run the following.

```sh
python -m unittest test_dry_tomato test_dual_schedule test_fao56_example38 test_drainage_precision test_field_diagnostic test_field_holdout test_cw001_independent
```

The [FAO-56 PDF](https://www.wcc.nrcs.usda.gov/ftpref/wntsc/waterMgt/irrigation/fao56.pdf) gives Example 37 on printed page 168 and the corrected examples at the end. For the dry tomato test, both dated methods reproduce daily stress, ET and end-of-day depletion at printed precision on all ten days. The dual check uses zero surface evaporation, which reduces the calculation to the same single-coefficient problem. The exact geometric storage curve independently checks the recurrence without daily rounding.

The accompanying CSV covers corrected Example 38. The columns labelled printed contain the published comparison values. All depths are millimetres. The integrated path reproduces the day-12 refill of 28 mm and all printed ET and root depletion values. Day-one deep drainage is 11.14587178 mm compared with the printed 12 mm. Preserve this exception. No acceptance claim for field accuracy or release.