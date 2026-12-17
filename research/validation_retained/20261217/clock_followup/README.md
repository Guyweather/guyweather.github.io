# December 17 recovery and offline capture

Both start receipts refer to the same 18 UTC slot. The first has no observed completion. A manual retry at 22:55 UTC recovered the 12 UTC issue. Count it once, as late and withheld. The completion receipt includes SHA-256 hashes for both JSON files beginning with 20261217. Local timestamps alone cannot prove independent issuance or uninterrupted scheduling.

To reproduce the offline browser check, use PR #5 commit 657591a5def6f912e30f162a6bcd4ac62948b9f5 with the two research files from this commit. Run CHROME_BIN=/path/to/chromium python research/check_notebook.py with Playwright installed. Synthetic test data only. No actual plot data available. Never commit private exports. Keep partial files outside the scorer. Verify observation method, provenance and all model inputs separately before evaluating a full row.
