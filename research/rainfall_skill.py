"""Paired rainfall event diagnostics, not a promotion gate."""
import numpy as np

def rainfall_skill(reference, baseline, candidate, threshold=0.1):
    if not np.isfinite(threshold) or threshold <= 0:
        raise ValueError('threshold must be positive and finite')
    a,b,c = (np.asarray(x,dtype=float) for x in (reference,baseline,candidate))
    if a.ndim != 1 or a.shape != b.shape or a.shape != c.shape:
        raise ValueError('expected aligned one-dimensional arrays')
    valid = np.isfinite(a)&np.isfinite(b)&np.isfinite(c)&(a>=0)&(b>=0)&(c>=0)
    obs = a[valid]>=threshold
    def score(p):
        wet=p[valid]>=threshold
        h=int((obs&wet).sum()); f=int((~obs&wet).sum()); m=int((obs&~wet).sum())
        def ratio(x,y): return x/y if y else None
        return dict(hits=h,false_alarms=f,misses=m,pod=ratio(h,h+m),far=ratio(f,h+f),csi=ratio(h,h+f+m))
    return dict(n=int(valid.sum()),excluded=int((~valid).sum()),threshold=threshold,baseline=score(b),candidate=score(c))
