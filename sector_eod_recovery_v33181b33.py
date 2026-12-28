"""B33: private EOD audit and conservative staging, no network or production writes.
Use current observed roster, not a historical membership or listing assertion.
Input candidate must be an authorized SSI export in the SAME adjusted OHLCV basis
as the warehouse (VND thousands, shares). No price conversion or forward filling.
"""
import argparse
from collections import Counter
from pathlib import Path
import json
import re
import hashlib
import datetime as dt
import numpy as np
import pandas as pd

COLS=['Mã','Ngày','Giá mở cửa','Giá cao nhất','Giá thấp nhất','Giá đóng cửa','Khối lượng khớp lệnh']
CODE, DAY, OPEN, HIGH, LOW, CLOSE, VOL=COLS
PRICES=COLS[2:6]


def normalized(frame):
    if not set(COLS)<=set(frame):raise ValueError('OHLCV schema missing')
    x=frame[COLS].copy()
    x[CODE]=x[CODE].astype('string').str.strip().str.upper()
    # Explicit formats: avoid day/month ambiguity; reject dates with time or invalid date.
    s=x[DAY].astype('string'); d=pd.to_datetime(s,format='%d/%m/%Y',errors='coerce')
    x[DAY]=d.fillna(pd.to_datetime(s,format='%Y-%m-%d',errors='coerce'))
    for c in PRICES+[VOL]:x[c]=pd.to_numeric(x[c],errors='coerce')
    return x


def valid_prices(x):
    return (np.isfinite(x[PRICES]).all(axis=1)&x[PRICES].gt(0).all(axis=1)&
        x[HIGH].ge(x[[OPEN,LOW,CLOSE]].max(axis=1))&x[LOW].le(x[[OPEN,HIGH,CLOSE]].min(axis=1)))


def valid_vol(x):
    return np.isfinite(x[VOL])&x[VOL].ge(0)&x[VOL].mod(1).eq(0)


def clean_for_audit(raw):
    x=normalized(raw).dropna(subset=[CODE,DAY]).drop_duplicates()
    return x.drop_duplicates([CODE,DAY],keep=False)


def calendar(index, asof):
    end=pd.Timestamp(asof).normalize();x=clean_for_audit(index)
    x=x[(x[CODE]=='VNINDEX')&x[DAY].le(end)&np.isfinite(x[CLOSE])&x[CLOSE].gt(0)]
    dates=pd.DatetimeIndex(x[DAY].unique()).sort_values()[-252:]
    if not len(dates) or dates[-1]!=end:raise ValueError('VNINDEX exact target date missing')
    return dates


def audit(doc, raw, dates, previous=None, meta=None):
    end=dates[-1];codes=sorted(r['symbol'] for r in doc['rows'] if r['exchange']=='HOSE')
    if dt.date.fromisoformat(doc['observed_date'])<end.date():raise ValueError('Stale snapshot')
    if len(set(codes))!=len(codes):raise ValueError('Duplicate catalog code')
    allrows=normalized(raw);allrows=allrows[allrows[CODE].isin(codes)&allrows[DAY].le(end)].drop_duplicates()
    conflict=allrows[allrows.duplicated([CODE,DAY],keep=False)].groupby(CODE)[DAY].nunique().to_dict()
    x=allrows.drop_duplicates([CODE,DAY],keep=False)
    good=x[np.isfinite(x[CLOSE])&x[CLOSE].gt(0)];hist=good.groupby(CODE)[DAY].max().to_dict()
    p=good[good[DAY].isin(dates)].pivot(index=DAY,columns=CODE,values=CLOSE).reindex(index=dates,columns=codes)
    v=x[x[DAY].isin(dates)&valid_vol(x)].pivot(index=DAY,columns=CODE,values=VOL).reindex_like(p)
    o=x[x[DAY].isin(dates)&valid_prices(x)].pivot(index=DAY,columns=CODE,values=CLOSE).reindex_like(p)
    before={r['symbol']:r['exchange'] for r in (previous or {}).get('rows',[])}
    failures={}
    for entry in (meta or {}).get('failed',[]):
        if isinstance(entry,str) and ':' in entry:
            c,reason=entry.split(':',1);failures[c.strip().upper()]=reason.strip()
    rows=[]
    for c in codes:
        s=p[c]; present=pd.notna(s.iloc[-1]); last=hist.get(c)
        rec={'symbol':c,'previous_board':before.get(c,''),'current_board':'HOSE','last_price_date':last.strftime('%Y-%m-%d') if last is not None else '',
             'has_eod':bool(present),'has_eod_volume':bool(pd.notna(v[c].iloc[-1])),'has_eod_ohlc':bool(pd.notna(o[c].iloc[-1])),
             'price_sessions_252':int(s.count()),'volume_sessions_252':int(v[c].count()),'conflicting_dates':int(conflict.get(c,0)),
             'status':'NO_VALID_HISTORY' if last is None else 'MISSING_EOD' if not present else 'EOD_PRESENT',
             'collector_note':failures.get(c,''),'listing_status':'not_verified'}
        for n in (1,5,20,60):
            rec[f'endpoints_{n}']=bool(len(s)>n and pd.notna(s.iloc[-1]) and pd.notna(s.iloc[-n-1]))
            rec[f'full_prices_{n}']=bool(len(s)>n and s.iloc[-n-1:].notna().all())
            rec[f'full_turnover_{n}']=bool(len(s)>=2*n and (s.iloc[-2*n:].notna()&v[c].iloc[-2*n:].notna()).all())
        rows.append(rec)
    return pd.DataFrame(rows)


def stage(raw,candidate,codes,dates):
    """Fill only absent keys from confirmed same-basis export. Reject whole symbol
    on duplicate conflict, invalid row, no overlap, or any mismatch at overlap.
    Never replace an existing observation, even one that is incomplete.
    New symbols are quarantined pending identity and price-basis review.
    """
    base=normalized(raw); src=normalized(candidate); decisions=[]; additions=[]
    for c,g in src.groupby(CODE,dropna=False):
        if pd.isna(c) or c not in codes:
            decisions.append({'symbol':str(c),'status':'OUTSIDE_SCOPE','added':0});continue
        g=g.drop_duplicates(); b=base[base[CODE]==c].drop_duplicates()
        reason=None
        if g[DAY].isna().any() or not g[DAY].isin(dates).all() or not valid_prices(g).all() or not valid_vol(g).all():reason='INVALID_OR_OFF_CALENDAR'
        elif g.duplicated(DAY).any() or b.duplicated(DAY).any():reason='DUPLICATE_CONFLICT'
        else:
            same=g.merge(b,on=DAY,suffixes=('_new','_old'))
            if len(same)<2:reason='INSUFFICIENT_OVERLAP_REVIEW'
            elif any(not np.isclose(same[k+'_new'],same[k+'_old'],rtol=0,atol=1e-8,equal_nan=False).all() for k in PRICES+[VOL]):reason='PRICE_OR_VOLUME_BASIS_MISMATCH'
        if reason:decisions.append({'symbol':c,'status':reason,'added':0});continue
        a=g[~g[DAY].isin(b[DAY])];additions.append(a)
        decisions.append({'symbol':c,'status':'STAGED' if len(a) else 'NO_NEW_ROWS','added':len(a)})
    # Preserve existing values and row order, only append explicitly accepted rows.
    a=pd.concat(additions,ignore_index=True) if additions else pd.DataFrame(columns=COLS)
    a=a.copy();a[DAY]=a[DAY].dt.strftime('%d/%m/%Y') if len(a) else a[DAY]
    return a,pd.DataFrame(decisions,columns=['symbol','status','added'])


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo',default='.');ap.add_argument('--snapshot',required=True);ap.add_argument('--previous');ap.add_argument('--out',required=True)
    ap.add_argument('--candidate');ap.add_argument('--confirm-same-basis',action='store_true')
    args=ap.parse_args(argv);root=Path(args.repo).resolve();out=Path(args.out).expanduser().resolve()
    if out.is_relative_to(root) or out.exists():raise ValueError('Use a NEW private output directory outside repository')
    import sector_preview_v33181b28 as P
    doc=P.load_private(args.snapshot,'127.0.0.1',root)
    previous=P.load_private(args.previous,'127.0.0.1',root) if args.previous else None
    if previous and previous['observed_at']>=doc['observed_at']:raise ValueError('Previous snapshot must precede current')
    if not previous:
        from sector_sync_v33181b32 import previous_observation
        previous=previous_observation(doc,args.snapshot,'127.0.0.1',root,P.load_private)
    meta=json.loads((root/'data/eod_meta.json').read_text(encoding='utf-8-sig'))
    raw=pd.read_csv(root/'data/eod_prices.csv',encoding='utf-8-sig',dtype={CODE:str},low_memory=False)
    idx=pd.read_csv(root/'data/index_prices.csv',encoding='utf-8-sig',dtype={CODE:str},low_memory=False)
    dates=calendar(idx,meta['latest_date']);a=audit(doc,raw,dates,previous,meta)
    result={'version':'V33181B33','asof':dates[-1].date().isoformat(),'snapshot':doc['observed_at'],'scope':'private_current_observed_roster','total':len(a),'has_eod':int(a.has_eod.sum()),'has_eod_volume':int(a.has_eod_volume.sum()),'has_eod_ohlc':int(a.has_eod_ohlc.sum()),'states':dict(Counter(a.status)),'previous_snapshot':previous['observed_at'] if previous else None,'hnx_to_hose_observed':int(a.previous_board.eq('HNX').sum()) if previous else None,'period_endpoints':{str(n):int(a[f'endpoints_{n}'].sum()) for n in (1,5,20,60)},'production_changed':False,'listing_verified':False}
    if args.candidate:
        if not args.confirm_same_basis:raise ValueError('Explicit same-basis confirmation required; no inferred adjustments')
        candidate=Path(args.candidate).resolve();b=pd.read_csv(candidate,encoding='utf-8-sig',dtype={CODE:str},low_memory=False)
        add,decisions=stage(raw,b,set(a.symbol),dates)
        result.update(staged_rows=len(add),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),staged_states=dict(Counter(decisions.status)))
    out.mkdir(parents=True,exist_ok=False)
    a.to_csv(out/'MIN_B33_COVERAGE.csv',index=False,encoding='utf-8-sig')
    if args.candidate:
        add.to_csv(out/'MIN_B33_STAGED_ROWS.csv',index=False,encoding='utf-8-sig')
        decisions.to_csv(out/'MIN_B33_REVIEW.csv',index=False,encoding='utf-8-sig')
        merged=pd.concat([raw,add],ignore_index=True);after=audit(doc,merged,dates,previous,meta)
        after.to_csv(out/'MIN_B33_COVERAGE_AFTER.csv',index=False,encoding='utf-8-sig')
        result['has_eod_after_staging']=int(after.has_eod.sum())
    (out/'MIN_B33_SUMMARY.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False));print('B33 PRIVATE AUDIT READY',out)

if __name__=='__main__':main()
