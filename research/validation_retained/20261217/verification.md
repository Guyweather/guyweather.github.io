# Guyana Weather with AI • Phase 1 verification, 17 December 2026

The public weather page served all 40 locations in three separate checks. [Candidate 95a633a](https://github.com/Guyweather/guyweather.github.io/commit/95a633a7cd29f503199176bd28adb783f7c668a8) passed the [complete workflow](https://github.com/Guyweather/guyweather.github.io/actions/runs/50035827601). The code links below point to the tested version. This branch stores evidence.

## Public weather

Each direct Chromium run completed 42 loads with zero failures. Excluding repeated starts, each covered 40 locations × 10 days × 8 three-hour periods, giving 3,200 distinct rows and 12,800 values per run. The checks compared temperature, three-hour rainfall, wind and humidity with captured responses. The runs overlap and cannot be added together as separate forecast samples.

| Candidate | Public job | Stored capture | Wider regression suite |
|---|---|---|---|
| 8dab9bb | [Passed](https://github.com/Guyweather/guyweather.github.io/actions/runs/50033948991/job/154238584429) | [First](runner/) | Two LSTM values differed in the last decimal |
| b1bdf54 | [Passed](https://github.com/Guyweather/guyweather.github.io/actions/runs/50034912413/job/154241900190) | [Second](runner-154241900190/) | Extended ET₀ replay differed |
| 95a633a | [Passed](https://github.com/Guyweather/guyweather.github.io/actions/runs/50035827601/job/154245062956) | [Third](runner-154245062956/) | Passed |

Weather data from [Open-Meteo](https://open-meteo.com/) using NOAA GFS, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The captures preserve raw responses for replay. Independent QA confirmed the first public functionality check. Accuracy and sustained availability require separate evidence.

## Reproducibility and safeguards

The [final regression job](https://github.com/Guyweather/guyweather.github.io/actions/runs/50035827601/job/154245063522) passed 115 Python tests. After fixing arithmetic order, both frozen forecast files matched their original SHA-256 hashes on AMD EPYC. The extended ET₀ comparison reproduced 7,392 rows across 1,056 unique site-days. A repeat of the final batch implementation on Intel remains open. Negative and nonfinite rainfall now fail validation.

Publication tests blocked 1,600 default cases and 4,800 ambiguous decisions. All 1,224 locked rows remained withheld. Raw rainfall and raw days 8–10 remain protected. No AI or irrigation release was authorized.

## Scientific limits

The [FAO-56 comparison](https://github.com/Guyweather/guyweather.github.io/blob/95a633a7cd29f503199176bd28adb783f7c668a8/research/fao56_review.md) matched the printed crop evapotranspiration, crop and evaporation coefficients and start and end depletion on all 12 days. Drainage matched on 11 days. Day one gives 11.1459 mm using full precision versus 12 mm printed. Rounding the starting depletion could explain this difference. Independent review remains open. See the [daily results](https://github.com/Guyweather/guyweather.github.io/blob/95a633a7cd29f503199176bd28adb783f7c668a8/research/fao56_example38.csv).

These checks establish software behavior. Field accuracy, water savings and yield benefits remain unverified. The [acceptance ledger](https://github.com/Guyweather/guyweather.github.io/blob/main/PROGRESS.md) still records 20/100 at preparation. Independent QA controls further credit.
