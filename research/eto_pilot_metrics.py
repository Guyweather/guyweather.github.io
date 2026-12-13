"""Descriptive radiation-only pilot metrics; never a promotion gate."""
import csv, math, collections, sys

def summarize(rows):
    groups=collections.defaultdict(list); seen=set()
    for r in rows:
        key=(r['site'],r['date'],int(r['previous_day']))
        if key in seen or r['publication_allowed']!='False': raise ValueError('duplicate or nonresearch record')
        seen.add(key)
        vals=[float(r[k]) for k in ('era5_eto','radiation_only_eto','fallback_era5_met_eto')]
        if not all(math.isfinite(v) and v>=0 for v in vals): raise ValueError('invalid ET0')
        groups[(key[0],key[2])].append((vals[1]-vals[0],vals[2]-vals[0]))
    out=[]
    for (site,lead),pairs in sorted(groups.items()):
        for method,errors in zip(('radiation_only','temperature_fallback'),zip(*pairs)):
            n=len(errors); out.append(dict(site=site,previous_day=lead,method=method,n=n,mae=sum(map(abs,errors))/n,rmse=math.sqrt(sum(e*e for e in errors)/n),bias=sum(errors)/n,publication_allowed=False))
    return out
if __name__=='__main__':
    with open(sys.argv[1]) as f: out=summarize(csv.DictReader(f))
    with open(sys.argv[2],'w') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
    print(len(out),'method/site/offset groups; n range',min(r['n'] for r in out),max(r['n'] for r in out))
