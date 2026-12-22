"""Read-only component metadata plus evidence of successful exact-cycle delivery."""
import json
from datetime import datetime, UTC, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from urllib.request import urlopen
from timed_audit import ensure, utc, api, SIX
from verify_refresh import digest, archive

DOMAINS = ('ncep_gfs013','ncep_gfs025')
PILOT = json.loads(Path(__file__).with_name('pilot.json').read_text())
UNITS = dict(temperature_2m='°C',precipitation='mm',relative_humidity_2m='%',
             wind_speed_10m='km/h',shortwave_radiation='W/m²')


def address(issue):
    coords = lambda k: ','.join(str(PILOT[n][k]) for n in sorted(PILOT))
    return 'https://single-runs-api.open-meteo.com/v1/forecast?'+urlencode(dict(
        latitude=coords(0),longitude=coords(1),models='gfs_seamless',
        run=issue.strftime('%Y-%m-%dT%H:%M'),hourly=','.join(UNITS),
        timezone='GMT',wind_speed_unit='kmh',forecast_days=10))


def delivery(source, issue, row):
    start,ready = utc(row['start']),utc(row['ready'])
    sent,end = utc(source['requested']),utc(source['received'])
    ensure(row['replay']['issue']==issue.isoformat() and issue+SIX==utc(row['slot']))
    ensure(source['url']==address(issue) and issue<start<=sent<=end<=utc(row['completed'])<=ready)
    ensure(abs((parsedate_to_datetime(source['server_date'])-end).total_seconds())<=120)
    ensure(digest(source['body'].encode())==source['sha256'])
    times=[(issue+timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M') for i in range(240)]
    sites=json.loads(source['body'])
    ensure(len(sites)==len(PILOT)==6)
    for i,(name,d) in enumerate(zip(sorted(PILOT),sites,strict=True)):
        lat,lon=PILOT[name]
        ensure(d.get('location_id',0)==i and d['utc_offset_seconds']==0 and d['timezone']=='GMT'
               and abs(d['latitude']-lat)<=.10 and abs(d['longitude']-lon)<=.10
               and d['hourly_units']==dict(UNITS,time='iso8601') and d['hourly']['time']==times)
        for k in UNITS:
            vals=d['hourly'][k]
            ensure(len(vals)==240)
            for j,v in enumerate(vals):
                if j==0 and k in ('precipitation','shortwave_radiation') and v is None:
                    continue
                ensure(type(v) in (float,int) and
                       (-80<v<65 if k=='temperature_2m' else 0<=v<float('inf'))
                       and (k!='relative_humidity_2m' or v<=100))
    return dict(job=row['job'],issue=issue.isoformat(),request_utc=sent.isoformat(),
                delivered_by_utc=end.isoformat(),body_sha256=source['sha256'],
                request_duration_s=(end-sent).total_seconds(),receipt_to_ready_s=(ready-end).total_seconds(),
                first_available_utc=None,availability_to_ready_s=None,status='unverified')


def component(data,now):
    i,m,a=[data[k] for k in ('last_run_initialisation_time','last_run_modification_time',
                             'last_run_availability_time')]
    ensure(all(type(v) is int for v in (i,m,a)) and 0<i<=m<=a<=now.timestamp()
           and i%21600==0 and data['update_interval_seconds']==21600)
    return dict(issue=datetime.fromtimestamp(i,UTC).isoformat(),
                available=datetime.fromtimestamp(a,UTC).isoformat(),lag_s=a-i)


def snapshot(domain):
    ensure(domain in DOMAINS)
    url='https://api.open-meteo.com/data/'+domain+'/static/meta.json'
    evidence=dict(domain=domain,url=url,requested=datetime.now(UTC).isoformat())
    try:
        with urlopen(url,timeout=12) as r:
            ensure(r.url==url and r.status==200)
            body=r.read(65537)
            now=datetime.now(UTC)
            ensure(len(body)<=65536)
            evidence.update(received=now.isoformat(),date=r.headers.get('Date'),
                            sha256=digest(body),body=body.decode())
            ensure(abs((parsedate_to_datetime(evidence['date'])-now).total_seconds())<=120)
            evidence.update(component(json.loads(body),now))
    except (OSError,ValueError,KeyError,TypeError,OverflowError) as exc:
        evidence.update(error=type(exc).__name__,http=getattr(exc,'code',None))
    return evidence


def collect(audit,read):
    records=[]
    for row in audit['slots']:
        if 'problem' in row:
            records.append(dict(slot=row['slot'],problem=row['problem']))
            continue
        issue=utc(row['slot'])-SIX
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/'receipt.log'
            f.write_text(read(row['job']))
            source=archive(f)[issue.strftime('%Y%m%dT%HZ.json')]
            records.append(delivery(source,issue,row))
    return records


if __name__=='__main__':
    meta=[snapshot(d) for d in DOMAINS]
    rows=collect(json.loads(Path('timing.json').read_text()),lambda j:api(f'actions/jobs/{j}/logs',True))
    for m in meta:
        print('COMPONENT',json.dumps({k:v for k,v in m.items() if k!='body'}))
        for row in rows:
            if 'issue' in m and row.get('issue')==m['issue']:
                row.setdefault('component_available_utc',{})[m['domain']]=m['available']
    print('DELIVERY',json.dumps(rows))
    Path('provider.json').write_text(json.dumps(dict(components=meta,deliveries=rows,
        automatic_approval=False,publication_allowed=False),indent=2))
