"""Prospective operational labels for verified external receipts. QA decision pending."""
import json
from pathlib import Path
from datetime import timedelta
from timed_audit import FIRST, SIX, ensure, utc

BEGIN = FIRST + 2*SIX  # December 20, 18 UTC. Never relabel earlier receipts.
CLOCKS = ('start', 'completed', 'ready')


def band(seconds):
    ensure(seconds >= 0)
    for limit, name in [(60,'excellent'), (300,'acceptable'), (900,'warning')]:
        if seconds <= limit:
            return name
    return 'failure'


def report(audit):
    rows = []
    previous = None
    for item in audit['slots']:
        slot = utc(item['slot'])
        if slot < BEGIN:
            continue
        ensure((slot-BEGIN) % SIX == timedelta(0))
        if 'problem' in item:
            rows.append(dict(slot=item['slot'], problem=item['problem'], status='failure'))
            previous = None
            continue
        stamps = [utc(item[k]) for k in CLOCKS]
        ensure(slot <= stamps[0] <= stamps[1] <= stamps[2] < slot+SIX)
        lag = (stamps[2]-slot).total_seconds()
        row = dict(slot=item['slot'], ready_lag_seconds=lag, ready_band=band(lag))
        if previous is not None:
            prior, times = previous
            ensure(slot-prior == SIX)
            excess = {k:max(0.,(end-start-SIX).total_seconds())
                      for k,start,end in zip(CLOCKS,times,stamps,strict=True)}
            delay = max(excess.values())
            row.update(overrun_seconds=excess, interval_band=band(delay),
                       status=band(max(lag,delay)))
        else:
            row.update(interval_band=None, status=band(lag))
        previous = slot, stamps
        rows.append(row)
    return dict(begin=BEGIN.isoformat(), slots=rows, qa_pending=True,
                automatic_approval=False, publication_allowed=False)


if __name__ == '__main__':
    result = report(json.loads(Path('timing.json').read_text()))
    print(json.dumps(result))
    Path('operational.json').write_text(json.dumps(result,indent=2))
    if any(r['status'] in ('warning','failure') for r in result['slots']):
        print('::warning::Operational timing needs investigation')
