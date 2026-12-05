"""Latest EOD only: ordinary-session limit candidates, never official quotes.
Requires a recent official band anchor OR independent dated exchange evidence,
uninterrupted exchange sessions, on-grid
OHLC, positive volume, a mature history, and no EOD failure flag. Corporate
actions with no observable discrepancy still cannot be excluded without a feed.
UPCOM is intentionally excluded (reference is not the previous close).
"""
import csv
import json
import re
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from price_colors import VERIFIED_LIMIT_SOURCES
SOURCES = VERIFIED_LIMIT_SOURCES

def _stamp(path):
    try: return path.stat().st_mtime_ns
    except OSError: return -1

@lru_cache(maxsize=4)
def _latest(root, stamp):
    from price_colors import day_key
    try:return day_key(json.loads((Path(root)/'eod_meta.json').read_text(encoding='utf-8-sig')).get('latest_date'))
    except (OSError,ValueError,TypeError,AttributeError):return ''

@lru_cache(maxsize=8)
def _exact(root, day, stamp):
    from security_master import load_exact
    return load_exact(root,day)

def exact_board(data_dir,day):
    root=Path(data_dir).resolve()
    return _exact(str(root),day,_stamp(root/'security_master_daily'/f'{day}.json'))

def candidates(data_dir, day):
    from price_colors import day_key
    root=Path(data_dir); day=day_key(day)
    if not day or _latest(str(root.resolve()),_stamp(root/'eod_meta.json'))!=day:return {}
    paths=[root/'eod_meta.json',root/'eod_prices.csv',root/'price_limits_daily.csv',root/'security_listing_events.csv']
    for name in ('security_master_daily','security_catalog_daily','security_catalog_fastconnect_daily'):
        paths.extend(sorted((root/name).glob('*.json')))
    return _candidates(str(root.resolve()),day,tuple(_stamp(p) for p in paths))

@lru_cache(maxsize=4)
def _candidates(root, day, stamps):
    from price_colors import day_key, valid_row, number, ordinary_limits, tick
    root=Path(root)
    try:
        meta=json.loads((root/'eod_meta.json').read_text(encoding='utf-8-sig'))
        if day_key(meta.get('latest_date'))!=day: return {}
        failed={str(x).split(':',1)[0].strip().upper() for x in meta.get('failed',[])}
        start=(date.fromisoformat(day)-timedelta(days=14)).isoformat()
    except (OSError,ValueError,TypeError,AttributeError):return {}
    anchors={}; bad=set(); official=set()
    try:
        with (root/'price_limits_daily.csv').open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                q=valid_row(row)
                if not q or row.get('source') not in SOURCES:continue
                d,s,ex,ref,hi,lo=q
                if d==day:official.add(s)
                if not start<=d<day:continue
                old=anchors.get(s)
                if old and d==old[0] and old!=q:bad.add(s)
                if not old or d>=old[0]:anchors[s]=q
    except FileNotFoundError: pass
    except (OSError,ValueError,TypeError):return {}
    exact=exact_board(root,day)
    # Explicit same-day evidence overrides inference, including non-stock/other exchange.
    for s,r in exact.items():
        if r.get('security_type')=='other' or (s in anchors and r['exchange']!=anchors[s][2]):bad.add(s)
        if all(number(r.get(k)) is not None for k in ('reference_price','ceiling_price','floor_price')):official.add(s)
    from security_master import evidence
    known=evidence(root,day)
    for s,q in anchors.items():
        k=known.get(s)
        if not k or k['exchange']!=q[2] or k['security_type']=='other':bad.add(s)
    anchors={s:q for s,q in anchors.items() if re.fullmatch('[A-Z][A-Z0-9]{2}',s) and q[2] in ('HOSE','HNX') and s not in failed|bad|official}
    # Independent listing evidence can support normal-band estimates even when
    # the symbol was omitted from the price-limit API. Require explicit stock
    # type and confirmation at both ends of the validation window.
    eligible={s:k for s,k in known.items() if k['exchange'] in ('HOSE','HNX') and k['security_type']=='stock' and s not in failed|bad|official and s not in anchors}
    universe=set(anchors)|set(eligible)
    if not universe:return {}
    recent={s:{} for s in universe}; counts={s:0 for s in universe}; sessions=set(); latest=''
    try:
        with (root/'eod_prices.csv').open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                s=str(r.get('Mã','')).strip().upper()
                if s not in universe and s!='VNINDEX':continue
                d=day_key(r.get('Ngày'))
                if not d:continue
                if s=='VNINDEX':
                    latest=max(latest,d)
                    if start<=d<=day:sessions.add(d)
                    continue
                if d<=day:counts[s]+=1
                if not start<=d<=day:continue
                if d in recent[s]:bad.add(s);continue
                recent[s][d]=tuple(number(r.get(k)) for k in ('Giá mở cửa','Giá cao nhất','Giá thấp nhất','Giá đóng cửa','Khối lượng khớp lệnh'))
    except (OSError,ValueError,TypeError):return {}
    if latest!=day or day not in sessions:return {}
    sessions=sorted(sessions);out={}
    def valid_ohlc(row,ex,hi,lo):
        if row is None or any(x is None for x in row):return False
        o,h,l,c,v=row
        if not 0<l<=min(o,c)<=max(o,c)<=h or v<=0 or l<lo-1e-7 or h>hi+1e-7:return False
        return all(abs(x/float(tick(x,ex))-round(x/float(tick(x,ex))))<1e-6 for x in (o,h,l,c))
    # At least five observed sessions, with the same independently sourced
    # exchange throughout. The initial close is not treated as an official reference.
    # Same-day listing evidence alone cannot establish past membership.
    if len(sessions)>=5:
        days=sessions[-5:]
        history=[evidence(root,d) for d in days]
        for s,k in eligible.items():
            ex=k['exchange']
            if s in bad or counts[s]<60:continue
            if any(s not in h or h[s]['exchange']!=ex or h[s]['security_type']!='stock' or h[s]['evidence_date']>=days[0] for h in history[:1]):continue
            if any(s not in h or h[s]['exchange']!=ex or h[s]['security_type']=='other' for h in history[1:]):continue
            series=recent[s]; first=series.get(days[0])
            if first is None or any(x is None for x in first):continue
            if not valid_ohlc(first,ex,float('inf'),0):continue
            prev=first[3];ok=True
            for d in days[1:]:
                hi,lo=ordinary_limits(prev,ex); row=series.get(d)
                if not valid_ohlc(row,ex,hi,lo):ok=False;break
                ref=prev;prev=row[3]
            if not ok:continue
            p=prev
            state='ceiling' if p>ref and abs(p-hi)<1e-7 else 'floor' if p<ref and abs(p-lo)<1e-7 else ''
            if state:out[s]=dict(symbol=s,exchange=ex,price=p,reference=ref,ceiling=hi,floor=lo,volume=series[day][4],pct=(p/ref-1)*100,state=state,source='EOD_LISTING_BAND_ESTIMATE',anchor=days[0],listing_source=k['source'])
    for s,(anchor,_,ex,ref,hi,lo) in anchors.items():
        if s in bad or counts[s]<60 or anchor not in sessions:continue
        # Reject special-session anchors; validate the whole sequence from official band.
        if ordinary_limits(ref,ex)!=(hi,lo):continue
        days=[d for d in sessions if d>=anchor]; series=recent[s]
        if len(days)<2 or not valid_ohlc(series.get(anchor),ex,hi,lo):continue
        prev=series[anchor][3]; ok=True
        for d in days[1:]:
            hi,lo=ordinary_limits(prev,ex); row=series.get(d)
            if not valid_ohlc(row,ex,hi,lo):ok=False;break
            ref=prev;prev=row[3]
        if not ok:continue
        p=prev
        state='ceiling' if p>ref and abs(p-hi)<1e-7 else 'floor' if p<ref and abs(p-lo)<1e-7 else ''
        if state:out[s]=dict(symbol=s,exchange=ex,price=p,reference=ref,ceiling=hi,floor=lo,volume=series[day][4],pct=(p/ref-1)*100,state=state,source='EOD_NORMAL_BAND_ESTIMATE',anchor=anchor)
    return out
