# December 18 · Training warnings

The [full check](https://github.com/Guyweather/guyweather.github.io/actions/runs/50314352730/job/155200452774) trained and reloaded 24 models on the updated data in isolation. The 40-iteration baseline MLP warned for temperature, humidity and wind. All models stayed withheld.

The accompanying diagnostic applies the previously explored standardized correction method to the same recent training inputs. It drops annual features, learns standardized differences from GFS with bounded hidden activations and uses a 250-iteration budget. Temperature, humidity and wind stopped at 47, 61 and 28 iterations respectively without convergence warnings. No fitted values breached the physical checks. This result is limited to the training sample. It provides no evidence about unseen errors. No rainfall changes or model substitutions were made.

Copy residual_probe.py alongside monthly_family_check.py from PR #5 at b1618a4ce434480a7054384564c8cd782a17643b. Use the original JSON filenames in the [verified research snapshot](https://github.com/Guyweather/guyweather.github.io/tree/0fa3749226bf8317981f4da55200678d635448de/withheld). Both captures use the same sample and gave identical diagnostic summaries locally with NumPy 2.3.5 and scikit-learn 1.8.0.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python research/residual_probe.py "$RECORD"
```
