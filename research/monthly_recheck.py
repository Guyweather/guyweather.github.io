"""Run only alongside the pinned b1618a4 monthly research modules.
Fresh fits, no scoring, no registry changes, no published parameters.
"""
import hashlib
import json
import sys
import warnings
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import numpy as np
from sklearn.compose import TransformedTargetRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.exceptions import ConvergenceWarning
from monthly_family_check import fit, series
from family_rehearsal import tabular, VARIABLES

PIN='f3dbcb94320cd39897510fc89d036f6ef2b517a16298d20e944c0c76e7030fc2'


def comparison(path):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Monthly source mismatch')
    fit(path)
    seq,y=series(path)
    x=seq[:,-1,:]
    if x.shape!=(7098,11) or y.shape!=(7098,4):
        raise ValueError('Unexpected replay shape')
    outputs=[]
    with TemporaryDirectory() as folder:
        for j in (0,2,3):
            for strategy in ('original','budget_only','standardized_target'):
                model=tabular()[-1]
                if strategy!='original':
                    model.set_params(mlpregressor__max_iter=400)
                if strategy=='standardized_target':
                    model=TransformedTargetRegressor(regressor=model,transformer=StandardScaler())
                with warnings.catch_warnings(record=True) as recorded:
                    warnings.simplefilter('always')
                    model.fit(x,y[:,j])
                fitted=model.regressor_ if strategy=='standardized_target' else model
                net=fitted.steps[-1][1]
                p=model.predict(x)
                if p.shape!=(len(x),) or not np.isfinite(p).all() or not np.isfinite(net.loss_curve_).all():
                    raise ValueError('Nonfinite output or objective')
                file=Path(folder)/'generated.joblib'
                joblib.dump(model,file)
                np.testing.assert_array_equal(p,joblib.load(file).predict(x))
                invalid=((p<=-80)|(p>=65)) if j==0 else ((p<0)|(p>100)) if j==2 else p<0
                row=dict(variable=VARIABLES[j],variant=strategy,n=len(x),iterations=int(net.n_iter_),
                         iteration_limit=net.max_iter,convergence_warning=any(
                         issubclass(n.category,ConvergenceWarning) for n in recorded),
                         warning_classes=[n.category.__name__ for n in recorded],
                         outside_before_bounds=int(invalid.sum()),reload_equal=True,
                         estimate_digest=hashlib.sha256(p.astype('<f8').tobytes()).hexdigest(),
                         eligible=False,publication_allowed=False)
                print('RECHECK',json.dumps(row),flush=True)
                outputs.append(row)
    Path('replay_summary.json').write_text(json.dumps(outputs,indent=2))


if __name__=='__main__':
    comparison(Path(sys.argv[1]))
