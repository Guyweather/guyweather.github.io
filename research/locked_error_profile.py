"""Describe the sealed sample only. Preserve ties and raw fallback rows."""
import json, sys
from pathlib import Path
from locked_recheck import match, decode, stats, UNITS, SITES, require


def profile(rows):
    require(len(rows)>0)
    s=stats(rows)
    delta=[abs(r[5])-abs(r[4]) for r in rows]
    s.update(better=sum(x<0 for x in delta),tied=delta.count(0),worse=sum(x>0 for x in delta))
    for k,label in [(4,'raw'),(5,'candidate')]:
        errors=sorted(abs(r[k]) for r in rows)
        s[label+'_p95']=errors[(95*len(rows)-1)//100]
        s[label+'_max']=errors[-1]
    return s


def report(log,locked):
    rows=match(decode(log),locked)
    out=[]
    for variable in UNITS:
        for name in [None,*sorted(SITES)]:
            group=[r for r in rows if r[0]==variable and (name is None or name==r[1])]
            require(len(group)==(144 if name is None else 24))
            out.append(dict(variable=variable,site=name or 'all',**profile(group)))
    return dict(sample='15-18 December 2026, 12-17 UTC, one issue',reference='ERA5',
        signed_error='forecast minus reference',publication_allowed=False,automatic_approval=False,
        results=out)


if __name__=='__main__':
    data=report(Path(sys.argv[1]).read_text(encoding='utf-8-sig'),Path(sys.argv[2]).read_bytes())
    print(json.dumps(data,default=float,indent=2,allow_nan=False))
