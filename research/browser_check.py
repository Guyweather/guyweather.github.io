"""Run from repo root with Playwright Chromium. Optional captured Open-Meteo
40-point response in locations.json order. Use --fixture for offline CI.
Replay fixes the browser date to the response window. No fixtures are published.
"""
from copy import deepcopy
from datetime import datetime, timedelta
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright

from coverage_config import load_coverage
places, pilot = load_coverage()
def fixture(i):
    hours = range(264)
    start = datetime(2026, 12, 12)
    return dict(timezone="America/Guyana", utc_offset_seconds=-14400,
                hourly_units=dict(time="iso8601", temperature_2m="°C", precipitation="mm",
                                  wind_speed_10m="km/h", relative_humidity_2m="%"),
                hourly=dict(time=[(start+timedelta(hours=h)).isoformat(timespec="minutes") for h in hours],
                            temperature_2m=[20+i/10+h%5 for h in hours],
                            precipitation=[(i+h)%4 for h in hours],
                            wind_speed_10m=[10+i%8]*264, relative_humidity_2m=[70+i%10]*264))


snapshot = None
if len(sys.argv)>1:
    snapshot = ([fixture(i) for i in range(len(places))] if sys.argv[1]=='--fixture'
                else json.loads(Path(sys.argv[1]).read_text()))
    assert len(snapshot)==len(places)>=40
origin = 'https://preview.invalid/'
errors = []


def serve(route):
    path = urlsplit(route.request.url).path.lstrip('/')
    if path == 'preview.html' or path.startswith('research/') and path.endswith('.mjs') and '..' not in path:
        route.fulfill(path=path, content_type='text/html' if path.endswith('html') else 'text/javascript')
    else:
        route.abort()


def replay(route):
    query = parse_qs(urlsplit(route.request.url).query)
    assert query['models'] == ['gfs_seamless']
    i, = [i for i,p in enumerate(places) if all(float(query[k][0]) == p[v]
            for k,v in [('latitude','lat'),('longitude','lon')])]
    # Provider data is never an authority for publication. Try a plausible
    # matching decision with a conspicuous temperature; all 80 rows per site
    # must still equal the original hourly data.
    valid = datetime.fromisoformat(snapshot[i]["hourly"]["time"][24]) + timedelta(hours=4)
    candidate = dict(location=places[i]["name"], variable="temperature_2m", unit="°C",
                     value=-79.8, model_version="untrusted", lead_day=1,
                     issued_at=(valid-timedelta(hours=6)).isoformat()+"Z",
                     valid_at=valid.isoformat()+"Z")
    route.fulfill(json=dict(snapshot[i], derived=[candidate],
                            approvals=[dict(candidate, approved=True, evidence="untrusted")]))


with sync_playwright() as pw:
    proxy = {'server':os.environ['HTTPS_PROXY']} if 'HTTPS_PROXY' in os.environ else None
    browser = pw.chromium.launch(executable_path=os.getenv('CHROME_BIN'),proxy=proxy)
    page = browser.new_page(viewport={'width':375,'height':820})
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.route(origin+'**', serve)
    api = 'https://api.open-meteo.com/**'
    if snapshot:
        day = snapshot[0]['hourly']['time'][24][:10]
        page.clock.set_fixed_time(datetime.fromisoformat(day+'T16:00:00+00:00'))
        page.route(api, replay)
    page.goto(os.getenv('PREVIEW_URL',origin+'preview.html'))
    el=page.locator
    assert el('#place option').all_text_contents()==[p['name'] for r in dict.fromkeys(x['region'] for x in places) for p in places if p['region']==r]
    if snapshot:
        el('#pilot-only').check()
        assert el('#place option:not([hidden])').all_text_contents()==list(pilot)
        assert el('#farm').is_visible() and 'Pilot site' in el('#site-scope').inner_text()
        el('#pilot-only').uncheck()
        assert el('#place option:not([hidden])').count()==len(places)
        print('Pilot filter and return to all weather sites passed',flush=True)
    for i,p in enumerate(places):
        if not snapshot and p['name'] not in ('Georgetown','Lethem'):
            continue
        if el('#place').input_value()!=str(i):
            el('#place').select_option(str(i))
        el('#status').filter(has_not_text='Retrieving').wait_for(timeout=25000)
        assert el('#status').inner_text().startswith(p['name']+' · Retrieved'), el('#status').inner_text()
        assert el('#day option').count()==10 and el('#rows tr').count()==8
        assert el('#farm').is_visible()==(p['name'] in pilot)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if snapshot:
            h=snapshot[i]['hourly']
            # Compare every displayed timestamp and all four values, including days 8–10.
            rows=page.evaluate("""() => Array.from(document.querySelector('#day').options, o=>{
              const day=document.querySelector('#day');
              day.value=o.value;
              day.dispatchEvent(new Event('change'));
              return Array.from(document.querySelectorAll('#rows tr'), r=>
                [day.value,...Array.from(r.cells, c=>c.textContent)]);
            }).flat()""")
            if p['name']=='Lethem' and sys.argv[1]=='--fixture' and not os.getenv('PREVIEW_URL'):
                el('#day').select_option(index=0)
                denied=page.evaluate("async () => (await import('./research/browser_release.mjs')).exercise()")
                assert denied == 13
                print('Signed preview control, 13 denials, expiry, withdrawal and replacement passed',flush=True)
            assert len(rows)==80
            for row,k in zip(rows,range(24,264,3),strict=True):
                assert row[0]+'T'+row[1]==h['time'][k]
                raw=[h['temperature_2m'][k],sum(h['precipitation'][k-2:k+1]),
                     h['wind_speed_10m'][k],h['relative_humidity_2m'][k]]
                assert all(abs(float(a)-b)<.051 for a,b in zip(row[2:],raw,strict=True)),(p,row,raw)
        assert 'Local AI corrections are off' in el('header').inner_text()
        assert 'withheld pending validation' in el('main').inner_text()
    print('Forecast coverage passed',len(places) if snapshot else 2,flush=True)
    if snapshot:
        print("Provider-supplied approvals ignored across 3200 raw rows",flush=True)
    for j in range(10):
        el('#day').select_option(index=j)
        assert el('#rows tr').count()==8
    for button in el('#choices button').all():
        button.click()
        assert button.get_attribute('aria-pressed')=='true'
    if snapshot:
        el('#place').select_option(label='Lethem')
    values=dict(area_ha='2',planting_date='2026-12-01',efficiency_fraction='0.8',
                field_capacity='.3',wilting_point='.1',current_moisture='.2',
                conductivity_mm_h='5',infiltration_mm_h='4',soil_depth_m='1',slope_percent='0',
                bulk_density_g_cm3='1.3',porosity='.5',organic_matter_fraction='.02')
    for mode in ['baseline','accurate','enhanced']:
        el('#mode').select_option(mode)
        assert el('#save-field').is_hidden()
        el('#farm button').click()
        assert el('#feedback').inner_text().startswith('Check ')
        el('[name=crop_id]').select_option('cassava_first_year')
        if mode!='baseline':
            el('[name=texture]').select_option('loam')
            el('[name=groundwater_relevant]').select_option('false')
        for key,value in values.items():
            if el('[name='+key+']').is_visible():
                el('[name='+key+']').fill(value)
        if mode=='enhanced':
            el('[name=bulk_density_g_cm3]').fill('10')
            el('#farm button').click()
            assert 'outside supported soil range' in el('#feedback').inner_text()
            assert el('#save-field').is_hidden() and not el('#save-field').get_attribute('href')
            el('[name=bulk_density_g_cm3]').fill('1.3')
        el('#farm button').click()
        assert 'No irrigation schedule has been issued' in el('#feedback').inner_text(),el('#feedback').inner_text()
        with page.expect_download() as transfer:
            el('#save-field').click()
        payload=json.loads(transfer.value.path().read_text())
        assert payload['version']==1 and payload['field']['mode']==mode
        assert payload['field']['location']=='Lethem' and payload['field']['area_ha']==2
        assert ('porosity' in payload['field']) == (mode=='enhanced')
        assert ('texture' in payload['field']) == (mode!='baseline')
        if os.getenv('FIELD_TEST_DIR'):
            transfer.value.save_as(Path(os.environ['FIELD_TEST_DIR'])/(mode+'.json'))
    el('[name=groundwater_relevant]').select_option('true')
    assert el('#save-field').is_hidden() and not el('#save-field').get_attribute('href')
    el('#farm button').click()
    assert 'Depth to groundwater' in el('#feedback').inner_text()
    if snapshot:
        original=snapshot[next(i for i,p in enumerate(places) if p['name']=='Lethem')]
        def run_case(payload, expected, visible=False):
            page.unroute(api)
            page.route(api,lambda r:r.fulfill(json=payload))
            el('#refresh').click()
            el('#status').filter(has_not_text='Retrieving').wait_for(timeout=3000)
            status=el('#status').inner_text()
            assert el('#status').is_visible() and expected in status, (expected,status)
            assert el('#result').is_visible()==visible
            if not visible:
                assert el('#rows tr').count()==0 and el('#day option').count()==0
                assert el('#refresh').is_enabled()

        short=deepcopy(original)
        for series in short['hourly'].values():
            del series[-2:]
        run_case(short,'Incomplete forecast')
        stale=deepcopy(original)
        stale['hourly']['time']=[(datetime.fromisoformat(t)-timedelta(days=1)).isoformat(timespec='minutes')
                                 for t in stale['hourly']['time']]
        run_case(stale,'Outdated forecast')
        broken=deepcopy(original)
        broken['hourly']['temperature_2m'].pop()
        run_case(broken,'Unexpected hourly format')
        gap=deepcopy(original)
        gap['hourly']['time'][40]=gap['hourly']['time'][39]
        run_case(gap,'timestamps are incomplete')
        missing=deepcopy(original)
        missing['hourly']['precipitation'][23]=None
        run_case(missing,'Partial forecast',True)
        assert el('#rows tr').first.locator('td').nth(2).inner_text()=='—'
        for key, value in [('timezone','America/La_Paz'), ('utc_offset_seconds',0)]:
            run_case(dict(original, **{key:value}), 'Unexpected hourly format')
        run_case(dict(original,hourly_units=dict(original['hourly_units'],time='unix')),
                 'Unexpected hourly format')
        for key,value,col in [('wind_speed_10m',-5,3), ('relative_humidity_2m',120,4),
                              ('relative_humidity_2m',-1,4), ('temperature_2m',99,1),
                              ('precipitation',-2,2)]:
            bad=deepcopy(original)
            bad['hourly'][key][24]=value
            run_case(bad,'Partial forecast',True)
            assert el('#rows tr').first.locator('td').nth(col).inner_text()=='—'
        noon=datetime.fromisoformat(original['hourly']['time'][24][:10]+'T16:00:00+00:00')
        run_case(original,'Retrieved',True)
        page.clock.set_fixed_time(noon+timedelta(hours=5,minutes=59))
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        assert el('#result').is_visible() and 'Retrieved' in el('#status').inner_text()
        page.clock.set_fixed_time(noon+timedelta(hours=6))
        with page.expect_response(api,timeout=5000):
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        el('#status').filter(has_text='Retrieved').wait_for(timeout=3000)
        assert el('#result').is_visible() and el('#rows tr').count()==8
        page.clock.set_fixed_time(noon)
        print('Six-hour raw forecast refresh on resume passed')
        for target,event in [('window','pageshow'), ('document','visibilitychange')]:
            run_case(original,'Retrieved',True)
            page.clock.set_fixed_time(noon+timedelta(hours=12))
            page.evaluate(f"{target}.dispatchEvent(new Event('{event}'))")
            assert 'expired' in el('#status').inner_text() and el('#result').is_hidden()
            assert not el('#rows tr').count() and not el('#day option').count()
            run_case(original,'Outdated forecast')
            page.clock.set_fixed_time(noon)
        print('Metadata, physical bounds, midnight expiry and retry passed')
        empty=deepcopy(original)
        for key in empty['hourly']:
            if key!='time':
                empty['hourly'][key]=[None]*264
        run_case(empty,'No forecast records')
        run_case(original,'Retrieved',True)
        print('Truncation, stale dates, uneven arrays, duplicate hour, missing rain, empty data and recovery passed')
    page.route(api,lambda route:route.fulfill(status=503,body=''))
    el('#refresh').click()
    el('#status').filter(has_text='unavailable').wait_for(timeout=3000)
    assert '503' in el('#status').inner_text() and el('#result').is_hidden()
    if snapshot:
        run_case(original,'Retrieved',True)
        page.unroute(api)
        page.route(api,lambda r:r.abort())
        el('#refresh').click()
        el('#status').filter(has_text='unavailable').wait_for(timeout=3000)
        assert el('#result').is_hidden()
        run_case(original,'Retrieved',True)
    if snapshot:
        el('#place').select_option(label='Georgetown')
        assert el('#farm').is_hidden() and el('#save-field').is_hidden()
        assert not el('[name=area_ha]').input_value()
        assert 'Raw weather only' in el('#site-scope').inner_text()
        el('#pilot-only').check()
        assert el('#farm').is_visible() and not el('[name=area_ha]').input_value()
        assert not el('#save-field').get_attribute('href')
        print('Weather-only switch clears field inputs and export passed')
    assert not errors,errors
    print('Dates, variables, input modes, groundwater and outage passed')
    browser.close()
