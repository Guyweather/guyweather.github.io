import json,time,pathlib,requests,numpy as np,pandas as pd,joblib
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
import torch
from torch import nn
torch.set_num_threads(2)
V=['temperature_2m','precipitation','relative_humidity_2m','wind_speed_10m']
out=pathlib.Path('research/output');out.mkdir(parents=True,exist_ok=True)
def fetch(host,endpoint,p):
 for i in range(5):
  r=requests.get('https://'+host+'.open-meteo.com/v1/'+endpoint,params=p,timeout=180)
  if r.status_code in (429,500,502,503,504):time.sleep(60*(i+1));continue
  r.raise_for_status();return pd.DataFrame(r.json()['hourly'])
 raise RuntimeError('API retry limit')
frames=[]
for loc in json.load(open('research/locations.json')):
 for year in (2024,2025,2026):
  p=dict(latitude=loc['lat'],longitude=loc['lon'],start_date=f'{year}-01-01',end_date=f'{year}-12-31' if year<2026 else '2026-11-25',timezone='GMT',wind_speed_unit='kmh')
  a=fetch('archive-api','archive',dict(p,models='era5',hourly=','.join(V)))
  for lead in range(1,8):
   cols=[v+'_previous_day'+str(lead) for v in V]
   b=fetch('previous-runs-api','forecast',dict(p,models='gfs_seamless',hourly=','.join(cols))).rename(columns=dict(zip(cols,['f'+str(i) for i in range(4)])))
   d=a.merge(b,on='time');d['lead']=lead;d['lat']=loc['lat'];d['lon']=loc['lon'];d['location']=loc['name'];frames.append(d)
   time.sleep(1)
  print(loc['name'],year,flush=True)
d=pd.concat(frames,ignore_index=True);d.to_parquet(out/'paired.parquet',index=False)
t=pd.to_datetime(d.time);d['hs']=np.sin(2*np.pi*t.dt.hour/24);d['hc']=np.cos(2*np.pi*t.dt.hour/24);d['ds']=np.sin(2*np.pi*t.dt.dayofyear/365.25);d['dc']=np.cos(2*np.pi*t.dt.dayofyear/365.25)
features=['f0','f1','f2','f3','lead','lat','lon','hs','hc','ds','dc']
class Transformer(nn.Module):
 def __init__(self,n):
  super().__init__();self.embed=nn.Linear(1,16);self.pos=nn.Parameter(torch.randn(1,n,16)*.02);self.enc=nn.TransformerEncoder(nn.TransformerEncoderLayer(16,4,32,batch_first=True,dropout=.1),2);self.head=nn.Linear(16,1)
 def forward(self,x):return self.head(self.enc(self.embed(x.unsqueeze(-1))+self.pos).mean(1)).squeeze(-1)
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
 torch.manual_seed(42);sc=StandardScaler().fit(X);ys=float(y.std() or 1);ym=float(y.mean());m=Transformer(len(features));opt=torch.optim.AdamW(m.parameters(),lr=.001)
 tx=torch.tensor(sc.transform(X),dtype=torch.float32);ty=torch.tensor((y-ym)/ys,dtype=torch.float32)
 for epoch in range(12):
  m.train()
  for ids in torch.randperm(len(tx)).split(512):
   opt.zero_grad();loss=((m(tx[ids])-ty[ids])**2).mean();loss.backward();opt.step()
 m.eval()
 def predict(x):
  with torch.no_grad():return np.concatenate([m(a).numpy() for a in torch.tensor(sc.transform(x),dtype=torch.float32).split(2048)])*ys+ym
 preds['transformer']=(predict(A),predict(B));torch.save(dict(state=m.state_dict(),mean=sc.mean_,scale=sc.scale_,ym=ym,ys=ys),out/f'{v}_transformer.pt')
 scores={k:float(np.mean(abs(clip(p[0],j)-va[v].values))) for k,p in preds.items()};winner=min(scores,key=scores.get)
 for k,p in preds.items():
  e=clip(p[1],j)-te[v].values
  report.append(dict(variable=v,model=k,validation_mae=scores[k],test_mae=float(np.mean(abs(e))),test_rmse=float(np.sqrt(np.mean(e**2))),selected=k==winner,n_test=len(e)))
 pd.DataFrame(report).to_csv(out/'metrics.csv',index=False)
