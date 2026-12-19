# Historical comparison for six Region 9 sites

[Completed research run](https://github.com/Guyweather/guyweather.github.io/actions/runs/50434927410) • [First incomplete run](https://github.com/Guyweather/guyweather.github.io/actions/runs/50434487116)

The December 6 and 7 noon UTC cycles produced 1,152 forecast pairs for December 7–11 at 12–17 UTC. The 720 distinct site-hour-variable references overlap across leads. These two cycles cannot support a statistical claim of general improvement or an operational release.

| Mean absolute error against ERA5 | Raw GFS Seamless | Candidate | Change in error |
|---|---:|---:|---:|
| Temperature (°C) | 1.274 | 1.432 | +12.4% |
| Relative humidity (percentage points) | 5.628 | 8.387 | +49.0% |
| Wind (km/h) | 3.355 | 2.777 | −17.2% |
| Precipitation (mm/hour) | 0.03646 | 0.03646 | unchanged raw |

Each row covers 288 pairs. Both issues show the same direction of change. Wind error rose at Aishalton (2.133 to 3.342 km/h) and across sites on day four (3.611 to 3.972). Exploratory removal of the two largest site gains, Surama and Karasabai, reverses the overall wind advantage (2.784 to 2.908). Retain all sites in the primary results.

### Interpretation and controls

The paired training archive ends November 25 at 23 UTC. We used the existing temperature and humidity LSTMs and wind MLP without fitting. Archived cycles are assigned simulated availability 8 h 25 min after initialization. Actual retrieval was in December after valid times. The simulation supplies complete day-one LSTM history, unlike the prospective cohort. Using raw day one as a sensitivity check yields MAEs of 1.586 °C and 8.928 percentage points. Investigate days two through four using separate development data. Do not tune to this comparison.

The first attempt stopped during validation of the full ten-day series. On the isolated branch the retry checked the four required meteorological fields at hours 24–29, 48–53, 72–77 and 96–101 in every required cycle. It omitted unrelated solar and out-of-window values from physical screening. December 8 at 12 UTC lacked required Aishalton temperature inputs. The 18 UTC request also returned HTTP 400. December 8 and 9 forecast origins were excluded in full before requesting reference scores. No gap filling. The December 15–18 prospective evaluation remains separate and unchanged.

In research run `python earlier_check.py earlier.log` and `python -m unittest test_earlier test_rain_history`. The retained pairs and hashes allow arithmetic replay without model dependencies. The five forecast tests and three rain tests passed locally. All results are retrospective and withheld pending independent review.

### Daily rainfall check

For eight 00 UTC GFS Seamless cycles (November 28 through December 5), sum 24 end-stamped precipitation hours from 05 UTC through 04 UTC the following day, covering midnight to midnight in Guyana. The six complete local lead days shared by every cycle give 48 pairs per lead (6 sites × 8 cycles), 288 forecasts and 78 unique site-days. Days overlap. No trained model enters this comparison.

| Local lead day | MAE (mm/day) | Mean GFS minus ERA5 (mm/day) |
|---|---:|---:|
| 1 | 0.915 | −0.898 |
| 2 | 0.913 | −0.875 |
| 3 | 0.775 | −0.658 |
| 4 | 0.811 | −0.493 |
| 5 | 0.786 | −0.373 |
| 6 | 0.889 | −0.282 |

Lower average rainfall could raise estimated irrigation demand in this sample. ERA5 is gridded reanalysis, so these differences cannot establish field bias or justify a correction. Keep rainfall raw.

Use [the retained monthly input](https://github.com/Guyweather/guyweather.github.io/blob/75b080b4d8028c2442c77d9733c06e9640e2130b/withheld/2026-12-05-50321443300-f3dbcb94320cd39897510fc89d036f6ef2b517a16298d20e944c0c76e7030fc2.json) with `python rain_history.py 2026-12-05-50321443300-*.json pilot.json` in the research directory. The script verifies the exact input digest.
