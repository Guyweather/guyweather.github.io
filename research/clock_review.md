# Research clock · 17 December

The [retained records](validation_retained/20261217/clock) describe a manual start at 17:05 UTC. The cycle check selected the preceding 06 UTC GFS issue, verified the receipt, ran 42 wind checks and kept the results private. This second read of the same issue for the clock exercise is separate from the earlier retained capture. It provides no new independent forecast sample. The 12 UTC slot started over five hours late. It cannot count as an on-time trigger.

The monthly task is a bounded rehearsal against the pinned historical data. It reproduces the earlier 48-fit report. The convergence check held the candidate and the live model stayed unchanged. This does not imply current training data or monthly production retraining. The only pointer changes are in a disposable test directory.

The local runner records each start, failure and completion outside the website. It checks the current six-hour slot and UTC calendar month on startup, retries missing completions every 15 minutes and skips completed slots on restart. It does not backfill missed triggers. Use one worker per directory. Run from the candidate root with the existing project dependencies. The one-pass option exits after checking both slots.

```sh
work=$(mktemp -d)
python research/research_clock.py "$work" "$ARCHIVE" --once
(cd research && python -m unittest test_research_clock test_refresh_cadence)
```

Omit the one-pass option to run a foreground loop in an active research environment. Stopping the process stops the loop. No hosted timer, deployment or approval is created. The accelerated test covers five consecutive real issues with an artificial clock, including withholding at Guyana midnight. Unattended execution and a persistent independently reviewed candidate registry remain open.

## Withheld candidate storage

The later [monthly trial](validation_retained/20261217/registry/) used a separate private working directory. The runner now copies each fully verified candidate bundle into a versioned directory named withheld, alongside the report and manifest digests. Only complete copies are moved into place. The live pointer is never updated. The temporary pointer switch and corruption test remain isolated. Both monthly manifests and all 48 files were verified again after the process exited. The retained GitHub metadata contains no serialized models. The private working directory is local and does not constitute durable hosted storage.

Running the same slot again skipped the completed trial. The new trial produced the same diagnostic table and kept the prior raw GFS marker unchanged. The training data are still historical. No automatic approval path exists.
