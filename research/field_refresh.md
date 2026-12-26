# Six-hour field weather and wind research checks

This is a loopback research service for the six Region 9 sites. The public website is unchanged. The service runs while its Python process is active. It does not create a remote scheduler.

## Use

From the candidate root with the [review dependencies](phase1_review.md) and Node installed, run the following in a private working environment. Use a directory reserved for locally retrieved weather, outside the repository.

```sh
python research/local_field.py --refresh-dir "$HOME/guyweather-cycles"
```

Open the printed loopback address after the receipt is logged. Reload if the first request is still pending. The worker checks the preceding six-hour UTC cycle to allow a publication delay. An unavailable cycle leaves the field check disabled. It retries after 15 minutes and never substitutes an older cycle. The independent 40-location forecast above the form uses a different provider endpoint. No farm information is transmitted to the provider.

To include a separate wind comparison, supply the original trusted model archive as well.

```sh
python research/local_field.py --refresh-dir "$HOME/guyweather-cycles" --model-archive "$ARCHIVE"
```

The model file must match the pinned wind MLP hash before deserialization. A missing or changed model cannot enable AI output or remove raw weather. Each complete run can create one local wind record. It never replaces an older record. Field inputs and calculated irrigation amounts are not saved. For archived December 15 testing without collection, omit both arguments.

## Constraints

- Each issue must pass receipt, response hash, coordinate, unit, physical limit and hourly checks. All 36 raw-weather daily ET₀ calculations must succeed before use. The six days begin at the next Guyana midnight after receipt. Rain and solar intervals use the following hour boundary.
- The form binds to the weather record's SHA-256. It expires at the earliest of the next cycle check, six hours from receipt or the start of the first field day. An expired page requires reloading and confirming the dates. Availability may have gaps as a result. The service does not infer earlier availability from initialization.
- Only the exact 24-hour multiples within nominal days 1–7 are used for wind research. Karasabai days 5 and 6 retain raw wind. Rain remains raw, and no unverified LSTM sequence is synthesized. The saved wind results do not feed the field balance. No watering dates, quantities or operational approvals are released.
- The [December 16 capture](validation_retained/20261216/20261216T06Z.wind.json) records the real retrieval and model execution before the first forecast target. The receipt is developer evidence. A provider response and local timestamp alone do not authenticate first availability. Independent skill evaluation requires subsequent observations.

## Offline verification

```sh
(cd research && python -m unittest -v test_field_refresh)
python research/browser_field_link.py
python research/refresh_shadow.py "$ARCHIVE"
```

The final command checks the original weather and wind file digests, exact endpoint identities, fallback and raw values. Wind MLP replay permits an absolute floating point difference of 1e-10 km/h. The two earlier forecast commitments retain their separate byte-exact checks. A controlled clock exercises rollover and recovery. Multi-day unattended uptime remains unverified.
