# December 18 · Residual MLP training diagnostic

This is a development comparison on November and December 2025. Run the script alongside PR #5 at 7de0253f80d10802683f687d0f52b822802b4dfb with the original SHA-256 verified training archive. The existing receipt and test periods are unchanged. The diagnostic fits no rain model. Keep raw GFS rainfall.

Each fit uses a 15-day training window and the existing eight-day gap before ten validation days. There are 9,114 paired validation rows per variable per month with overlapping site and lead times. The model learns corrections to the raw forecast. It drops the two annual calendar features that have very little variation in short training windows. Bounded tanh hidden layers replace the previous hidden activation. The first variant trains on unscaled corrections. The second standardizes corrections exclusively on training data and reverses the transform when predicting. Physical violations revert to raw. This comparison changes several features from the original MLP and cannot isolate their individual effects.

The unscaled variant raised four convergence warnings. The standardized variant had zero warnings and zero physical fallbacks in six fits. Over both development windows the latter reduced pooled MAE relative to raw GFS by 44.0% for temperature, 32.0% for relative humidity and 30.1% for wind. The unscaled variant was slightly better on December temperature. Both windows informed development. Neither can establish prospective skill or justify release. Do not alter sealed forecasts, monthly acceptance or public settings. Independent assessment on untouched future periods remains necessary.

```sh
python research/refit_diagnostic.py "$ARCHIVE" --unscaled > unscaled.csv
python research/refit_diagnostic.py "$ARCHIVE" > standardized.csv
cmp unscaled.csv research/refit_unscaled.csv
cmp standardized.csv research/refit_standardized.csv
```
