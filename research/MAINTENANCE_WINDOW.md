# Prospective maintenance checks · 19 December 2026

Proposed to Integration and QA before the December 19 18 UTC results. Independent QA owns acceptance and the existing 10 points. No additional release authority or retrospective waiver.

## Recovery observation

Use the scheduled December 19 12 UTC receipt as the baseline. Observe the next four primary slots at 18, 00, 06 and 12 UTC. This covers each daily trigger once. Record the earlier 616.633772-second completion overrun and both subsequent compliant intervals separately. An independent decision may use the original acceptance contract. This proposed observation period is an engineering test, not a change to the checklist.

For each adjacent pair require actual UTC start gaps and actual UTC completion gaps of at most 21,600 seconds, with no rounding tolerance. Preserve scheduled origin, UTC issue, run ID, attempt, workflow and actual start and end. Require a new issue for each slot, 36 site-days, valid retained inputs, withheld outputs, verified registry and receipt readback. Report absolute offset from cron and slot separately. Do not infer an acceptable lateness threshold from observed delays.

## Failure handling

- Include all expected slots. Missing, failed, late beyond six hours, stale, incomplete or conflicting receipts interrupt the sequence. Record the exact exception. Preserve prior history. Count no substitutions, reruns or backfills as timely.
- Recover a lost storage record only from the actual first scheduled execution and original verified log. If no valid computation exists, label the gap explicitly, use the next real success as a new baseline after reconciliation and retain the incident. Never invent a prior timestamp or grant a synthetic lease.
- Any restarted window uses the same rules. Duplicate or stale workers cannot replace a stored receipt. Review monthly scheduled retraining, warning disposition, rollback and persistence separately. No automatic points.
- The four early trial windows are a separate diagnostic series. Report all windows even if they fail. The elapsed recovery drill is a controlled interruption on an isolated branch with real elapsed time. Neither is a replacement for any missing primary run. Keep diagnostic outputs out of the December forecast cohorts and off the public site.
