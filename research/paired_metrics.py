"""Independent common-sample metrics; diagnostic only, not promotion."""
import numpy as np

def compare(observed, raw, candidate):
    a,b,c = [np.asarray(x, dtype=float) for x in (observed,raw,candidate)]
    if a.ndim != 1 or a.shape != b.shape or a.shape != c.shape:
        raise ValueError('unaligned arrays')
    mask = np.isfinite(a)&np.isfinite(b)&np.isfinite(c)
    def metrics(p):
        e=p[mask]-a[mask]
        return dict(mae=float(np.mean(abs(e))),rmse=float(np.sqrt(np.mean(e**2))),bias=float(np.mean(e))) if len(e) else None
    return dict(n=int(mask.sum()),excluded=int((~mask).sum()),raw=metrics(b),candidate=metrics(c))

if __name__ == '__main__':
    r=compare([0,10,100],[2,14,100],[1,12,np.nan])
    assert r['n']==2 and r['excluded']==1
    assert r['raw']['mae']==3 and r['candidate']['mae']==1.5
    assert np.isclose(r['raw']['rmse'],np.sqrt(10))
    assert r['candidate']['bias']==1.5
    assert compare([0],[np.nan],[0])['raw'] is None
    try: compare([0],[0,1],[0])
    except ValueError: pass
    else: raise AssertionError('shape accepted')
    print('6 paired metric checks passed')
