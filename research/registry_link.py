"""Data-only monthly records. Never load executable files or enable publication."""
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
import base64,gzip,io,json,math,re,sys
from recover_fit import check,digest,extract,predict,recover

ROOT=Path(__file__).parent
UTC=timezone.utc
DAY=timedelta(days=1)


def pack(payload,pin,stream,run):
    if not re.fullmatch('[1-9][0-9]{0,17}',str(run)):
        raise ValueError('Invalid source run')
    obj=check(payload,pin)
    newest=max(obj['versions'])
    data=dict(run=str(run),pin=pin,coefficients=payload.decode(),weather=stream)
    raw=json.dumps(data,separators=(',',':'),sort_keys=True).encode()
    name=f'{newest}-{run}-{digest(raw)}.json'
    load(name,raw)
    return name,raw


def load(name,raw):
    if len(raw)>600000:
        raise ValueError('Oversize record')
    data=json.loads(raw)
    payload=data['coefficients'].encode()
    obj=check(payload,data['pin'])
    latest=max(obj['versions'])
    if name!=f"{latest}-{data['run']}-{digest(raw)}.json":
        raise ValueError('Record digest mismatch')
    compressed=base64.b64decode(data['weather'],validate=True)
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as source:
        block=source.read(3000001)
    if len(block)>3000000:
        raise ValueError('Oversize weather data')
    sources=json.loads(block)
    if {k:digest(v.encode()) for k,v in sources.items()}!=obj['sources']:
        raise ValueError('Weather hashes differ')
    return obj,recover(payload,data['pin'])


def from_log(log,run):
    payload,pin=extract(log)
    checksum,=re.findall(r'(?m)^\S+ INPUT_SHA ([a-f0-9]{64})\s*$',log)
    stream=''
    for index,chunk in re.findall(r'(?m)^\S+ INPUT_CHUNK (\d+) ([A-Za-z0-9+/=]+)\s*$',log):
        if int(index)!=len(stream):
            raise ValueError('Source gap')
        stream+=chunk
    if digest(stream.encode())!=checksum:
        raise ValueError('Source digest')
    return pack(payload,pin,stream,run)


def evaluate(obj,record,issue):
    sites=json.loads((ROOT/'pilot.json').read_text())
    newest=max(obj['versions'])
    age=(issue.date()-date.fromisoformat(newest)).days
    if not 7<age<=46:
        raise ValueError('Stale or future version')
    model=obj['versions'][newest]
    out=[]
    for name,site in zip(sorted(sites),json.loads(record['body']),strict=True):
        h=site['hourly']
        lat,lon=sites[name]
        if not (abs(site['latitude']-lat)<=.10 and abs(site['longitude']-lon)<=.10):
            raise ValueError('Site alignment')
        for k in range(24,169,3):
            valid=issue+timedelta(hours=k)
            if h['time'][k]!=valid.strftime('%Y-%m-%dT%H:%M'):
                raise ValueError('Time alignment')
            raw=[h[v][k] for v in obj['features'][:4]]
            phase=math.tau*valid.hour/24
            y=predict(model,raw+[k//24,lat,lon,math.sin(phase),math.cos(phase)])
            if not (-80<y[0]<65 and 0<=y[1]<=100 and y[2]>=0):
                raise ValueError('Rejected nonphysical version')
            out.append([name,k,*y])
    if len(out)!=294:
        raise ValueError('Incomplete output')
    return out


def attach(folder,row,paths):
    from field_refresh import read_snapshot
    issue=datetime.fromisoformat(row['issue'])
    source=folder/issue.strftime('%Y%m%dT%HZ.json')
    snapshot=read_snapshot(source,issue,row['response_sha256'])
    if row['publication_allowed'] is not False or row['status']!='withheld':
        raise ValueError('Unexpected cycle state')
    failed=[]
    for path in sorted(paths,reverse=True):
        try:
            obj,receipt=load(path.name,path.read_bytes())
            values=evaluate(obj,json.loads(source.read_bytes()),issue)
        except (ValueError,KeyError,TypeError,OverflowError,OSError,EOFError,AttributeError,IndexError) as exc:
            failed.append([path.name,type(exc).__name__])
            continue
        done=datetime.now(UTC)
        if not snapshot.usable(done):
            raise ValueError('Cycle expired')
        data=dict(issue=row['issue'],completed=done.isoformat(),registry=path.name,
                  recovery=receipt,rejected=failed,raw_sha256=snapshot.digest,
                  outputs=values,targets=obj['targets'],publication_allowed=False)
        raw=json.dumps(data,allow_nan=False,separators=(',',':')).encode()
        (folder/'withheld-ridge.json').write_bytes(raw)
        print('RIDGE_RESTORED',path.name,'endpoints',len(values),'excluded',failed,
              'sha256',digest(raw),'hold_independent_review',flush=True)
        return
    raise ValueError('No verified research bundle. Raw GFS unchanged: '+str(failed))


if __name__=='__main__':
    log,run,destination=sys.argv[1:]
    name,raw=from_log(Path(log).read_text(encoding='utf-8-sig'),run)
    (Path(destination)/name).write_bytes(raw)
    print(name)
