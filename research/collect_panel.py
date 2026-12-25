"""Retrieve verified artifacts as data. Do not execute or extract arbitrary entries."""
from pathlib import Path
import io
import hashlib
import json
import re
import subprocess
import zipfile
from score_forward_panel import main, require

ROOT='repos/Guyweather/guyweather.github.io/actions/'
PIN='641b1e7948a4005b305b435df520281eda3c98501ed370c2858ab94a99a6eb80'


def get(path, binary=False):
    args=['gh','api',ROOT+path]
    if binary:
        args+=['--allow-escape-sequences']
    data=subprocess.check_output(args,timeout=60)
    return data if binary else json.loads(data)


def read_zip(data,folder):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        seen=set()
        for entry in archive.infolist():
            name=entry.filename
            if entry.is_dir():
                continue
            require(re.fullmatch(r'202612\d\dT(?:00|06|12|18)Z/(?:predictions|source|cycle|audit)\.json',name)
                    and 0<entry.file_size<3000000 and name not in seen)
            seen.add(name)
            dest=folder/name
            dest.parent.mkdir(exist_ok=True,parents=True)
            with dest.open('xb') as out:
                out.write(archive.read(entry))
        require(len(seen) in (4,8) and len({n.split('/')[0] for n in seen})*4==len(seen))


def collect(folder):
    events=get('workflows/validate-forward-batches.yml/runs?branch=main&event=workflow_run&created=2026-12-20..2026-12-27&per_page=100')
    require(events['total_count']<=100)
    ids=[50577302408]
    for r in events['workflow_runs']:
        if (r['conclusion']=='success' and r['run_attempt']==1
            and r['head_repository']['full_name']=='Guyweather/guyweather.github.io'
            and r['created_at'][:10]>='2026-12-20' and r['created_at'][:10]<='2026-12-27'):
            ids.append(r['id'])
    for n in ids:
        for artifact in get(f'runs/{n}/artifacts')['artifacts']:
            require(artifact['name']==f'research-verification-{n}' and not artifact['expired']
                    and artifact['size_in_bytes']<5000000)
            data=get("artifacts/"+str(artifact['id'])+"/zip",True)
            digest=hashlib.sha256(data).hexdigest()
            require('sha256:'+digest==artifact['digest'])
            if n==50577302408:
                require(digest==PIN)
            read_zip(data,folder)
            print('Retained input',n,artifact['id'],digest)


if __name__=='__main__':
    folder=Path('input_data')
    folder.mkdir()
    collect(folder)
    main(folder,'comparison')
