# Dated field diagnostics · December 18

The optional dual argument on field_diagnostic.evaluate and crop_water.dated_threshold_schedule enables the same early-wetting calculation. Existing callers retain the single-coefficient method. The browser, public website and production outputs are unchanged. The method has no release permission.

## Inputs

Use test_dual_schedule.py for a complete example. Require explicit total and readily evaporable water, initial surface depletion, initial wetted fraction, early timing and net refill increment (zero for continuous depth). Supply daily basal coefficient, maximum coefficient, exposed fraction and irrigation wetted fraction. State whether admitted rainfall wets the whole surface when rain is present. Changing root depth needs the existing added-layer depletion input when roots grow. Capillary rise, late wetting and mixed rain with partial irrigation are outside this method. Missing measurements must not be replaced by zeros.

The scheduler tests the dawn threshold and deducts infiltrating rain before computing a refill. It applies gross capacity, efficiency and the shared infiltration budget. The dated engine can replay an explicitly supplied net application. The forecast adapter does not import observed doses. Surface and root drainage are separate. Never add them as two losses from the root zone.

## Benchmark and limits

The corrected [FAO-56 Examples 35 and 38](https://www.wcc.nrcs.usda.gov/ftpref/wntsc/waterMgt/irrigation/fao56.pdf#page=331) supply the comparison. The arbitrary calendar dates only preserve consecutive days. Tests impose 40 mm on the first day. Subsequent doses are computed from the evolving state. The model selects day 12 and 28 mm. The existing equation replay and new dated path agree across all 12 days, including the daily evaporation coefficient, crop coefficient, adjusted ET, root and surface depletion and drainage. Both use the same root equation, so this is an integration test.

Printed drainage agrees on eleven dates. On day one 40 − 23.4 − 5.45412822 gives 11.14587178 mm. The printed table gives 12. The existing independent decimal check shows that rounding initial storage before subtracting ET can explain the discrepancy, but does not establish what the original spreadsheet did. Keep this open. No change was made to the published comparison targets.

The 1,000 randomized trials test conservation, capacity, rain partitioning and volume conversion. They provide no field evidence. Reproduce from research with the following command.

```sh
python -m unittest test_dual_schedule test_fao56_example38 test_drainage_precision test_field_diagnostic test_field_holdout test_cw001_independent
```
