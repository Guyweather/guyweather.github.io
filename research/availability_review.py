"""CADENCE-02. Preserve strict timing history. Never infer publication from receipt."""
import json
from pathlib import Path
from timed_audit import SIX, utc, ensure, api
from operational_timing import BEGIN


def review(audit, read):
    rows=[]
    for item in audit['slots']:
        slot=utc(item['slot'])
        if slot<BEGIN:
            continue
        row=dict(slot=item['slot'],provider_available_utc=None,availability_to_ready_s=None,
                 status='unverified',gap_seconds=item.get('gap_seconds'))
        if 'problem' in item:
            row.update(status='investigate',problem=item['problem'])
        else:
            log=read(item['job'])
            cycle,=[json.loads(line.partition(' ')[2]) for line in log.splitlines()
                    if line.partition(' ')[2].startswith('{"task": "cycle"')]
            ensure(cycle['triggered_utc']==item['start'] and cycle['completed_utc']==item['completed']
                   and utc(cycle['issue'])==slot-SIX and utc(cycle['scheduled_utc'])==slot
                   and cycle['response_sha256']==item['replay']['source_digest'])
            start,received,done,ready=map(utc,(item['start'],cycle['received'],item['completed'],item['ready']))
            ensure(slot<=start<=received<=done<=ready)
            row.update(issue=cycle['issue'],job=item['job'],received_utc=cycle['received'],
                       launch_lag_s=(start-slot).total_seconds(),
                       start_to_receipt_s=(received-start).total_seconds(),
                       receipt_to_completed_s=(done-received).total_seconds(),
                       completed_to_ready_s=(ready-done).total_seconds(),
                       receipt_to_ready_s=(ready-received).total_seconds(),
                       freshness_review=ready-slot>SIX or item.get('within_bound') is False)
        rows.append(row)
    return dict(policy='CADENCE-02',slots=rows,qa_pending=True,automatic_approval=False,
                publication_allowed=False)


if __name__=='__main__':
    result=review(json.loads(Path('timing.json').read_text()),lambda j:api(f'actions/jobs/{j}/logs',True))
    print(json.dumps(result))
    Path('operational.json').write_text(json.dumps(result,indent=2))
    if any(r['status']=='investigate' or r.get('freshness_review') for r in result['slots']):
        print('::warning::Investigate missing cycle or freshness. Provider availability requires separate proof.')
