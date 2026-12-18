"""Account for scheduled six-hour slots only. Cross-check run IDs with GitHub."""
from datetime import datetime,timezone,timedelta
from contextlib import redirect_stdout
import json
from pathlib import Path
import re
import sys
from clock_receipts import audit

UTC=timezone.utc
FIRST=datetime(2026,12,18,6,tzinfo=UTC)
STEP=timedelta(hours=6)
OFFSET=timedelta(minutes=13)


def inventory(now, rows):
    if now.utcoffset()!=timedelta(0):
        raise ValueError('Expected UTC')
    by_slot={}
    seen=set()
    for run,slot,start,end in rows:
        if (run in seen or slot<FIRST or (slot-FIRST)%STEP or not
            slot+OFFSET<=start<=end<slot+STEP or end>now):
            raise ValueError('Duplicate run or invalid timing')
        seen.add(run)
        by_slot.setdefault(slot,[]).append((start,end,run))
    result=[]
    previous=None
    slot=FIRST
    while slot+OFFSET<=now:
        attempts=sorted(by_slot.get(slot,[]))
        info=dict(slot=slot.isoformat(),cron=(slot+OFFSET).isoformat(),
                  run_ids=[x[2] for x in attempts])
        if attempts:
            start,end,_=attempts[0]
            info.update(state='verified',started=start.isoformat(),completed=end.isoformat(),
                        cron_delay_s=(start-slot-OFFSET).total_seconds(),
                        gap_s=None if previous is None else (start-previous).total_seconds())
            previous=start
        else:
            info['state']='no_verified_receipt' if now>=slot+STEP else 'pending'
        result.append(info)
        slot+=STEP
    return result


def read_log(path, archive):
    log=Path(path).read_text(encoding='utf-8-sig')
    run,=re.findall(r'(?m)^\S+ Research only schedule 13 0,6,12,18 \* \* \* (\d+)\s*$',log)
    with redirect_stdout(sys.stderr):
        row=audit(log,Path(archive),['cycle'])['cycle']
    return (int(run),*(datetime.fromisoformat(row[k]) for k in
                       ('scheduled_utc','triggered_utc','completed_utc')))


if __name__=='__main__':
    cutoff,archive,*paths=sys.argv[1:]
    print(json.dumps(inventory(datetime.fromisoformat(cutoff),[read_log(p,archive) for p in paths]),indent=2))
