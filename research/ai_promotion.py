"""Candidate-only paired chronological skill gate; never authorizes deployment."""
import math

LOCATIONS = frozenset(('Aishalton','Annai','Karasabai','Lethem','Rupunau','Surama'))
VARIABLES = frozenset(('temperature_2m','precipitation','relative_humidity_2m','wind_speed_10m'))
MODELS = frozenset(('ridge','random_forest','xgboost','lightgbm','mlp','lstm'))

def candidate_skill(location, variable, lead, model, validation, holdout, *, min_pairs=168):
    """Rows are (UTC valid datetime, observation, raw, candidate).

    Inputs must already be independently checked for issuance alignment.
    Require strictly ordered unique timestamps and disjoint periods.
    """
    if location not in LOCATIONS or variable not in VARIABLES or model not in MODELS or type(lead) is not int or not 1 <= lead <= 7:
        return False
    if type(min_pairs) is not int or min_pairs < 1:
        raise ValueError('invalid minimum sample size')
    def check(rows):
        if len(rows) < min_pairs:
            return False
        previous = None
        raw_error = candidate_error = 0.0
        for t, obs, raw, pred in rows:
            if t.utcoffset() is None or t.utcoffset().total_seconds() != 0 or (previous is not None and t <= previous):
                return False
            if not all(math.isfinite(x) for x in (obs, raw, pred)):
                return False
            raw_error += abs(raw-obs)
            candidate_error += abs(pred-obs)
            previous = t
        return math.isfinite(raw_error) and math.isfinite(candidate_error) and candidate_error < raw_error
    return bool(check(validation) and check(holdout) and validation[-1][0] < holdout[0][0])

if __name__ == '__main__':
    from datetime import datetime, timedelta, timezone
    t = datetime(2026,1,1,tzinfo=timezone.utc)
    a = [(t+timedelta(hours=i), 1., 3., 2.) for i in range(168)]
    b = [(t+timedelta(days=8,hours=i), 1., 3., 2.) for i in range(168)]
    def gate(a,b,lead=1,location='Lethem'):
        return candidate_skill(location,'temperature_2m',lead,'ridge',a,b)
    assert gate(a,b)
    assert not gate(a,b,8)
    assert not gate(a,b,location='Georgetown')
    assert not gate(a,a)
    assert not gate(a,b[:-1])
    assert not gate(a,[b[0]]+b[:-1])
    assert not gate(a,[(x, y, r, r) for x,y,r,p in b])
    assert not gate(a,[(x,y,r,float('nan')) for x,y,r,p in b])
    print('8 candidate gate checks passed')
