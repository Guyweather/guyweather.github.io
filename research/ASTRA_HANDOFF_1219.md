# Phase 1 implementation handoff · December 19, 2026

Astra owns implementation. Five independent reviewers retain their existing schedules.
Research only, based on PR #5 at 51eb5e38a9c2727ee21a822b89e09143e53e333c. No publication or point changes.

## December 19 · Shared storage and recovery review

[Clean runner 50518666875](https://github.com/Guyweather/guyweather.github.io/actions/runs/50518666875/job/155878844088) ran 33 tests successfully at 73c2d3a2c7876798cf18e7305882f9c1ce1bf5c6. Add test_shared_refresh to the earlier unittest command. The runner reproduced all three synthetic crop deltas. The six additional tests use an in-memory transport. CI has read permission only.

Separate GitHub Contents experiment on research/refresh-race-1219 with an artificial January 2000 slot and a simulated clock, no forecasts or actual elapsed recovery window. Records from shared_refresh.claim and finish were sent through the GitHub connector. The gh CLI write path was not used in this experiment.

| Step | Evidence |
|---|---|
| Concurrent creation attempts | [Worker 1 created the lease](https://github.com/Guyweather/guyweather.github.io/commit/7dccbe17061a1d51750344b8973b7eb0f76df1fc). Second create returned HTTP 422, missing SHA. |
| Expired lease | [Worker 3 acquired generation 2](https://github.com/Guyweather/guyweather.github.io/commit/5be40fbc14c784b17f647d2b51d6a5de1c10bebe) using the initial blob version. |
| Delayed first writer | Update with old version 150a295c7f2cd3943ca04afa6f7c8e0aac3be2b1 returned 409. Re-read confirmed generation 2. Rejected calls leave no commit. |
| Recovered completion | [Final record](https://github.com/Guyweather/guyweather.github.io/blob/66aa0e078eb85b446a564723c85aa87d425dfe8d/refresh/20000101T00Z.json) verified by readback. The simulated 1200-second overrun was retained. |

This is an alternative to the local SQLite guard. Only the current blob version can finalize a slot. Recovery may repeat computation. The 20-minute lease exceeds the current 18-minute worker limit. Fail closed on transport errors and reconcile unknown writes from the remote record. A completed slot cannot be reclaimed through the adapter.

At f127291ec64f83a58c0ef328db93d9a9c16f1a05 the adapter reads the previous slot from the same storage branch before claiming. Missing or inconsistent history blocks computation. [35 tests passed](https://github.com/Guyweather/guyweather.github.io/actions/runs/50518793824/job/155879237124) including two new history cases. The [separate regression job](https://github.com/Guyweather/guyweather.github.io/actions/runs/50518793586/job/155879239355) also passed 14 tests. The earlier staging regression run was cancelled.

Remaining work includes verifying trusted write permissions and the actual gh write path from isolated workers, seeding the previous slot from verified scheduled evidence, reconciling outages and verifying real scheduled timing. No synthetic seed is valid for this purpose. The state branch research/refresh-state-v1 is reserved for future integration and must exist before use. The synthetic race branch is never an operational source. No production or schedule changes. No maintenance points claimed.

Run from research with Python 3.12

    python3 -m unittest test_astra_handoff test_crop_water test_fao56_example38
    python3 crop_pair.py

Local result 27 tests passed (15 new). The existing FAO-56 Example 38 day-one drainage discrepancy remains open. Daily balance gives 11.146 mm, printed 12 mm, immediate drainage 16.6 mm. Do not infer field validation.

## Maintenance

refresh_guard.py provides pre-wake planning, slot and input checks, an atomic single-host SQLite claim and completion accounting. Replayed scheduled runs 50300927330, 50365985457, 50423006190, 50457187964, 50489998683 with observed receipt and end times. Completion overruns in seconds were 0, 616.633772, 0, 0. This preserves the original timing failure. No claim about when data first became available. The guard is offline. A persistent runner or transactional shared state is required before use across isolated workers. A crash after claim leaves the slot blocked for reconciliation. No live cron changes. Verify host recovery and actual subsequent runs before accepting.

## AI

Replayed forward_local.build from c173643f438984a956c5e75dd757a60299553bde with its local.log and archive from job 155790338241 at 2026-12-19T12:56:51Z. Verified envelope and nested body hash separately and 864 unique predictions, 432 per variable, no fallback. Issue 06 UTC preceded the fixed 12 UTC start. Downstream 50490051322 has SHADOW only. Zero scored predictions from this run.

For subsequent captures call forward_receipt.verify with decoded downstream log, upstream run ID, parsed cycle and original decompressed source envelope bytes. Verify official scheduled first attempt, unique issue and GitHub log provenance independently. Structural checks do not prove skill, model execution or B001. Keep source and forward locks unchanged.

## ET0 and crop water

crop_pair.compare links consecutive site-origin days to dated_threshold_schedule. Historical weekly_eto.csv contains 156 site-origin groups and 1,056 pairs. In a synthetic dry field (1 ha, Kc 1.1, efficiency 0.8), mean paired GFS minus ERA5 differences are +1.19317 mm/day potential ETc and +1.49147 mm/day gross irrigation. Reset depletion per origin. No observed irrigation, deployment or field inference. Review paired timing and field feasibility independently.
