# Forecast preview and field diagnostic review

Based on the unchanged PR #3 revision 60e45fff. No operational connection between the two components.

## Browser

From the repository root, with Playwright and Chromium installed, set CHROME_BIN to the executable if using a system browser.

```sh
python research/build_preview.py
python research/browser_check.py --fixture
PREVIEW_URL="file://$PWD/Guyana-Weather-Preview.html" python research/browser_check.py --fixture
```

Each run checks 40 sites × 80 three-hour samples. Replace --fixture with a saved JSON list of 40 responses ordered by locations.json to replay a capture. The prior capture was replayed locally, and is not bundled. Browser time follows the capture. Invalid samples become dashes, with a partial warning. The temperature screen uses the same limits as eto_daily.py. A suspended page clears expired results on resume. The day check cannot establish the forecast's original issuance or skill.

## Research only

```sh
cd research
python -m unittest discover
python ai_promotion.py
for test in test*.mjs; do node "$test" || exit 1; done
```

See test_gfs_field_input.py for a runnable synthetic Lethem record set. Supply point data already mapped to the target site, in increasing UTC order. Use UTC datetimes for issued, available, valid and the decision time. The source label is a consistency check only. Verify source, actual availability, target interpolation, elevation, interval definitions and units independently before use. Do not relabel rolling forecasts or substitute archive download time for availability.

The adapter recovers hourly totals by differencing consecutive running totals with the same starting hour. For mean solar flux it first multiplies each mean by its interval duration in hours. A one-hour interval starts a new series directly. Supply the prefix from the start of each accumulation if needed. A coarse interval without an hourly predecessor fails. There is no interpolation or extension over missing lead hours.

Weather for a day uses 04 UTC through 03 UTC the next day. Rain and radiation use intervals ending 05 UTC through 04 UTC the next day. The test includes rain ending exactly at both boundaries. The baseline reports crop demand only. Soil scenarios remain non-actionable diagnostics. Review against independently extracted GFS records and independent ET₀ and balance calculations is outstanding. No model approval, scheduling or release is included.
