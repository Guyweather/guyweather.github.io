"""Independent retrospective raw GFS and ERA5 daily ET0 calculations. Offline only."""
import json,csv,gzip,hashlib,argparse,math
from pathlib import Path
from math import exp,log,sin,cos,acos,tan,sqrt,pi,fsum
from urllib.parse import parse_qs,urlsplit
from datetime import datetime,timedelta,timezone
from email.utils import parsedate_to_datetime
from zipfile import ZipFile
from statistics import mean
import pandas as pd
a=argparse.ArgumentParser()
a.add_argument('archive',type=Path)
root=Path(__file__).resolve().parent
a.add_argument('--out',type=Path,required=True)
args=a.parse_args()
if not __debug__: raise RuntimeError('Assertions required')
start=datetime(2026,6,1,tzinfo=timezone.utc)
H=timedelta(hours=1)
D=24*H
names='Aishalton Annai Karasabai Lethem Rupunau Surama'.split()
xs=[2.53,3.95,4.03,3.38,2.85,4.13]
ys=[-59.32,-59.13,-59.53,-59.8,-59.25,-59.06]
variables=['temperature_2m','relative_humidity_2m','wind_speed_10m']
units={'time':'iso8601','temperature_2m':'°C','precipitation':'mm','relative_humidity_2m':'%','wind_speed_10m':'km/h','shortwave_radiation':'W/m²'}
anchor=root/'validation_retained/20261214'
def check(path,sha):
 with Path(path).open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==sha
check(args.archive,'e27c85e99192d3170a5c4f1b1b0b7c1fb96a9154bf20eacf1f402f8c3ca5d723')
check(anchor/'flux.zip','2c360bbe49cedfd4ab4d75d42234d85f7c5b9948ac891359165f9c1b0a503dcb')
check(anchor/'eto_daily.csv.gz','b6a8aead52f2c73f677ea7922b812709c2cb814b149fcf2c1cf6c725ed0c8f9a')
def pm(data,k,lat,z,day):
 t,rh,w=[data[x][k:k+24] for x in variables]
 flux=data['shortwave_radiation'][k+1:k+25]
 assert len(t)==len(rh)==len(w)==len(flux)==24
 assert -80<min(t)<=max(t)<65 and 0<=min(rh)<=max(rh)<=100 and min(w)>=0 and min(flux)>=0
 mn,mx=min(t),max(t)
 tm=(mn+mx)/2
 vap=lambda v:.6108*exp(17.27*v/(237.3+v))
 e=(vap(mn)*max(rh)+vap(mx)*min(rh))/200
 vpd=.5*(vap(mn)+vap(mx))-e
 slope=vap(tm)*4098/(tm+237.3)**2
 gamma=.000665*101.3*(1-.0065*z/293)**5.26
 u=mean(w)/3.6*4.87/log(672.58)
 phi=lat*pi/180
 theta=day*2*pi/365
 decl=.409*sin(theta-1.39)
 sunset=acos(-tan(phi)*tan(decl))
 ra=(1440*.082/pi)*(1+.033*cos(theta))*(cos(phi)*cos(decl)*sin(sunset)+sunset*sin(phi)*sin(decl))
 rs=fsum(flux)*36/10000
 sky=min(1,max(.3,rs/((.75+.00002*z)*ra)))
 lw=4.903e-9*mean((v+273.16)**4 for v in (mn,mx))*(.34-.14*sqrt(e))*(1.35*sky-.35)
 return max(0,(.408*slope*(.77*rs-lw)+gamma*900/(tm+273)*u*vpd)/(slope+gamma*(1+.34*u)))
def hours(t,n):return [(t+i*H).strftime('%Y-%m-%dT%H:%M') for i in range(n)]
with ZipFile(args.archive) as z:
 data=pd.read_parquet(z.open('paired.parquet'),columns=['time','lead','location','lat','lon']+variables)
df=data[(data.time>='2026-06-01')&(data.time<'2026-11-26')].sort_values(['location','lead','time'])
assert len(df)==42*4272
locked={}
for row in csv.DictReader(gzip.open(anchor/'eto_daily.csv.gz','rt')):
 key=row['site'],row['day']; assert locked.setdefault(key,float(row['reference']))==float(row['reference'])
assert len(locked)==1056
era={}; elevations={}; labels=hours(start,4272)
with ZipFile(anchor/'flux.zip') as z:
 for site,lat,lon in zip(names,xs,ys,strict=True):
  weather=df[df.location==site]
  assert (weather.lat==lat).all() and (weather.lon==lon).all() and weather.time.tolist()==labels*7
  assert (weather.groupby('time')[variables].nunique()==1).all().all()
  values=weather[weather.lead==1][variables].to_dict('list')
  radiation=json.loads(z.read(site+'_era5.json'))['response']
  assert radiation['hourly']['time']==labels and radiation['hourly_units']['shortwave_radiation']=='W/m²'
  values['shortwave_radiation']=radiation['hourly']['shortwave_radiation']
  elevations[site]=radiation['elevation']
  for offset in range(1,177):
   day=(start+offset*D).date()
   era[site,str(day)]=pm(values,offset*24+4,lat,elevations[site],day.timetuple().tm_yday)
delta=max(abs(locked[k]-v) for k,v in era.items())
print('ERA5 independent',len(era),'max difference',delta)
assert delta<5.01e-9
packed=root/'validation_retained/20261217/weekly.json.gz'
check(packed, (root/'weekly.sha256').read_text().strip())
batch=json.loads(gzip.decompress(packed.read_bytes()))
assert len(batch)==26
results=[]
for i in range(26):
 issue=start+7*i*D
 f=batch[i]
 assert hashlib.sha256(f['body'].encode()).hexdigest()==f['sha256']
 u=urlsplit(f['url']); q=parse_qs(u.query)
 assert u.netloc=='single-runs-api.open-meteo.com' and q['models']==['gfs_seamless'] and q['run']==hours(issue,1)
 assert [float(v) for v in q['latitude'][0].split(',')]==xs and [float(v) for v in q['longitude'][0].split(',')]==ys
 rx=datetime.fromisoformat(f['received'])
 assert issue+8*D<datetime.fromisoformat(f['requested'])<=rx
 assert abs((parsedate_to_datetime(f['server_date'])-rx).total_seconds())<=120
 for j,(site,x) in enumerate(zip(names,json.loads(f['body']),strict=True)):
  assert x.get('location_id',0)==j and x['hourly_units']==units and x['timezone']=='GMT' and x['utc_offset_seconds']==0
  assert abs(x['latitude']-xs[j])<=.1 and abs(x['longitude']-ys[j])<=.1 and x['elevation']==elevations[site]
  h=x['hourly'];assert h['time']==hours(issue,240)
  for v in set(units)-{'time'}:
   assert len(h[v])==240 and all(type(y) in (float,int) and math.isfinite(y) for y in h[v][int(v in ('precipitation','shortwave_radiation')):])
  assert min(h['precipitation'][1:])>=0
  for d in range(1,8):
   day=(issue+d*D).date()
   if day>(start+176*D).date():continue
   k=d*24+4
   pred=pm(h,k,xs[j],x['elevation'],day.timetuple().tm_yday)
   rain=fsum(h['precipitation'][k+1:k+25]); ref=era[site,str(day)]
   results.append(dict(site=site,day=str(day),issue=issue.isoformat(),offset=d,gfs=pred,rain=rain,era5=ref,error=pred-ref))
assert len(set((r['site'],r['day']) for r in results))==len(results)
assert len(results)==1056
print('weeks',len(set(r['issue'] for r in results)),'targets',len(results))
for site in ['ALL']+names:
 err=[r['error'] for r in results if site=='ALL' or r['site']==site]
 print(site,len(err),'MAE',mean(map(abs,err)),'RMSE',sqrt(mean(e*e for e in err)),'bias',mean(err))
with args.out.open('x') as f:
 w=csv.DictWriter(f,list(results[0]));w.writeheader();w.writerows(results)

with (root/'weekly_eto.csv').open() as f:
 table=list(csv.DictReader(f))
assert len(table)==len(results)
for got, expected in zip(table,results,strict=True):
 assert (got['site'],got['day'],got['issue_utc'])==(expected['site'],expected['day'],expected['issue'])
 for col in ['gfs','era5']:
  assert abs(float(got[col+'_mm_day'])-expected[col])<5.01e-9
print('PASS independent hourly reconstruction of all 1056 GFS and ERA5 pairs')
