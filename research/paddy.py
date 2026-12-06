import math
from datetime import date, timedelta

def simulate_paddy(days, initial_depth, max_depth, efficiency):
    """Explicit daily gross irrigation; overflow before losses, no automatic refill.
    Unmet losses indicate the flooded assumption failed, not a dry-soil ET estimate.
    """
    if not all(math.isfinite(x) for x in (initial_depth,max_depth,efficiency)) or not 0<=initial_depth<=max_depth or max_depth<=0 or not 0<efficiency<=1:
        raise ValueError('Invalid field parameters')
    depth=initial_depth
    previous=None
    result=[]
    for row in days:
        day=date.fromisoformat(row['date'])
        if previous is not None and day!=previous+timedelta(days=1):
            raise ValueError('Nonconsecutive dates')
        eto,kc,rain,irrigation,seepage,percolation=(row[k] for k in ('eto','kc','rain','irrigation','seepage','percolation'))
        if not all(math.isfinite(x) and x>=0 for x in (eto,kc,rain,irrigation,seepage,percolation)):
            raise ValueError('Invalid daily inputs')
        incoming=depth+rain+irrigation*efficiency
        overflow=max(0,incoming-max_depth)
        available=min(incoming,max_depth)
        demand=eto*kc+seepage+percolation
        loss=min(available,demand)
        end=available-loss
        result.append(dict(date=day.isoformat(),start_depth=depth,end_depth=end,overflow=overflow,combined_actual_loss=loss,unmet_loss=demand-loss,flooded_assumption_failed=end==0))
        depth=end
        previous=day
    return result
