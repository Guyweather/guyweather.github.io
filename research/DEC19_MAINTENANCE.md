# December 19 maintenance evidence

## Primary clock

The [seed runner](https://github.com/Guyweather/guyweather.github.io/actions/runs/50519234007) verified first-attempt scheduled jobs on main. It recomputed the cycle and model digests, checked 294 endpoints and 36 site-days per cycle, wrote the [stored records](https://github.com/Guyweather/guyweather.github.io/tree/7c7be487d18f502bedfdf449796aed577150bec5/refresh) and retrieved each through GitHub. The [scheduled follower](https://github.com/Guyweather/guyweather.github.io/blob/7343f958b7c82679e690044630a59bc13cf36537/.github/workflows/phase1-research-receipts.yml) preserves the original run identity. It writes only scheduled successes and requires the immediately previous slot. A gap, inconsistency, or different existing record requires reconciliation. The original operational timing audit remains authoritative.

| Scheduled UTC | Source run | Completion gap | Overrun |
|---|---|---|---|
| Dec 19 00 | 50423006190 | 6:10:16.633772 | 616.633772 s |
| Dec 19 06 | 50457187964 | 5:50:57.964613 | 0 s |
| Dec 19 12 | 50489998683 | 5:57:09.271636 | 0 s |

## Additional recovery evidence

[Three fresh GitHub jobs](https://github.com/Guyweather/guyweather.github.io/actions/runs/50519486868) used the shared adapter and actual GitHub writes in the separate research/refresh-race-1219 branch. Job 155881401160 saved an incomplete synthetic slot. Job 155881479132 blocked early takeover, acquired generation 2 at simulated expiry, rejected the stale writer with HTTP 409 and committed the result. Job 155881531249 independently fetched blob 1aab4e96d9612094cb333588e5853b1998a457b3. The time and weather inputs were simulated. The test provides no new interval.

## Timing trial

The [read-only trial](https://github.com/Guyweather/guyweather.github.io/blob/84482211a35792f9137c739eb7b3835d495d35b9/.github/workflows/phase1-early-trial.yml) requests preparation seven minutes before each of four UTC slots, beginning December 19 at 18 UTC. Only windows through December 20 at 12 UTC are permitted by the code. Retire the dated workflow after the last window since cron has no year field. The trial checks the issue and cannot publish. Compare all trial intervals separately, including misses. Never combine fastest times across streams, replace original timings, add holdout samples or claim scheduled primary credit from this experiment.

Independent reviewers should check the unmodified acceptance criteria. No credit claimed.
