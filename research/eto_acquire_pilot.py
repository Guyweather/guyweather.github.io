"""Pilot acquisition: raw provider responses, no publication or inferred issuance."""
import json, pathlib, urllib.parse, urllib.request, urllib.error, time

def fetch_json(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(15 * (attempt + 1))

targets={"Aishalton","Annai","Karasabai","Lethem","Rupunau","Surama"}
def main():
    out=pathlib.Path("research/eto_pilot"); out.mkdir(exist_ok=True)
    sites=[s for s in json.load(open("research/locations.json")) if s["name"] in targets]
    assert {s["name"] for s in sites}==targets
    failures=[]
    for s in sites:
        p=dict(latitude=s["lat"],longitude=s["lon"])
        dates=dict(p,start_date="2025-09-01",end_date="2025-09-03",timezone="GMT",wind_speed_unit="kmh")
        requests=[
            ("elevation","https://api.open-meteo.com/v1/elevation",p),
            ("era5","https://archive-api.open-meteo.com/v1/archive",dict(dates,models="era5",hourly="shortwave_radiation,temperature_2m,relative_humidity_2m,wind_speed_10m")),
            ("gfs","https://previous-runs-api.open-meteo.com/v1/forecast",dict(dates,models="gfs_seamless",hourly=",".join("shortwave_radiation_previous_day"+str(i) for i in range(1,8))))]
        for label,base,params in requests:
            url=base+"?"+urllib.parse.urlencode(params)
            try:
                data=fetch_json(url)
                if data.get("error"): raise ValueError(data)
                if label=="elevation":
                    assert len(data["elevation"])==1 and data["elevation"][0] is not None
                else:
                    assert len(data["hourly"]["time"])==72
                    for key in params["hourly"].split(","):
                        assert len(data["hourly"][key])==72
                        if key.startswith("shortwave"): assert data["hourly_units"][key]=="W/m²"
                (out/(s["name"]+"_"+label+".json")).write_text(json.dumps(dict(request=url,response=data),indent=2))
                print(s["name"],label,"received",flush=True)
            except Exception as exc:
                failures.append(dict(site=s["name"],source=label,error=str(exc)))
            time.sleep(1)
    (out/"failures.json").write_text(json.dumps(failures,indent=2))
    if failures: raise SystemExit(str(failures))
if __name__=="__main__": main()
