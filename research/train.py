import json,time,pathlib,requests,numpy as np,pandas as pd,joblib
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
import torch
from ai_sequence import contiguous_windows
from torch import nn
torch.set_num_threads(2)
V=['temperature_2m','precipitation','relative_humidity_2m','wind_speed_10m']
out=pathlib.Path('research/output');out.mkdir(parents=True,exist_ok=True)
import hashlib, os
cache=pathlib.Path('research/cache');cache.mkdir(parents=True,exist_ok=True)
def fetch(host,endpoint,p):
 key=hashlib.sha256(json.dumps([host,endpoint,p],sort_keys=True).encode()).hexdigest()
 file=cache/(key+'.parquet')
 if file.exists():return pd.read_parquet(file)
 for i in range(5):
  try:
   r=requests.get('https://'+host+'.open-meteo.com/v1/'+endpoint,params=p,timeout=(30,90))
   if r.status_code in (429,500,502,503,504):raise requests.exceptions.ConnectionError(str(r.status_code))
   r.raise_for_status()
   d=pd.DataFrame(r.json()['hourly'])
   tmp=file.with_suffix('.tmp');d.to_parquet(tmp,index=False);tmp.replace(file)
   return d
  except (requests.exceptions.Timeout,requests.exceptions.ConnectionError) as e:
   print('Retry',i+1,host,p['start_date'],str(e),flush=True)
   if i==4:raise
   time.sleep(15*2**i)
frames=[]
targets={'Aishalton','Annai','Karasabai','Lethem','Rupunau','Surama'}
locations=[loc for loc in json.load(open('research/locations.json')) if loc['name'] in targets]
assert {loc['name'] for loc in locations}==targets
completed=0
for loc in locations:
 for start in pd.date_range('2024-01-01','2026-11-01',freq='MS'):
  end=min(start+pd.offsets.MonthEnd(0),pd.Timestamp('2026-11-25'))
  p=dict(latitude=loc['lat'],longitude=loc['lon'],start_date=str(start.date()),end_date=str(end.date()),timezone='GMT',wind_speed_unit='kmh')
  a=fetch('archive-api','archive',dict(p,models='era5',hourly=','.join(V)))
  cols=[v+'_previous_day'+str(lead) for lead in range(1,8) for v in V]
  b=fetch('previous-runs-api','forecast',dict(p,models='gfs_seamless',hourly=','.join(cols)))
  for lead in range(1,8):
   c=[v+'_previous_day'+str(lead) for v in V]
   d=a.merge(b[['time']+c].rename(columns=dict(zip(c,['f'+str(i) for i in range(4)]))),on='time')
   d['lead']=lead;d['lat']=loc['lat'];d['lon']=loc['lon'];d['location']=loc['name'];frames.append(d)
  completed+=1
  print(f'PROGRESS {completed}/210 ({100*completed/210:.1f}%)',loc['name'],start.date(),flush=True)
  (out/'download_progress.json').write_text(json.dumps({'completed':completed,'total':210,'last_location':loc['name'],'last_month':str(start.date())}))
  time.sleep(.5)
d=pd.concat(frames,ignore_index=True);d.to_parquet(out/'paired.parquet',index=False)
t=pd.to_datetime(d.time);d['hs']=np.sin(2*np.pi*t.dt.hour/24);d['hc']=np.cos(2*np.pi*t.dt.hour/24);d['ds']=np.sin(2*np.pi*t.dt.dayofyear/365.25);d['dc']=np.cos(2*np.pi*t.dt.dayofyear/365.25)
features=['f0','f1','f2','f3','lead','lat','lon','hs','hc','ds','dc']
class LSTM(nn.Module):
 def __init__(self,n):
  super().__init__();self.rnn=nn.LSTM(n,16,batch_first=True);self.head=nn.Linear(16,1)
 def forward(self,x):return self.head(self.rnn(x)[0][:,-1]).squeeze(-1)
def clip(p,j):return np.clip(p,0,100) if j==2 else np.maximum(p,0) if j in (1,3) else p
report=[]
for j,v in enumerate(V):
 z=d.dropna(subset=features+[v]);tr=z[z.time<'2026-01-01'];va=z[(z.time>='2026-01-01')&(z.time<'2026-06-01')];te=z[z.time>='2026-06-01']
 if min(len(tr),len(va),len(te))==0:raise ValueError('Insufficient paired coverage '+v)
 tr=tr.sample(min(200000,len(tr)),random_state=42)
 X=tr[features].values;y=tr[v].values;A=va[features].values;B=te[features].values
 models={'ridge':Ridge(),'random_forest':RandomForestRegressor(n_estimators=60,max_depth=15,n_jobs=2,random_state=42),'xgboost':XGBRegressor(n_estimators=150,max_depth=6,n_jobs=2,random_state=42),'lightgbm':LGBMRegressor(n_estimators=150,n_jobs=2,verbosity=-1,random_state=42),'mlp':make_pipeline(StandardScaler(),MLPRegressor(hidden_layer_sizes=(64,32),max_iter=40,random_state=42))}
 preds={'raw_gfs':(A[:,j],B[:,j])}
 for name,m in models.items():
  m.fit(X,y);preds[name]=(m.predict(A),m.predict(B));joblib.dump(m,out/f'{v}_{name}.joblib')
 # Use past valid-time forecasts at the same nominal lead; never use observed targets as inputs.
 # Each preceding forecast was available no later than the current forecast issuance.
 def sequences(part):
  part=part.sort_values(['location','lead','time'])
  xs=[];ys=[];indices=[]
  for _,g in part.groupby(['location','lead'],sort=False):
   times=pd.to_datetime(g.time).to_numpy()
   values=g[features].to_numpy(dtype=np.float32)
   if len(g)<24:continue
   windows=np.lib.stride_tricks.sliding_window_view(values,24,axis=0).transpose(0,2,1)
   ok=contiguous_windows(times,24)
   xs.append(windows[ok]);ys.append(g[v].to_numpy()[23:][ok]);indices.extend(g.index[23:][ok])
  if not xs:return np.empty((0,24,len(features)),dtype=np.float32),np.empty(0),np.empty(0,dtype=int)
  return np.concatenate(xs),np.concatenate(ys),np.asarray(indices,dtype=int)
 torch.manual_seed(42);rng=np.random.default_rng(42)
 sx,sy,_=sequences(z[z.time<'2026-01-01'])
 if not len(sx):raise ValueError('No contiguous training sequences '+v)
 ids=rng.choice(len(sx),min(60000,len(sx)),replace=False);sx=sx[ids];sy=sy[ids]
 sc=StandardScaler().fit(sx.reshape(-1,len(features)));ys=float(sy.std() or 1);ym=float(sy.mean())
 m=LSTM(len(features));opt=torch.optim.AdamW(m.parameters(),lr=.001)
 def scale(x):return torch.tensor(sc.transform(x.reshape(-1,len(features))).reshape(x.shape),dtype=torch.float32)
 tx=scale(sx);ty=torch.tensor((sy-ym)/ys,dtype=torch.float32)
 for epoch in range(8):
  m.train()
  for ids in torch.randperm(len(tx)).split(512):
   opt.zero_grad();loss=((m(tx[ids])-ty[ids])**2).mean();loss.backward();opt.step()
 m.eval()
 def predict(part):
  result=part['f'+str(j)].to_numpy().copy()
  sx,_,idx=sequences(part)
  if not len(sx):return result
  with torch.no_grad():
   pred=np.concatenate([m(scale(a)).numpy() for a in np.array_split(sx,max(1,(len(sx)+1023)//1024))])*ys+ym
  result[part.index.get_indexer(idx)]=pred
  return result
 preds['lstm']=(predict(va),predict(te));torch.save(dict(state=m.state_dict(),mean=sc.mean_,scale=sc.scale_,ym=ym,ys=ys,sequence_length=24),out/f'{v}_lstm.pt')
 scores={k:float(np.mean(abs(clip(p[0],j)-va[v].values))) for k,p in preds.items()};winner=min(scores,key=scores.get)
 for k,p in preds.items():
  e=clip(p[1],j)-te[v].values
  report.append(dict(variable=v,model=k,validation_mae=scores[k],test_mae=float(np.mean(abs(e))),test_rmse=float(np.sqrt(np.mean(e**2))),selected=k==winner and float(np.mean(abs(e)))<float(np.mean(abs(B[:,j]-te[v].values))),n_test=len(e)))
 pd.DataFrame(report).to_csv(out/'metrics.csv',index=False)
