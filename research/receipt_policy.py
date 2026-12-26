"""Reconcile only against an existing unique primary slot. Read-only."""
import base64,json,re,subprocess,time
from datetime import date,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from timed_audit import api,ensure,utc
from verify_refresh import archive,audit

def reconcile(kind,live,slot,run,pin,read=api):
    ensure(kind in ('primary','timed'))
    if kind=='timed':
        return dict(role='provisional',final=False)
    key=slot.strftime('refresh/%Y%m%dT%HZ.json')
    for attempt in range(7 if live else 1):
        try:
            obj=read('contents/'+key+'?ref=research/refresh-state-v1')
            break
        except subprocess.CalledProcessError:
            if not live or attempt==6:
                raise
            time.sleep(10)
    stored=json.loads(base64.b64decode(obj['content']))
    ensure(stored['state']=='done' and stored['slot']==slot.isoformat()
           and stored['origin']=='scheduled_log_import' and stored['source_run']==run
           and stored['cycle_sha256']==pin and stored['publication_allowed'] is False)
    return dict(role='reconciled',final=live,slot_key=key,receipt_blob=obj['sha'])


def calendar(issue,created,version):
    anchor=created.replace(day=18,hour=0,minute=0,second=0,microsecond=0)
    ensure(anchor<=created<anchor+timedelta(days=3) and created<issue+timedelta(hours=6))
    newest=date.fromisoformat(version)
    age=(issue.date()-newest).days
    ensure(newest==anchor.date()-timedelta(days=13) and 7<age<=46)
    next_month=(anchor.replace(day=1)+timedelta(days=32)).replace(day=18,hour=14,minute=23)
    return dict(version=version,age_days=age,next_schedule_utc=next_month.isoformat(),
                last_eligible_issue_date=str(newest+timedelta(days=46)),
                rollover_due=issue+timedelta(hours=6)>=next_month)


def monthly(log,issue):
    with TemporaryDirectory() as tmp:
        src=Path(tmp)/'job.log'
        src.write_text(log)
        saved=archive(src)['withheld-ridge.json']
        name=saved['registry']
        match=re.fullmatch(r'(\d{4}-\d\d-\d\d)-(\d+)-[a-f0-9]{64}\.json',name)
        ensure(match and saved['issue']==issue.isoformat() and saved['recovery']['rejected_corruption'] is True)
        version,run=match.groups()
        meta=api('actions/runs/'+run)
        ensure(meta['workflow_id']==459132428 and meta['event']=='schedule' and meta['head_branch']=='main'
               and meta['conclusion']=='success' and meta['id']==int(run) and meta['run_attempt']==1)
        path=Path(tmp)/name
        path.write_bytes(base64.b64decode(api('contents/withheld/'+name+'?ref=research/withheld-ridge-v1')['content']))
        result=audit(src,path,Path(__file__).with_name('pilot.json'))
        ensure(str(json.loads(path.read_bytes())['run'])==run and result['version']==version and result['values']==882)
        info=calendar(issue,utc(meta['created_at']),version)
        if info['rollover_due']:
            print('::warning::Prior monthly record still selected after next schedule')
        return dict(info,training_run=int(run),registry=name,replayed=result['values'],
                    discrepancy=result['max_abs_difference'],rejected=saved['rejected'])
