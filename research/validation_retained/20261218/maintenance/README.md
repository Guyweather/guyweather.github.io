# December 18 maintenance checks

## Scheduled refresh

The GitHub event filter on ab077f281e5bd5cd4c9823580e9d08d21606d405 identifies [scheduled run 50246366019](https://github.com/Guyweather/guyweather.github.io/actions/runs/50246366019/job/154970868802). The retained receipt lines include the schedule marker. The first due slot at 06 UTC started at 07:14:33.472802 UTC and completed at 07:14:42.838943. The run was 3,693.47 seconds later than the requested 06:13 trigger. A full replay verified 36 site-days and 42 wind endpoints including two raw exclusions. As of 11 UTC the next trigger was still in the future. One completed slot provides no estimate of sustained cadence.

## Updated weather and isolated recovery

The research fits use eight explicit 00 UTC GFS cycles from November 28 through December 5, 2026. Complete ERA5 reanalysis covers November 29 through December 12. The two versions each use seven consecutive issues, six sites and 49 three-hour offsets from 24 through 168 hours. The two sets of 2,058 input rows overlap. The multi-output Ridge model estimates corrections to temperature, relative humidity and wind. Rainfall remains raw. These are retrospective training rows. None measures prospective skill.

The [monthly training workflow](https://github.com/Guyweather/guyweather.github.io/blob/2f0df34a8bfee970b143ee0d86086cd11021a780/.github/workflows/research-ridge.yml) requests the 18th of each month at 09:29 UTC. It uses the preceding data window anchored to that day. Missing reference values stop the fit. The existing historical six-family rehearsal remains separate. The first research fit uses a push trigger. It cannot demonstrate a completed monthly schedule. The runner stores coefficients as non-executable JSON. A separate read-only workflow checks GitHub log digests and performs rollback under a temporary research pointer. The raw GFS marker is simulated. No workflow writes to an active model registry or the website.

The first local bundle and source archive are retained on PR #5. Log retention has a finite lifetime. Durable retention of later versions beyond the job logs requires archiving each accepted evidence package. The runner's own hash confirms consistency only. Independent approval remains necessary.

## Reproduction

Use the Python environment from PR #5 at f3f8a0e134fe9eca21b8298b1946564392c8919b with the accompanying audit scripts copied into research. Keep the evidence folder outside the website. Point EVIDENCE to the directory containing this note, and ARCHIVE to the pinned original training ZIP.

```sh
python research/replay_rolling.py
python research/scheduled_coverage.py 2026-12-18T11:00:00+00:00 "$ARCHIVE" "$EVIDENCE/schedule.log"
(cd research && python -m unittest test_scheduled_coverage test_rolling_fit)
```

## Recovery evidence

The [initial hosted attempt](https://github.com/Guyweather/guyweather.github.io/actions/runs/50281803234) timed out during a TLS handshake to the GFS provider. Recovery correctly skipped the incomplete run. The revised scheduled code retries failed requests with bounded delays. A missing or invalid data response cannot substitute a different cycle. The December push uses a labelled archive replay. The scheduled execution path was tested separately in a local process using newly retrieved weather responses. Both local captures yielded the same coefficient JSON (version map SHA-256 f1737f04b5a58d608f9941ca56b9744cd42f2af78eb0e6c5418edda87fd00c62). Their full digests differ because the second retrieval has new timestamps. This is the same sample.

Use the following check to verify all nine hashes, reconstruct both fits from the second capture and exercise the research rollback. No real model is replaced.

```sh
python research/audit_hosted_fit.py "$EVIDENCE/local_fit.log" 2026-12-18T11:05:00+00:00
```

The [hosted fit](https://github.com/Guyweather/guyweather.github.io/actions/runs/50282210855/job/155091066888) reproduced the pinned archive. The first recovery job rejected terminal escapes in the downloaded logs. After changing the download to write directly to file, a [separate recovery run](https://github.com/Guyweather/guyweather.github.io/actions/runs/50282731438/job/155092825752) verified nine responses and both versions, rejected a damaged bundle and restored the previous research version. The recovery fix used a push with a pinned run ID. The next automatic workflow completion trigger remains to be observed. Run the same audit command on hosted_fit.log to reproduce this result. This file retains only the digest, coefficient and weather response lines.
