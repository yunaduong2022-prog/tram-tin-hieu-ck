"""Read-only SSI EOD staging. Never publishes to R2 or changes the checkout."""
import argparse
import csv
import datetime as dt
import json
import math
import time
from pathlib import Path
from collections import defaultdict, Counter
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError

TZ = dt.timezone(dt.timedelta(hours=7))
URL = 'https://iboard-api.ssi.com.vn/statistics/charts/history'
COLS = ['Mã','Ngày','Giá mở cửa','Giá cao nhất','Giá thấp nhất','Giá đóng cửa','Khối lượng khớp lệnh']
CONTROLS = ('HPG', 'PHR', 'PVS')
GOOD = frozenset({'APPEND_CANDIDATE_REVIEW_REQUIRED','EXISTING_TARGET_MATCH'})

def expansion_allowed(results):
    # HPG and PHR are mandatory source controls. PVS is a transfer control:
    # only insufficient overlap may be isolated; never approve its candidate.
    states = {r[0]: r[1] for r in results}
    return (all(states.get(s) in GOOD for s in ('HPG','PHR'))
            and states.get('PVS') in GOOD | {'INSUFFICIENT_RECENT_OVERLAP'})



def transfer_pause(symbol, day):
    from listing_transfer_20261228 import CODES, PAUSE
    return symbol in CODES and day.isoformat() in PAUSE


def prior_for_symbol(symbol, day):
    import market_calendar as mc
    prior = []
    d = day
    while len(prior) < 5:
        d = mc.previous_session(d).date()
        if not mc.calendar_verified(d):
            raise ValueError('PRIOR_CALENDAR_NOT_VERIFIED')
        if not transfer_pause(symbol, d):
            prior.append(d)
    return prior


def exclude_transfer_pause(symbol, rows, volume):
    """Only exclude roster-confirmed pause dates with no reported trades."""
    kept = {}
    for d, row in rows.items():
        if transfer_pause(symbol, d):
            if volume(row) != 0:
                raise ValueError('TRANSFER_PAUSE_VOLUME_CONFLICT')
        else:
            kept[d] = row
    return kept


def bar(vals):
    if any(isinstance(v, bool) for v in vals):
        raise ValueError('BOOLEAN')
    o,h,l,c,v = map(float, vals)
    if not all(map(math.isfinite, (o,h,l,c,v))) or not 0 < l <= min(o,c) <= max(o,c) <= h or v < 0 or v != int(v):
        raise ValueError('INVALID_OHLCV')
    return o,h,l,c,int(v)


def parse(payload, start, end):
    if not isinstance(payload, dict) or ('code' in payload and str(payload['code']).upper() not in ('SUCCESS','200','0')):
        raise ValueError('PROVIDER_STATUS')
    p = payload.get('data', payload)
    if not isinstance(p, dict):
        raise ValueError('SCHEMA')
    if p.get('s') == 'no_data':
        return {}
    if not all(isinstance(p.get(k),list) for k in 'tohlcv') or len({len(p[k]) for k in 'tohlcv'}) != 1:
        raise ValueError('ARRAY_SCHEMA')
    result = {}
    for t,*vals in zip(*(p[k] for k in 'tohlcv')):
        d = dt.datetime.fromtimestamp(int(t),TZ).date()
        if not start <= d <= end or d.weekday()>4 or d in result:
            raise ValueError('DATE_OR_DUPLICATE')
        result[d] = bar(vals)
    return result


def fetch(symbol, start, end):
    epoch = lambda d: int(dt.datetime.combine(d,dt.time.min,TZ).timestamp())
    params = dict(symbol=symbol,resolution='1D', **{'from':epoch(start),'to':epoch(end)+86399})
    request = Request(URL+'?'+urlencode(params), headers={'Accept':'application/json','User-Agent':'MIN-Research-Audit/1.0'})
    with urlopen(request,timeout=20) as response:
        raw = response.read(8_000_001)
    if len(raw)>8_000_000:
        raise ValueError('SIZE')
    return parse(json.loads(raw),start,end)


def read_baseline(path,start,day):
    rows=defaultdict(dict); bad=set(); scope=set()
    with path.open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            s=r['Mã'].strip().upper(); scope.add(s)
            d=dt.datetime.strptime(r['Ngày'],'%d/%m/%Y').date()
            if d>day: raise ValueError('BASELINE_AFTER_TARGET')
            if d<start: continue
            try:
                if d in rows[s]: raise ValueError('DUPLICATE')
                rows[s][d]=bar([r[k] for k in COLS[2:]])
            except (ValueError,TypeError,OverflowError): bad.add(s)
    return rows,bad,scope


def classify(old,new,day,prior_sessions,bad=False):
    if bad: return 'BASELINE_INVALID'
    if day not in new: return 'TARGET_MISSING'
    common=sorted((old.keys() & new.keys())-{day})
    if len(common)<5 or not set(prior_sessions).issubset(common): return 'INSUFFICIENT_RECENT_OVERLAP'
    for d in common:
        a,b=old[d],new[d]
        if any(abs(x-y)>0.011 for x,y in zip(a[:4],b[:4])): return 'PRICE_MISMATCH'
        if a[4]!=b[4]: return 'VOLUME_MISMATCH'
    if day in old:
        a,b=old[day],new[day]
        if any(abs(x-y)>0.011 for x,y in zip(a[:4],b[:4])) or a[4]!=b[4]: return 'TARGET_CONFLICT'
        return 'EXISTING_TARGET_MATCH'
    return 'APPEND_CANDIDATE_REVIEW_REQUIRED'


def main():
    import market_calendar as MC
    p=argparse.ArgumentParser();p.add_argument('--repo',default='.');p.add_argument('--out',required=True);p.add_argument('--day',default='');p.add_argument('--scope',choices=['controls','existing'],default='controls');p.add_argument('--permission-confirmed',action='store_true');a=p.parse_args()
    if not a.permission_confirmed: raise SystemExit('SSI automated collection permission not confirmed')
    now=dt.datetime.now(TZ); expected=MC.expected_session(now,cutoff=(16,0)).date()
    day=dt.date.fromisoformat(a.day) if a.day else expected
    if day>expected or not MC.calendar_verified(now) or not MC.calendar_verified(day) or not MC.is_trading_day(day): raise SystemExit('SESSION_OR_CALENDAR_NOT_VERIFIED')
    repo=Path(a.repo).resolve();out=Path(a.out).resolve()
    if out==repo or repo in out.parents: raise SystemExit('OUTPUT_MUST_BE_OUTSIDE_REPO')
    out.mkdir(parents=True,exist_ok=False)
    start=min(prior_for_symbol('HPG',day)+prior_for_symbol('PVS',day))
    old,bad,scope=read_baseline(repo/'data/eod_prices.csv',start,day)
    symbols=list(CONTROLS) if a.scope=='controls' else list(dict.fromkeys((*CONTROLS,*sorted(scope))))
    # Require both reference controls; isolate only the known PVS overlap failure.
    results=[]; candidates=[]; blocked=''; consecutive=0
    good=GOOD
    for i,s in enumerate(symbols):
        if blocked:
            results.append([s,'NOT_ATTEMPTED',blocked]);continue
        if i==len(CONTROLS) and not expansion_allowed(results):
            blocked='CONTROL_NOT_VERIFIED';results.append([s,'NOT_ATTEMPTED',blocked]);continue
        try:
            if transfer_pause(s,day):
                results.append([s,'CONFIRMED_TRANSFER_PAUSE','VNX_HNX_TRANSFER_20261228']); continue
            prior=prior_for_symbol(s,day)
            new=fetch(s,min(prior),day)
            if any(not MC.is_trading_day(d) for d in new): raise ValueError('UNEXPECTED_SESSION')
            baseline=exclude_transfer_pause(s, {d:r for d,r in old[s].items() if d>=min(prior)}, lambda r:r[4])
            clean=exclude_transfer_pause(s,new,lambda r:r[4])
            status=classify(baseline,clean,day,prior,s in bad); detail='';consecutive=0
            if status in good:
                # Unknown volume basis stays explicit, not the production matched-volume column.
                candidates.append([s,day.isoformat(),*new[day],'SSI_CHART_HISTORY','UNVERIFIED','REVIEW_REQUIRED'])
        except HTTPError as e:
            status='HTTP_'+str(e.code);detail='';blocked=status
        except (OSError,ValueError,TypeError,OverflowError) as e:
            status='SOURCE_ERROR';detail=type(e).__name__+':'+str(e)[:120];consecutive+=1
            if consecutive>=3: blocked='CONSECUTIVE_SOURCE_ERRORS'
        results.append([s,status,detail]);print(f'{i+1}/{len(symbols)} {s} {status}',flush=True)
        if not blocked and i+1<len(symbols):time.sleep(1.5)
    for name,headers,data in [('status.csv',['symbol','status','detail'],results),('candidates.csv',['symbol','date','open','high','low','close','volume_source','source','volume_basis','release_status'],candidates)]:
        with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(headers);w.writerows(data)
    summary=dict(target=day.isoformat(),scope=a.scope,selected=len(symbols),existing_universe=len(scope),counts=dict(Counter(r[1] for r in results)),blocked=blocked,production_writes=0,release='NOT_APPROVED',limitations=['Existing CSV scope only; not the full exchange universe.','No independent volume/price basis verification.','No index or reference price updates.','No R2 or Git writes.'])
    (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
    return 0 if all(r[1] in good for r in results) else 1


if __name__=='__main__':
    raise SystemExit(main())
