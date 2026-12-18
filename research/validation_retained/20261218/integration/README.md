# December 18 · Monthly and six-hour integration

The automated research chain runs at six-hour intervals and on the 18th of each month. The monthly request is at 14:23 UTC. The refresh requests remain at 00:13, 06:13, 12:13 and 18:13 UTC. GitHub may delay execution. The first two scheduled captures preceded the integration. Do not count replays as new observations.

## What ran

1. [PR checks](https://github.com/Guyweather/guyweather.github.io/actions/runs/50313010635) at bb26a55c040e56809893a76b8efb357c406f5475 passed 142 Python tests plus the public browser job. The [clock](https://github.com/Guyweather/guyweather.github.io/actions/runs/50313172766/job/155196392262) replayed both scheduled records with the original wind archive. It fetched the 06 UTC issue and loaded the isolated monthly record from [the seed snapshot](https://github.com/Guyweather/guyweather.github.io/tree/7fd59967daac28d431ef7aa5ee860abd3952f6c2/withheld). This push verifies the consumer path.
2. [Fresh refit](https://github.com/Guyweather/guyweather.github.io/actions/runs/50313172723/job/155196391700) fetched ERA5 and all eight GFS cycles over the network. Two interrupted transfers succeeded on retry. The trigger was a push. Geography, time interval and training sample are unchanged from the earlier December trials.
3. [Automatic recovery](https://github.com/Guyweather/guyweather.github.io/actions/runs/50313854244/job/155198739148) checked nine source digests, restored both fit versions, rejected a corrupted copy, exercised isolated rollback and saved [a new data record](https://github.com/Guyweather/guyweather.github.io/blob/0fa3749226bf8317981f4da55200678d635448de/withheld/2026-12-05-50313172723-8aa4ac0b3c3b903ba9ec91a8a2a50393f3bc541c4dd761cee929d67b3bb81411.json). The writer only targets the research branch. Website and model release operations are absent.
4. [Fresh runner](https://github.com/Guyweather/guyweather.github.io/actions/runs/50313913744/job/155198942538) downloaded that new record, replayed scheduled run 50300927330, rejected an injected impossible temperature and checked that the main website file had the same Git blob before and after. Its output digest agreed with the original research record replay. The active marker in the rollback test is simulated. No production pointer is switched.

## Independent arithmetic check

The log excerpt retains the push event, record name, payloads and digest lines. Run the accompanying standard-library script with the exact seed file from the linked snapshot and the pilot coordinates. It does not import the original prediction code. It checks 294 site and lead rows, three withheld outputs each. The maximum discrepancy observed was 1.43e-14 or smaller.

```sh
python verify_refresh.py integrated.log 2026-12-05-50282210855-61e171efaed063d2c8120b68960d4698110450ba4e6ff9cd4d9d0e165ff4a413.json pilot.json
```

These are 882 numerical checks. They do not establish 882 independent observations. Rain remains raw. The short rolling Ridge exercise does not establish scientific suitability, prospective skill, or field accuracy. Current training uses eight midnight cycles and the refresh exercises all four issue hours. Treat generalization across issuance hours as unverified. Scheduled event evidence remains separate from the push results.
