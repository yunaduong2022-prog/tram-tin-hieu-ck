"""Home-only verified source adapters; no new stock/sector scoring engine."""
from pathlib import Path
import math
import html
import pandas as pd

ROOT=Path(__file__).resolve().parent

def official_market(canonical, asof, root=ROOT, *, ssi=None, published=None):
    """Use exact-session SSI DailyIndex, otherwise validated published HOSE breadth.
    No mixing of sample and exchange values or of historical turnover sources.
    """
    if ssi is None or published is None:
        try:
            from ssi_market_breadth import load_breadth
            from hose_breadth_daily import load
        except ImportError:
            return {}
        ssi=ssi or load_breadth; published=published or load
    end=pd.Timestamp(asof).normalize(); data=Path(root)/'data'
    if canonical.empty or end not in canonical.index or pd.isna(canonical.loc[end]):return {}
    day=end.strftime('%Y-%m-%d'); r=ssi(data,day)
    if not r or r.get('scope')!='SSI_DAILY_INDEX':r=None
    breadth=r or published(data,day,float(canonical.loc[end]))
    out={'breadth':breadth,'breadth_source': 'SSI DailyIndex' if r else (breadth.get('source') if breadth else None)}
    def matched(date):
        x=ssi(data,date.strftime('%Y-%m-%d'))
        if not x or x.get('scope')!='SSI_DAILY_INDEX':return None
        v=x.get('matched_value'); deal=x.get('deal_value'); total=x.get('total_value')
        if any(type(k) is not int or k<0 for k in (v,deal,total)) or v<=0 or v+deal!=total:return None
        return v/1e9
    dates=canonical.loc[:end].index[-21:]
    vals=[matched(d) if pd.notna(canonical.loc[d]) else None for d in dates]
    out['matched_source']='SSI DailyIndex' if vals and vals[-1] is not None else None
    out['matched']=vals[-1] if vals else None
    out['matched_coverage']=sum(v is not None for v in vals)
    out['matched_pct']=100*(vals[-1]/(sum(vals[:-1])/20)-1) if len(vals)==21 and all(v is not None for v in vals) else None
    if out['matched'] is None:
        from hose_public_v3310 import liquidity
        names=[d.strftime('%Y-%m-%d') for d in dates]
        fallback=liquidity(root,names,{d.strftime('%Y-%m-%d'):canonical.loc[d] for d in dates})
        if fallback['matched'] is not None:out.update(fallback)
    return out

def spark_svg(history, color):
    """Same cached series as Vĩ mô; compact 12-observation line, no interpolation."""
    vals=[float(v) for _,v in history[-12:] if v is not None and math.isfinite(v)]
    if len(vals)<2:return ''
    lo,hi=min(vals),max(vals);span=hi-lo or 1
    pts=' '.join(f'{2+60*i/(len(vals)-1):.1f},{20-17*(v-lo)/span:.1f}' for i,v in enumerate(vals))
    return f'<svg viewBox="0 0 64 23" width="64" height="23" role="img" aria-label="Xu hướng 12 quan sát"><polyline points="{pts}" fill="none" stroke="{html.escape(color,quote=True)}" stroke-width="1.5"/></svg>'

def ranked_codes(table, name, first, allowed):
    """Reuse an explicit ranked stock table only, without recomputing scores.
    Exact industry and code membership; first leader must agree with summary.
    """
    result=[first] if first in allowed else []
    if not result or not isinstance(table,pd.DataFrame):return result
    extra=table.attrs.get('min3308_ranked')
    if not isinstance(extra,dict):return result
    rows=extra.get(name,[])
    if not isinstance(rows,(tuple,list)) or not rows or rows[0]!=first:return result
    for code in rows:
        if isinstance(code,str) and code in allowed and code not in result:result.append(code)
        if len(result)==3:break
    return result

def attach_ranked(leaders,*details):
    """Recognize explicit rank columns only. Otherwise retain original one leader."""
    if not isinstance(leaders,pd.DataFrame):return leaders
    out=leaders.copy(); ranked={}
    for d in details:
        if not isinstance(d,pd.DataFrame) or not {'Ngành','Mã','Hạng'}.issubset(d.columns):continue
        for name,part in d.groupby('Ngành',sort=False):
            x=part.copy();x['_rank']=pd.to_numeric(x['Hạng'],errors='coerce');x=x.dropna(subset=['_rank','Mã'])
            if x['_rank'].duplicated().any() or x['Mã'].duplicated().any() or x.empty or x['_rank'].min()!=1:continue
            ranked[str(name)]=x.sort_values('_rank')['Mã'].astype(str).tolist()
    out.attrs['min3308_ranked']=ranked
    return out

def existing_csv_flow(calendar, asof, kind, root=ROOT, *, reader=None):
    """Reuse the same R2 aggregate reader as both detailed market-flow pages.
    This is a separate CafeF VNINDEX series, never merged with HOSE report data.
    """
    if reader is None:
        try:from vnindex_institutional_flow import _market_proprietary as reader
        except ImportError:return None
    path=Path(root)/'data'/({'foreign':'foreign_vnindex_flow.csv','proprietary':'proprietary_vnindex.csv'}[kind])
    if not path.is_file():return None
    end=pd.Timestamp(asof).normalize();dates=sorted(set(pd.Timestamp(d).normalize() for d in calendar if pd.notna(d) and pd.Timestamp(d).normalize()<=end))[-20:]
    if not dates or dates[-1]!=end:return None
    hist=[]
    for day in dates:
        value=None
        try:
            x=reader(path,[day])
            if x and x.get('found')==1:
                b,s,n=(float(x[k]) for k in ('buy','sell','net'))
                if all(math.isfinite(v) for v in (b,s,n)) and min(b,s)>=0 and b+s>0 and abs(n-(b-s))<=1:
                    value=n/1e9
        except (OSError,ValueError,KeyError,TypeError,AttributeError):pass
        hist.append((day,value))
    known=[(d,v) for d,v in hist if v is not None]
    if not known:return None
    return dict(today=hist[-1][1],total=sum(v for _,v in known) if len(known)==20 else None,coverage=len(known),history=hist,latest_date=known[-1][0],latest_value=known[-1][1],source='CafeF · kho tổng VNINDEX (R2)',scope='VNINDEX · tổng theo module gốc; không ghép với báo cáo HOSE')

def choose_flow(primary, alternate):
    """Prefer verified latest date; if both current prefer primary, no splice."""
    if alternate and (not primary['coverage'] or (primary['today'] is None and alternate['today'] is not None)):
        return alternate
    return primary

def distribution(prices, volumes, n=25):
    """Display-only conventional proxy: down >=0.2% and volume > previous session.
    No inferred volume, missing slots or expiration rules; not a trading signal.
    """
    p=prices.tail(n+1);v=volumes.reindex(p.index)
    if len(p)!=n+1 or p.isna().any() or v.isna().any() or not all(math.isfinite(float(x)) and x>0 for x in list(p)+list(v)):return None
    return int(((p.pct_change()<=-0.002) & (v>v.shift())).iloc[1:].sum())

def canonical_volume(frame, prices):
    if not isinstance(frame,pd.DataFrame):return pd.Series(dtype=float)
    key=next((k for k in ('Khối lượng khớp lệnh','Volume','volume') if k in frame),None)
    date=next((k for k in ('Ngày','Date','date','time','Time','datetime','Datetime') if k in frame),None)
    if key is None or (date is None and not isinstance(frame.index,pd.DatetimeIndex)):return pd.Series(dtype=float)
    x=frame.copy()
    if 'Mã' in x:x=x[x['Mã'].astype(str).str.upper().str.strip().eq('VNINDEX')]
    raw=x[date] if date else x.index
    if pd.api.types.is_numeric_dtype(raw):return pd.Series(dtype=float)
    idx=pd.DatetimeIndex(pd.to_datetime(raw,errors='coerce'))
    if idx.tz is not None:idx=idx.tz_convert('Asia/Ho_Chi_Minh').tz_localize(None)
    v=pd.Series(pd.to_numeric(x[key],errors='coerce').to_numpy(),index=idx.normalize());v=v[~v.index.isna()];v=v[~v.index.duplicated(keep=False)]
    return v.reindex(prices.index)

def corporate_calendar(root=ROOT, *, asof=None, loader=None):
    """Reuse existing reviewed VSDC/manual event loader, separate from macro releases."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    if loader is None:
        try:from stock_events_v3055 import upcoming as loader
        except ImportError:return []
    asof=asof or datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date(); data=Path(root)/'data'
    codes=sorted({p.stem for folder in ('stock_events','stock_events_auto') for p in (data/folder).glob('*.json')});result=[]
    for code in codes:
        try: rows=loader(code,root=data,asof=asof,days=30)
        except (OSError,ValueError,TypeError,KeyError,AttributeError):continue
        for r in rows:
            if r.get('status')=='confirmed' and r.get('start') and r['start']>=asof and str(r.get('url','')).startswith('https://'):
                result.append((r['start'],code,str(r['title']),str(r['source']),str(r['url'])))
    return sorted(set(result))[:5]
