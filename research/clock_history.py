"""Record scheduled evidence only. No model loading, dispatch or forecast publication."""
import base64
import gzip
import hashlib
import json
import math
import re
import subprocess
import sys

from shared_refresh import (BRANCH, SIX, api, claim, encoded, finish, key,
                            prior_completion, require, time_of)

REPO = 'Guyweather/guyweather.github.io'
ROOT = 'repos/'+REPO+'/actions/'
LOCK = (50365985457,50423006190,50457187964,50489998683)
SITES = {'Annai','Aishalton','Rupunau','Lethem','Surama','Karasabai'}


def fetch(path):
    return subprocess.check_output(['gh','api',ROOT+path]+(['--allow-escape-sequences'] if path.endswith('/logs') else []),timeout=60)


def extract(log, run):
    lines = log.splitlines()
    require(sum(x.partition(' ')[2] == 'Research only schedule 13 0,6,12,18 * * * '+str(run)
                for x in lines)==1)
    entries = {}
    for line in lines:
        parts = line.split()
        if parts[1:2]==['CLOCK_FILE']:
            _,_,name,digest,size = parts
            require(name not in entries and 0<int(size)<2_000_000)
            entries[name] = [digest,int(size),'']
        elif parts[1:2]==['CLOCK_PART']:
            _,_,name,index,data = parts
            obj = entries[name]
            require(len(obj[2])==int(index) and int(index)+len(data)<=obj[1])
            obj[2] += data

    def read(name):
        digest,size,b64 = entries[name]
        require(len(b64)==size)
        data = gzip.decompress(base64.b64decode(b64,validate=True))
        require(hashlib.sha256(data).hexdigest()==digest)
        return json.loads(data)

    file, = [n for n in entries if re.fullmatch(r'cycle-\d{8}T\d\dZ.json',n)]
    cycle = read(file)
    slot = time_of(cycle['scheduled_utc'])
    require(file==slot.strftime('cycle-%Y%m%dT%HZ.json'))
    issue = time_of(cycle['issue']).strftime('%Y%m%dT%HZ')
    for ext,field in [('.json','response_sha256'),('.wind.json','wind_sha256')]:
        read(issue+ext)
        require(entries[issue+ext][0]==cycle[field])
    model = read('withheld-ridge.json')
    require(model['publication_allowed'] is False and model['issue']==cycle['issue']
            and model['raw_sha256']==cycle['response_sha256']
            and model['recovery']['rejected_corruption'] is True
            and not model['rejected'] and len(model['outputs'])==294)
    require({(x[0],x[1]) for x in model['outputs']}==
            {(site,lead) for site in SITES for lead in range(24,169,3)})
    for site,lead,t,rh,w in model['outputs']:
        require(all(math.isfinite(x) for x in (t,rh,w)) and 0<=rh<=100 and w>=0)
    return cycle, entries[file][0], entries['withheld-ridge.json'][0]


def scheduled(run):
    meta = json.loads(fetch(f'runs/{run}'))
    require(meta['id']==run and meta['workflow_id']==458794591
            and meta['event']=='schedule' and meta['run_attempt']==1
            and meta['head_branch']=='main' and meta['head_repository']['full_name']==REPO
            and meta['path']=='.github/workflows/phase1-clock.yml'
            and meta['conclusion']=='success')
    job, = [j for j in json.loads(fetch(f'runs/{run}/jobs'))['jobs']
            if j['name']=='audit' and j['conclusion']=='success']
    log = fetch("jobs/"+str(job['id'])+'/logs').decode('utf-8-sig')
    row, pin, ridge = extract(log,run)
    require(time_of(job['started_at'])<=time_of(row['triggered_utc']))
    return row,dict(source_run=run,source_job=job['id'],source_sha=meta['head_sha'],
                    cycle_sha256=pin,ridge_sha256=ridge)


def receipt(row, provenance, prior):
    slot = time_of(row['scheduled_utc'])
    start = time_of(row['triggered_utc'])
    end = time_of(row['completed_utc'])
    require(slot-SIX <= prior < slot)
    # Reuse validation with the observed timestamps. This is a retrospective
    # import, never evidence that a worker acquired a lease before execution.
    template = claim(None,slot,start,str(provenance['source_run'])+':1')
    record = finish(template,row,end,prior)
    return dict(record,**provenance,origin='scheduled_log_import',lease_acquired=False)


def persist(record):
    path = key(time_of(record['slot']))
    content = encoded(record).encode()
    try:
        api(path,dict(branch=BRANCH,message='Retain verified scheduled record '+path,
                      content=base64.b64encode(content).decode()))
    except subprocess.CalledProcessError:
        # Accept only an exact duplicate, never replace an occupied slot.
        pass
    obj = api(path+'?ref='+BRANCH)
    require(base64.b64decode(obj['content'])==content)
    print('Verified readback',path,obj['sha'])


def main(args):
    seed = args == ['seed']
    if seed:
        previous,_ = scheduled(LOCK[0])
        ids = LOCK[1:]
    else:
        require(len(args)==1 and args[0].isdigit())
        ids = [int(args[0])]
    for run in ids:
        row,info = scheduled(run)
        slot = time_of(row['scheduled_utc'])
        if seed:
            require(time_of(previous['scheduled_utc'])+SIX==slot)
            prior = time_of(previous['completed_utc'])
        else:
            prior = prior_completion(slot)
        record = receipt(row,info,prior)
        print('Verified',run,record['slot'],'completion overrun seconds',record['overrun_seconds'])
        persist(record)
        require(prior_completion(slot+SIX)==time_of(record['completed']))
        previous = row


if __name__ == '__main__':
    main(sys.argv[1:])
