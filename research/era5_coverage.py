"""Count distinct locked reference cells, without computing accuracy or changing locks."""
import hashlib
import json
import math
from datetime import UTC, datetime
from score_forward_panel import SITES, VARS, SLOTS, H, END, reference, require


def coverage(values):
    hours = sorted({origin + i*H for origin in SLOTS for i in range(48,120)})
    require(len(hours) == 234 and hours[-1] + H == END)
    segments = []
    total = 0
    for site in sorted(SITES):
        for var in VARS:
            start = None
            for t in hours:
                x = values.get((site, t.isoformat(), var))
                if x is None:
                    if start is None:
                        start = t
                    total += 1
                else:
                    require(type(x) in (int,float) and math.isfinite(x) and
                            (-80 < x < 65 if var == 'temperature_2m' else 0 <= x <= 100))
                    if start is not None:
                        segments.append([site,var,start.isoformat(),t.isoformat()])
                        start = None
            if start is not None:
                segments.append([site,var,start.isoformat(),END.isoformat()])
    expected = len(hours)*len(SITES)*len(VARS)
    require(expected == 2808)
    return dict(required=expected, present=expected-total, missing=total,
                missing_utc_half_open=segments, complete=total==0,
                publication_allowed=False, automatic_approval=False)


if __name__ == '__main__':
    now = datetime.now(UTC)
    values, raw, url = reference(now)
    report = coverage(values)
    report.update(request_utc=now.isoformat(), reference_url=url,
                  response_sha256=hashlib.sha256(raw).hexdigest())
    print('ERA5_COVERAGE', json.dumps(report))
