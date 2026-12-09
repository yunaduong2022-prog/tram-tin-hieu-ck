"""Conservative optional estimate from explicit historical disclosure dates only."""
from datetime import date,timedelta
from calendar import monthrange
from pathlib import Path
from statistics import median
import research_data_v301 as R

def quarter_end(year,q):return date(year,q*3,monthrange(year,q*3)[1])

def estimate(code,root=R.ROOT,asof=None,days=90):
    from stock_events_v3055 import today_vn
    code=R.symbol(code);asof=asof or today_vn();out=[]
    # Input records must have a date of actual disclosure (not report period, snapshot or broker date).
    # Exact same quarter, at least two distinct past years; no regulatory deadline inference.
    allrows=[]
    for r in R.rows(root,'earnings_disclosures_verified.csv'):
        if r.get('symbol')!=code or r.get('verified','').lower()!='true' or not R.source_url(r.get('url')):continue
        try:
            y,q=int(r['year']),int(r['quarter']);p=date.fromisoformat(r['published']);end=quarter_end(y,q)
        except (ValueError,TypeError,KeyError):continue
        lag=(p-end).days
        if p<=asof and 0<=lag<=150:allrows.append((y,q,p,lag,r['url']))
    for y in (asof.year-1,asof.year,asof.year+1):
        for q in (1,2,3,4):
            end=quarter_end(y,q)
            if not asof-timedelta(days=150)<=end<=asof+timedelta(days=days):continue
            if any(a==y and b==q for a,b,*_ in allrows):continue
            hist={}
            for a,b,p,lag,url in allrows:
                if b==q and y-5<=a<y:hist.setdefault(a,[]).append((p,lag,url))
            good=[v[0] for a,v in sorted(hist.items()) if len({x[0] for x in v})==1][-3:]
            if len(good)<2:continue
            d=end+timedelta(days=round(median(x[1] for x in good)))
            if asof<=d<=asof+timedelta(days=days):out.append(dict(date=d,quarter=q,year=y,basis=[{'date':x[0],'url':x[2]} for x in good]))
    return sorted(out,key=lambda x:x['date'])
