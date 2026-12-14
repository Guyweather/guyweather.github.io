"""Run from repo root with Playwright Chromium. Optional captured Open-Meteo
40-point response in locations.json order for same-day replay (no publishing).
"""
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright

places = json.loads(Path('research/locations.json').read_text())
snapshot = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv)>1 else None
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
    route.fulfill(json=snapshot[i])


with sync_playwright() as pw:
    proxy = {'server':os.environ['HTTPS_PROXY']} if 'HTTPS_PROXY' in os.environ else None
    browser = pw.chromium.launch(executable_path=os.getenv('CHROME_BIN'),proxy=proxy)
    page = browser.new_page(viewport={'width':375,'height':820})
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.route(origin+'**', serve)
    api = 'https://api.open-meteo.com/**'
    if snapshot:
        page.route(api, replay)
    page.goto(os.getenv('PREVIEW_URL',origin+'preview.html'))
    el=page.locator
    assert el('#place option').all_text_contents()==[p['name'] for p in places]
    for i,p in enumerate(places):
        if not snapshot and p['name'] not in ('Georgetown','Lethem'):
            continue
        if el('#place').input_value()!=str(i):
            el('#place').select_option(str(i))
        el('#status').filter(has_not_text='Retrieving').wait_for(timeout=25000)
        assert el('#status').inner_text().startswith(p['name']+' · Retrieved'), el('#status').inner_text()
        assert el('#day option').count()==10 and el('#rows tr').count()==8
        assert el('#farm').is_visible()==p['region'].startswith('Region 9 ')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if snapshot:
            h=snapshot[i]['hourly']
            j=h['time'].index(el('#day').input_value()+'T00:00')
            assert abs(float(el('#rows tr').first.locator('td').nth(2).inner_text())-sum(h['precipitation'][j-2:j+1]))<.051
    print('Forecast coverage passed',len(places) if snapshot else 2,flush=True)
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
        el('#farm button').click()
        assert el('#feedback').inner_text().startswith('Check ')
        el('[name=crop_id]').select_option('cassava_first_year')
        if mode!='baseline':
            el('[name=texture]').select_option('loam')
            el('[name=groundwater_relevant]').select_option('false')
        for key,value in values.items():
            if el('[name='+key+']').is_visible():
                el('[name='+key+']').fill(value)
        el('#farm button').click()
        assert 'checks passed' in el('#feedback').inner_text(),el('#feedback').inner_text()
    el('[name=groundwater_relevant]').select_option('true')
    el('#farm button').click()
    assert 'Depth to groundwater' in el('#feedback').inner_text()
    page.route(api,lambda route:route.fulfill(status=503,body=''))
    el('#refresh').click()
    el('#status').filter(has_text='unavailable').wait_for()
    assert el('#result').is_hidden() and not errors,errors
    print('Dates, variables, input modes, groundwater and outage passed')
    browser.close()
