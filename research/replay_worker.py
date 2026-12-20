"""Verify retained scheduled data and recalculate withheld Ridge outputs."""
import base64
import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from verify_refresh import archive, audit, digest, require

WIND='69cd3a00a64c5ab0d316225720753203d719b15846235cb52e687a00202fab22'


def replay(log, slot, summary, get):
    with TemporaryDirectory() as tmp:
        capture=Path(tmp)/'worker.log'
        capture.write_text(log)
        files=archive(capture)
        meta={s.split()[2]:s.split()[3] for s in log.splitlines() if s.split()[1:2]==['CLOCK_FILE']}
        cycle=files[slot.strftime('cycle-%Y%m%dT%HZ.json')]
        actual,=[json.loads(line.partition(' ')[2]) for line in log.splitlines()
                 if line.partition(' ')[2].startswith('{"task": "cycle"')]
        require(actual==cycle)
        issue=slot-timedelta(hours=6)
        stem=issue.strftime('%Y%m%dT%HZ')
        source=files[stem+'.json']
        wind=files[stem+'.wind.json']
        ridge=files['withheld-ridge.json']
        require(meta[stem+'.json']==cycle['response_sha256']==wind['input_sha256']
                and meta[stem+'.wind.json']==cycle['wind_sha256']
                and wind['issued']==issue.isoformat() and wind['model_sha256']==WIND
                and source['received']==wind['received']==cycle['received']
                and wind['completed']==cycle['forecast_completed']
                and wind['publication_allowed'] is False and ridge['rejected']==[]
                and ridge['recovery']['rejected_corruption'] is True)
        require(datetime.fromisoformat(summary['completed'])<=datetime.fromisoformat(ridge['completed'])
                <=datetime.fromisoformat(summary['ready']))
        pilot=Path(__file__).with_name('pilot.json')
        names=sorted(json.loads(pilot.read_text()))
        grid={name:s['hourly'] for name,s in zip(names,json.loads(source['body']),strict=True)}
        expected={(site,d) for site in names for d in range(1,8)}
        for point in wind['wind_kmh']:
            site,d=point['site'],point['lead']
            require(type(d) is int and (site,d) in expected)
            expected.remove((site,d))
            valid=issue+timedelta(days=d)
            require(point['valid']==valid.isoformat()
                    and grid[site]['time'][24*d]==valid.strftime('%Y-%m-%dT%H:%M')
                    and point['raw']==grid[site]['wind_speed_10m'][24*d])
            # Preserve the two fixed exclusions in the pinned refresh worker.
            candidate=point['candidate']
            if site=='Karasabai' and d in (5,6):
                require(candidate is None)
            else:
                require(type(candidate) in (int,float) and math.isfinite(candidate) and candidate>=0)
        require(not expected)
        name=ridge['registry']
        require(re.fullmatch(r'\d{4}-\d\d-\d\d-\d+-[0-9a-f]{64}\.json',name))
        record=Path(tmp)/name
        raw=base64.b64decode(get('contents/withheld/'+name+'?ref=research/withheld-ridge-v1')['content'])
        require(digest(raw)==record.stem.split('-')[-1])
        record.write_bytes(raw)
        result=audit(capture,record,pilot)
        result.update(wind_inputs_checked=42,wind_raw_fallbacks=2,source_digest=cycle['response_sha256'],
                      registry=name,retained_ridge_sha256=meta['withheld-ridge.json'])
        return result
