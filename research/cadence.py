"""Report scheduled timing separately from forecast validity. Never award points."""
import json, re, subprocess, os
from datetime import datetime, timedelta, timezone

SLOT = timedelta(hours=6)
CRON = timedelta(minutes=13)


def timing(row):
    due, start, end, issue = [datetime.fromisoformat(row[k]) for k in
        ('scheduled_utc','triggered_utc','completed_utc','issue')]
    if (any(t.utcoffset()!=timedelta(0) for t in (due,start,end,issue)) or
        due.hour%6 or due.minute or due.second or due.microsecond or
        due-issue!=SLOT or not due<=start<=end<due+SLOT or
        (start-due).total_seconds()!=row['delay_seconds'] or
        row['publication_allowed'] is not False or row['status']!='withheld' or
        row['site_days']!=36 or row['task']!='cycle'):
        raise ValueError('Unusable receipt')
    return due,start,end


def compare(previous,current):
    due,start,end = timing(current)
    old,prior,done = timing(previous)
    return dict(slot=due.isoformat(), adjacent=(due-old==SLOT),
        after_cron_s=(start-due-CRON).total_seconds(),
        start_gap_s=(start-prior).total_seconds(),
        completion_gap_s=(end-done).total_seconds(),
        start_over_6h=start-prior>SLOT, completion_over_6h=end-done>SLOT)


def receipt(log,run):
    if not re.search(r'(?m)^\S+ Research only schedule 13 0,6,12,18 \* \* \* '+str(run)+r'\s*$', log):
        raise ValueError('Missing scheduled execution identity')
    row, = [json.loads(line.split(' ',1)[1]) for line in log.splitlines()
            if re.match(r'^\S+ \{"task": "cycle",',line)]
    timing(row)
    return row


def main():
    api='repos/'+os.environ['GITHUB_REPOSITORY']+'/actions/'
    def get(path):
        return json.loads(subprocess.check_output(['gh','api',api+path]))
    runs=get('workflows/phase1-clock.yml/runs?event=schedule&branch=main&per_page=10')['workflow_runs']
    trigger=os.environ.get('SOURCE_RUN')
    if trigger:
        index=next(i for i,r in enumerate(runs) if str(r['id'])==trigger)
        runs=runs[index:]
    previous=None
    warnings=0
    if len(runs)<2:
        raise ValueError('Insufficient scheduled history')
    for run in reversed(runs[:5]):
        rid=int(run['id'])
        if (run['event']!='schedule' or run['head_branch']!='main' or
            run['conclusion']!='success' or run['run_attempt']!=1):
            print('::warning::Unverified or retried scheduled run',rid)
            previous=None
            warnings+=1
            continue
        job,=[j for j in get(f'runs/{rid}/jobs')['jobs'] if j['name']=='audit' and j['conclusion']=='success']
        jid=int(job['id'])
        url=os.environ['GITHUB_API_URL']+'/'+api+f'jobs/{jid}/logs'
        log=subprocess.check_output(['curl','--fail','--silent','--show-error',
            '--location','--proto','=https','--retry','2','--max-time','25',
            '--header','@-',url],input=('Authorization: Bearer '+os.environ['GH_TOKEN']+'\n').encode()).decode('utf-8-sig')
        row=receipt(log,rid)
        print('AUDIT run',rid,'job',jid,'start',row['triggered_utc'])
        if previous:
            metrics=compare(previous,row)
            print('AUDIT interval',json.dumps(metrics,sort_keys=True))
            if not metrics['adjacent'] or metrics['start_over_6h'] or metrics['completion_over_6h']:
                print('::warning::Slot or six-hour timing exception ending at run',rid)
                warnings+=1
        previous=row
    print('AUDIT exceptions',warnings,'No automatic acceptance or publication.')


if __name__=='__main__':
    main()
