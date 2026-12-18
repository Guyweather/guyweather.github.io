"""Read-only diagnostic LSTM export using original trusted training checkpoints."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from paired_export import VARIABLES, FEATURES, LOCATIONS
from ai_sequence import contiguous_windows

class LSTM(nn.Module):
    def __init__(self,n):
        super().__init__()
        self.rnn=nn.LSTM(n,16,batch_first=True)
        self.head=nn.Linear(16,1)
    def forward(self,x):
        return self.head(self.rnn(x)[0][:,-1]).squeeze(-1)

def batch_projection(hidden, weight, bias):
    """Reproduce aligned float32 reference order for batches of 16-unit rows."""
    if hidden.ndim != 2 or hidden.shape[1] != 16 or weight.shape != (16,):
        raise ValueError("Expected a batch of 16-unit hidden states")
    t = np.multiply(hidden, weight, dtype=np.float32)
    partial = ((t[:, 0] + t[:, 1]) + t[:, 2]) + t[:, 3]
    lanes = t[:, 4:8].copy()
    lanes[:, 0] += partial
    lanes += t[:, 8:12]
    lanes += t[:, 12:16]
    result = (lanes[:, 0] + lanes[:, 2]) + (lanes[:, 1] + lanes[:, 3]) + np.float32(bias)
    # Reference kernel handles a trailing partial group as individual rows.
    if len(hidden) % 4:
        from phase1_inference import fixed_projection
        for i in range(len(hidden) - len(hidden) % 4, len(hidden)):
            result[i] = fixed_projection(hidden[i], weight, bias)
    return result


def predict(d, checkpoint, j, *, stable_head=False):
    n=len(FEATURES)
    mean=np.asarray(checkpoint['mean'])
    scale=np.asarray(checkpoint['scale'])
    ym,ys=float(checkpoint['ym']),float(checkpoint['ys'])
    if checkpoint['sequence_length']!=24 or mean.shape!=(n,) or scale.shape!=(n,) or not np.isfinite(mean).all() or not np.isfinite(scale).all() or (scale<=0).any() or not np.isfinite([ym,ys]).all() or ys<=0:
        raise ValueError('Invalid checkpoint scaling')
    m=LSTM(n)
    m.load_state_dict(checkpoint['state'])
    m.eval()
    result=d['f'+str(j)].to_numpy(dtype=float).copy()
    used=np.zeros(len(d),dtype=bool)
    with torch.inference_mode():
        for _,g in d.groupby(['split','location','lead'],sort=False):
            g=g.sort_values('time')
            if len(g)<24: continue
            values=g[FEATURES].to_numpy(dtype=np.float32)
            windows=np.lib.stride_tricks.sliding_window_view(values,24,axis=0).transpose(0,2,1)
            ok=contiguous_windows(g.time.to_numpy(),24)
            indices=np.flatnonzero(ok)
            for start in range(0,len(indices),1024):
                ids=indices[start:start+1024]
                x=torch.tensor((windows[ids]-mean)/scale,dtype=torch.float32)
                if stable_head:
                    hidden = m.rnn(x)[0][:, -1].numpy()
                    projected = batch_projection(hidden, m.head.weight[0].numpy(), m.head.bias.item())
                    p = projected * ys + ym
                else:
                    p=m(x).numpy()*ys+ym
                if not np.isfinite(p).all(): raise ValueError('Nonfinite LSTM output')
                rows=g.index.to_numpy()[ids+23]
                result[rows]=p
                used[rows]=True
    # Preserve raw values on fallback, clip only actual corrected predictions.
    if j==2: result[used]=np.clip(result[used],0,100)
    elif j in (1,3): result[used]=np.maximum(result[used],0)
    return result,used

def main():
    p=argparse.ArgumentParser()
    for name in ('source','tabular','destination'): p.add_argument(name,type=Path)
    a=p.parse_args()
    src,tab,dst=[x.resolve() for x in (a.source,a.tabular,a.destination)]
    if any(dst==x or dst in x.parents or x in dst.parents for x in (src,tab)): raise ValueError('Separate output required')
    dst.mkdir(parents=True,exist_ok=False)
    torch.set_num_threads(2)
    d=pd.read_parquet(src/'paired.parquet')
    d['time']=pd.to_datetime(d.time,utc=True,errors='raise')
    keys=['location','lead','time']
    if d.time.isna().any() or d.duplicated(keys).any() or not d.location.isin(LOCATIONS).all() or not d.lead.isin(range(1,8)).all(): raise ValueError('Invalid source keys')
    d=d[(d.time>='2026-01-01')&(d.time<'2026-11-26')].copy()
    t=d.time.dt
    d['hs']=np.sin(2*np.pi*t.hour/24);d['hc']=np.cos(2*np.pi*t.hour/24)
    d['ds']=np.sin(2*np.pi*t.dayofyear/365.25);d['dc']=np.cos(2*np.pi*t.dayofyear/365.25)
    manifest={'source_run':47529963723,'tabular_run':48004067864,'issuance_verified':False,'promotion_allowed':False,'variables':{}}
    original=json.loads((tab/'manifest.json').read_text())
    for j,v in enumerate(VARIABLES):
        f=tab/f'{v}.parquet'
        if hashlib.sha256(f.read_bytes()).hexdigest()!=original['variables'][v]['sha256']: raise ValueError('Tabular hash mismatch')
        pairs=pd.read_parquet(f)
        z=pairs.merge(d[list(dict.fromkeys(keys+FEATURES+[v]))],on=keys,how='left',validate='one_to_one').reset_index(drop=True)
        if not np.isfinite(z[FEATURES+[v]]).all().all() or not np.array_equal(z[v],z.observed) or not np.array_equal(z['f'+str(j)],z.raw_gfs): raise ValueError('Source alignment mismatch')
        # Original checkpoint contains NumPy scaling arrays; only load trusted original run.
        ck=torch.load(src/f'{v}_lstm.pt',map_location='cpu',weights_only=False)
        pred,used=predict(z,ck,j)
        pairs['lstm']=pred
        pairs['lstm_used']=used
        if not used.any(): raise ValueError('No LSTM predictions')
        file=dst/f'{v}.parquet';pairs.to_parquet(file,index=False)
        manifest['variables'][v]={'rows':len(pairs),'lstm_rows':int(used.sum()),'fallback_rows':int((~used).sum()),'sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
        print(v,manifest['variables'][v],flush=True)
    (dst/'manifest.json').write_text(json.dumps(manifest,indent=2))

if __name__=='__main__': main()
