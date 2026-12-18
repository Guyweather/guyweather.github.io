"""Development probe. Retain original warning evidence and never promote."""
from pathlib import Path
import json
import sys
import warnings
import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor
from monthly_family_check import series


def fit(path):
    x,y=series(path)
    x=x[:,-1,:-2]
    results=[]
    for j,key in [(0,'temperature'),(2,'humidity'),(3,'wind')]:
        scaler=StandardScaler()
        residual=scaler.fit_transform((y[:,j]-x[:,j]).reshape(-1,1)).ravel()
        model=make_pipeline(StandardScaler(),MLPRegressor(
            hidden_layer_sizes=(32,16),activation='tanh',random_state=42,
            max_iter=250,tol=.001,n_iter_no_change=12))
        with warnings.catch_warnings(record=True) as notes:
            warnings.simplefilter('always',ConvergenceWarning)
            model.fit(x,residual)
        pred=x[:,j]+scaler.inverse_transform(model.predict(x).reshape(-1,1)).ravel()
        if not np.isfinite(pred).all():
            raise ValueError('Nonfinite fitted value')
        rejected=((pred<=-80)|(pred>=65)) if j==0 else ((pred<0)|(pred>100) if j==2 else pred<0)
        results.append(dict(target=key,rows=len(y),iterations=model[-1].n_iter_,
            warnings=sum(issubclass(w.category,ConvergenceWarning) for w in notes),
            physical_rejections=int(rejected.sum()),publication_allowed=False))
    return results


if __name__=='__main__':
    print(json.dumps(fit(Path(sys.argv[1])),indent=2))
