"""Descriptive sensitivity for a short, overlapping multi-site forecast panel."""
from collections import defaultdict
from datetime import timedelta
from math import fsum, isfinite
from random import Random
from statistics import quantiles

HOURS = 234
BLOCKS = (24, 48, 72)
SEED = 20261220
DRAWS = 4000


def summarize(cells, sites):
    """Map (valid UTC datetime, site) to paired absolute-error differences.

    Rows with the same verifying hour (all locations, issues and lead times)
    are kept together. Use a circular moving-block resample on the valid-time
    axis, sampling sums and counts together so the estimand remains row MAE.
    Reinitialize the generator for each variable to share all time draws.
    """
    hours = sorted({t for t,_ in cells})
    if len(hours)!=HOURS or len(cells)!=len(sites)*HOURS:
        raise ValueError('incomplete reference grid')
    totals=[]
    counts=[]
    equal=[]
    daily=defaultdict(list)
    for i,t in enumerate(hours):
        if t!=hours[0]+timedelta(hours=i):
            raise ValueError('nonconsecutive reference hours')
        clusters=[cells.get((t,site)) for site in sorted(sites)]
        expected=min(i//6+1,12,(HOURS-1-i)//6+1)
        if any(not c or len(c)!=expected or not all(map(isfinite,c)) for c in clusters):
            raise ValueError('reference multiplicity or error mismatch')
        sums=[fsum(c) for c in clusters]
        equal.extend(v/expected for v in sums)
        totals.append(fsum(sums))
        counts.append(len(sites)*expected)
        daily[t.date()].append(i)
    total=fsum(totals)
    n=sum(counts)
    leave_out={str(day):(total-fsum(totals[i] for i in indices))/
               (n-sum(counts[i] for i in indices)) for day,indices in daily.items()}
    rng=Random(SEED)
    bands={}
    for width in BLOCKS:
        pieces,rem=divmod(HOURS,width)
        # Cache every possible contiguous block, including wrapped tail starts.
        blocks={}
        for length in (width,rem):
            blocks[length]=[(fsum((totals*2)[i:i+length]),sum((counts*2)[i:i+length]))
                            for i in range(HOURS)]
        samples=[]
        for _ in range(DRAWS):
            s,c=blocks[rem][rng.randrange(HOURS)]
            for _ in range(pieces):
                value,count=blocks[width][rng.randrange(HOURS)]
                s+=value
                c+=count
            samples.append(s/c)
        q=quantiles(samples,n=40,method='inclusive')
        bands[str(width)]={'p2_5':q[0],'p97_5':q[-1]}
    return dict(metric='candidate MAE minus raw MAE',negative_favors_candidate=True,
                rows=n,reference_cells=len(cells),valid_hours=HOURS,
                row_weighted=total/n,equal_reference_weight=fsum(equal)/len(equal),
                omit_valid_utc_date=leave_out,block_hours=bands,
                method='circular moving blocks of common valid hours',draws=DRAWS,seed=SEED,
                exploratory_only=True)
