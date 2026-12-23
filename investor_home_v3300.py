"""Investor landing panel. Read-only EOD data; no engine or signal changes."""
from pathlib import Path
import math
import pandas as pd

CODE, DAY, CLOSE, VOL = 'Mã', 'Ngày', 'Giá đóng cửa', 'Khối lượng khớp lệnh'
INDEX = ('VNINDEX', 'VN30', 'HNXINDEX', 'UPCOMINDEX')


def _clean(raw):
    if not isinstance(raw, pd.DataFrame) or not {CODE, DAY, CLOSE}.issubset(raw.columns):
        return pd.DataFrame(columns=[CODE, DAY, CLOSE, VOL])
    x = raw[[c for c in (CODE, DAY, CLOSE, VOL) if c in raw]].copy()
    x[CODE] = x[CODE].astype(str).str.strip().str.upper()
    x[DAY] = pd.to_datetime(x[DAY], errors='coerce', dayfirst=True).dt.normalize()
    x[CLOSE] = pd.to_numeric(x[CLOSE], errors='coerce').astype(float)
    x[CLOSE] = x[CLOSE].where(x[CLOSE].map(lambda v: math.isfinite(v) and v > 0))
    if VOL not in x:
        x[VOL] = float('nan')
    else:
        x[VOL] = pd.to_numeric(x[VOL], errors='coerce').astype(float)
        x[VOL] = x[VOL].where(x[VOL].map(lambda v: math.isfinite(v) and v >= 0))
    # Conflicting duplicates are missing, not an arbitrary last quote.
    x = x.dropna(subset=[DAY]).drop_duplicates()
    return x.loc[~x.duplicated([CODE, DAY], keep=False)].sort_values(DAY)


def _num(v):
    return float(v) if pd.notna(v) and math.isfinite(float(v)) else None


def calculate(raw, index_raw, codes, asof):
    day = pd.Timestamp(asof).normalize()
    x = _clean(raw)
    ix = _clean(index_raw)
    if ix.empty:
        ix = x[x[CODE].isin(INDEX)]
    ix = ix[ix[DAY] <= day]
    x = x[(x[DAY] <= day) & x[CODE].isin(set(codes) - set(INDEX))]
    # Use the actual VNINDEX session calendar if present, otherwise the data sample calendar.
    vi = ix[ix[CODE].eq('VNINDEX')]
    calendar = pd.DatetimeIndex(sorted(vi[DAY].unique() if day in set(vi[DAY]) else x[DAY].unique()))
    if day not in calendar:
        calendar = calendar.append(pd.DatetimeIndex([day])).sort_values()
    calendar = calendar[-252:]
    x = x[x[DAY].isin(calendar)]
    result = {'date':day, 'index':{}, 'history':vi.set_index(DAY)[CLOSE].dropna().tail(60), 'universe':len(set(codes)-set(INDEX)), 'coverage':0, 'breadth':None, 'liquidity':None, 'ma':{}, 'extremes':None, 'rows':[]}
    for code in INDEX:
        s = ix[ix[CODE].eq(code)].set_index(DAY)[CLOSE].reindex(calendar)
        if len(s) and pd.notna(s.iloc[-1]):
            last = float(s.iloc[-1]); prev = _num(s.iloc[-2]) if len(s)>1 else None
            result['index'][code] = (last, 100*(last/prev-1) if prev else None)
    if x.empty or not len(calendar):
        return result
    p = x.pivot(index=DAY, columns=CODE, values=CLOSE).reindex(calendar)
    v = x.pivot(index=DAY, columns=CODE, values=VOL).reindex(calendar)
    last = p.iloc[-1]; result['coverage'] = int(last.notna().sum())
    if len(p)>1:
        ret = last.div(p.iloc[-2]).sub(1)*100
        valid = ret.dropna()
        if len(valid):
            result['breadth'] = (int((valid>1e-8).sum()), int((valid.abs()<=1e-8).sum()), int((valid < -1e-8).sum()), len(valid))
        for c in valid.index:
            result['rows'].append({'code':c, 'price':float(last[c]), 'change':float(valid[c])})
    for n in (20,50,200):
        a = p.tail(n)
        ok = a.notna().all() if len(a)==n else pd.Series(False,index=p.columns)
        eligible = last[ok]
        result['ma'][n] = (int((eligible > a.loc[:,ok].mean()).sum()), len(eligible))
    if len(p)==252:
        ok = p.notna().all(); pp=p.loc[:,ok]; now=pp.iloc[-1]; prior=pp.iloc[:-1]
        result['extremes'] = (int((now>prior.max()).sum()),int((now<prior.min()).sum()),len(now)) if len(now) else None
    # Fixed 21-session complete panel; comparable matching sample only, excluding today's session from baseline.
    if len(p)>=21:
        a,b=p.tail(21),v.tail(21); ok=(a.notna() & b.notna()).all()
        if ok.any():
            vals=(a.loc[:,ok]*b.loc[:,ok]/1e6).sum(axis=1)
            avg=float(vals.iloc[:-1].mean()); cur=float(vals.iloc[-1]); result['liquidity']=(cur, avg, (cur/avg-1)*100 if avg>0 else None,int(ok.sum()))
    return result


def _fmt(v, digits=2):
    if v is None: return '—'
    return f'{v:,.{digits}f}'.replace(',','_').replace('.',',').replace('_','.')


def _pct(v):
    return '—' if v is None else ('+' if v>0 else '')+_fmt(v)+'%'


def read_index(raw, path=Path('data/index_prices.csv')):
    if path.is_file():
        try:
            f=pd.read_csv(path, encoding='utf-8-sig')
            if {CODE,DAY,CLOSE}.issubset(f.columns):
                return f, 'data/index_prices.csv'
        except (OSError, ValueError, UnicodeError):
            pass
    return raw, 'Kho giá đang nạp (chỉ mã chỉ số thật)'


def navigation(st, goto, main, sub):
    st.session_state.pop('min3300_home_context',None)
    goto(main,sub)


def render(st, raw, codes, asof, stale, is_eod, goto, open_symbol, dark, index_loader=None, heatmap=None, sector_loader=None, compact_heatmap=None,international_loader=None,hose_scope=None):
    from investor_dashboard_v3303 import render as dashboard
    return dashboard(st, raw, codes, asof, stale, is_eod, goto, open_symbol, dark, index_loader, heatmap, sector_loader, compact_heatmap, international_loader, hose_scope)


def _links(st,goto):
    st.markdown('#### Bạn muốn tìm hiểu điều gì?')
    for cols, items in ((st.columns(3), [('Vĩ mô & chính sách','Vĩ mô',None),('Ngành đáng chú ý','Ngành','Tổng quan ngành'),('Dòng tiền khối ngoại','Thị trường','Dòng tiền khối ngoại')]),(st.columns(3),[('Bản đồ sức mạnh thị trường','Thị trường','Nhận định VNINDEX'),('Cổ phiếu theo dõi','Bộ lọc & Backtest','Watchlist'),('Tìm kiếm cổ phiếu','Bộ lọc & Backtest','Lọc tất cả CP')])):
        for col,(label,main,sub) in zip(cols,items):
            col.button(label+' →',key='min3300_link_'+label,on_click=navigation,args=(st,goto,main,sub),use_container_width=True)
