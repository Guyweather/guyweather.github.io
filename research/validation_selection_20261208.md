# Independent selection audit — 2026-12-08
Source: Actions artifact 16147352214, SHA256 f838d1e1d81f3d5143772cf3a309c3c94719fd3d8d7f45a56c1e4388acd1c9ce; ZIP CRC clean. Actual CSVs read locally with pandas.
Recomputed minimum validation MAE per variable/location/lead from metrics.csv (five candidates, 168 groups, two splits, 1680 unique rows). Joined to selected_test.csv on those three keys: 168/168 selected model names match the validation minimum. This verifies selection consistency, not issuance provenance or absence of leakage.
Selected model counts:
|Variable|LightGBM|MLP|Ridge|Random forest|XGBoost|
|---|---:|---:|---:|---:|---:|
|Temperature|14|21|0|7|0|
|Humidity|6|32|4|0|0|
|Wind|0|42|0|0|0|
|Rainfall|5|37|0|0|0|
All 168 promotion labels remain blocked. LSTM absent. Raw rainfall retained.
Reproduction: read both CSVs; assert no duplicates on variable/location/lead/split/model; filter validation, sort by mae, drop duplicates on variable/location/lead, merge selected test on those keys and compare model names.
Next: persist full metrics before expiry; obtain LSTM export and issuance evidence; execute NOAA point extraction separately. No retraining or deployment.
