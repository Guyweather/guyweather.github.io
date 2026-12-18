"""Development-only residual MLP. Use validation periods only, leave testing sealed."""
import sys
import warnings
import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from family_rehearsal import data, panel, windows, GAP, FEATURES, VARIABLES


def run(path, standardized=True):
    frame=data(path)
    if list(FEATURES[-2:]) != ['ds','dc']:
        raise ValueError("Unexpected calendar features")
    for month in ('2025-11','2025-12'):
        end, start, stop, _, _ = windows(pd.Timestamp(month,tz='UTC'))
        if start-end<GAP:
            raise ValueError('Insufficient embargo')
        seq,y=panel(frame,end-pd.Timedelta(days=15),end)
        check,truth=panel(frame,start,stop)
        # A 15-day sample cannot estimate annual seasonality.
        x,z=seq[:,-1,:-2],check[:,-1,:-2]
        for j in (0,2,3):
            model=make_pipeline(StandardScaler(),MLPRegressor(
                hidden_layer_sizes=(32,16),activation='tanh',random_state=42,
                max_iter=250,tol=.001,n_iter_no_change=12))
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always',ConvergenceWarning)
                residual=y[:,j]-x[:,j]
                scale=StandardScaler().fit(residual[:,None])
                model.fit(x,scale.transform(residual[:,None]).ravel() if standardized else residual)
            warned=any(issubclass(w.category,ConvergenceWarning) for w in caught)
            raw=z[:,j]
            correction=model.predict(z)
            pred=raw+(scale.inverse_transform(correction[:,None]).ravel() if standardized else correction)
            if not np.isfinite(pred).all():
                raise ValueError('Nonfinite predictions')
            bad=((pred<=-80)|(pred>=65)) if j==0 else ((pred<0)|(pred>100) if j==2 else pred<0)
            safe=np.where(bad,raw,pred)
            mae=lambda p: float(np.mean(np.abs(p-truth[:,j])))
            yield dict(month=month,variable=VARIABLES[j],n=len(raw),raw_mae=mae(raw),
                       candidate_mae=mae(safe),raw_fallback=int(bad.sum()),warning=warned,
                       iterations=model[-1].n_iter_,publication_allowed=False)


if __name__=='__main__':
    pd.DataFrame(run(sys.argv[1], "--unscaled" not in sys.argv[2:])).to_csv(sys.stdout,index=False)
