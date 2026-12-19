"""Research only. python research/refresh_budget.py [RUN_ID=job.log ...]
Without arguments replay five UTC receipts from Actions runs listed below.
With arguments supply decoded scheduled audit job logs in chronological order.
Confirm schedule provenance separately. This diagnostic never grants approval.
"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

SAMPLE = [
    [50300927330,"2026-12-18T12:00:00+00:00","2026-12-18T13:03:25.208233+00:00","2026-12-18T13:04:10.576513+00:00","2026-12-18T13:04:17.366249+00:00"],
    [50365985457,"2026-12-18T18:00:00+00:00","2026-12-18T18:57:09.350636+00:00","2026-12-18T18:58:02.612937+00:00","2026-12-18T18:58:06.219662+00:00"],
    [50423006190,"2026-12-19T00:00:00+00:00","2026-12-19T01:07:21.397693+00:00","2026-12-19T01:08:08.117017+00:00","2026-12-19T01:08:22.853434+00:00"],
    [50457187964,"2026-12-19T06:00:00+00:00","2026-12-19T06:58:32.725892+00:00","2026-12-19T06:59:17.207413+00:00","2026-12-19T06:59:20.818047+00:00"],
    [50489998683,"2026-12-19T12:00:00+00:00","2026-12-19T12:56:04.000024+00:00","2026-12-19T12:56:28.441451+00:00","2026-12-19T12:56:30.089683+00:00"],
]


def read_log(arg):
    run, path = arg.split("=", 1)
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    rows = [json.loads(x.split(" ", 1)[1]) for x in lines
            if x.partition(" ")[2].startswith('{"task": "cycle"')]
    row, = rows
    if row["publication_allowed"] is not False or row["status"] != "withheld" or row["site_days"] != 36:
        raise ValueError("unexpected cycle")
    return (int(run), row["scheduled_utc"], lines[0].split()[0],
            row["triggered_utc"], row["completed_utc"])


def audit(rows):
    if len(rows) < 2:
        raise ValueError("need consecutive receipts")
    prev = None
    seen = set()
    six = timedelta(hours=6)
    misses = 0
    for run, *times in rows:
        slot, first, start, end = map(datetime.fromisoformat, times)
        if any(t.utcoffset() != timedelta(0) for t in (slot, first, start, end)):
            raise ValueError("UTC required")
        cron = slot + timedelta(minutes=13)
        if run in seen or not cron <= first <= start <= end < slot + six or slot.timestamp() % 21600:
            raise ValueError("invalid cycle or duplicate run")
        seen.add(run)
        print(run, "cron_to_first_log", first-cron, "setup", start-first, "execution", end-start)
        if prev:
            if slot != prev[0] + six:
                raise ValueError("missing or duplicate slot")
            late = max(start-prev[1], end-prev[2]) > six
            misses += int(late)
            print("start_gap", start-prev[1], "completion_gap", end-prev[2],
                  "completion_overrun", max(timedelta(0), end-prev[2]-six), "breach", late)
        prev = slot, start, end
    return misses


if __name__ == "__main__":
    count = audit([read_log(x) for x in sys.argv[1:]] if sys.argv[1:] else SAMPLE)
    print("Intervals over six hours:", count)
    sys.exit(int(count > 0))
