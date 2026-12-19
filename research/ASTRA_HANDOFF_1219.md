# Phase 1 implementation handoff · December 19, 2026

Astra owns implementation. Five independent reviewers retain their existing schedules.
Research only, based on PR #5 at 51eb5e38a9c2727ee21a822b89e09143e53e333c. No publication or point changes.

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
