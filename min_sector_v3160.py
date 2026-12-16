"""MIN Sector Intelligence V3.1.6.0 — read-only, current watchlist research.
No orders, network calls, or modifications to the existing signal engine.
"""
from __future__ import annotations
import numpy as np
import pandas as pd

TABS = ('Tổng quan ngành', 'Dòng dẫn sóng', 'Luân chuyển dòng tiền', 'Sức mạnh cổ phiếu', 'Triển vọng ngành', 'Tài chính & Định giá')
ALIASES = {'Dòng tiền & Luân chuyển': TABS[2], 'Cảnh báo luân chuyển dòng tiền': TABS[2], 'Vị thế cổ phiếu ngành': TABS[3], 'Xếp hạng cổ phiếu': TABS[3], 'Tác động ngành': TABS[4], 'Định giá ngành': TABS[5]}
# Ranking uses four comparable factors; institutional data not yet integrated.
WEIGHTS = {'RS 20':30,'GTGD 5/TB20':25,'Trên MA50 (%)':20,'Trên MA20 (%)':20}
PERIODS = (1,5,20,60)

def normalize_sub(sub):
    return ALIASES.get(sub,sub)

def groups_for(groups):
    from ma_bds_subsectors import SUBSECTORS
    # Disjoint child BDS buckets, parent not repeated. Other watchlist groups may overlap.
    result = {k:list(dict.fromkeys(str(x).strip().upper() for x in v)) for k,v in groups.items() if k not in ('Họ Vingroup','Họ Gelex','VN30','Danh mục cũ của bạn')}
    if 'Bất động sản' in result:
        parent = set(result.pop('Bất động sản'))
        covered = set()
        for name, syms in SUBSECTORS.items():
            members = sorted(parent.intersection(syms)-covered)
            if members: result['BĐS '+name] = members; covered.update(members)
        if parent-covered: result['BĐS chưa phân nhóm'] = sorted(parent-covered)
    return result

def _number(x):
    try:
        x=float(x); return x if np.isfinite(x) else np.nan
    except (TypeError,ValueError): return np.nan

def _rotation(rs,delta):
    if not np.isfinite(rs) or not np.isfinite(delta): return 'Thiếu dữ liệu'
    if rs==0 or delta==0: return 'Trung tính'
    return ('Dẫn dắt' if delta>0 else 'Suy yếu') if rs>0 else ('Cải thiện' if delta>0 else 'Tụt hậu')

def sector_benchmark(raw, mkt, path, asof):
    """Prefer exact VNINDEX closes from index file, fill only exact raw VNINDEX dates.
    Never mix a proxy with the official benchmark. Report overlaps that disagree.
    """
    def extract(frame):
        x=frame.loc[frame['Mã'].astype(str).str.strip().str.upper().isin(['VNINDEX','VN-INDEX']), ['Ngày','Giá đóng cửa']].copy()
        x['Ngày']=pd.to_datetime(x['Ngày'],dayfirst=True,errors='coerce').dt.normalize()
        x['Giá đóng cửa']=pd.to_numeric(x['Giá đóng cửa'],errors='coerce')
        x=x.dropna().loc[lambda t:t['Giá đóng cửa'].gt(0)&np.isfinite(t['Giá đóng cửa'])]
        # Conflicting duplicate dates are invalid, not arbitrary last-row wins.
        return x.groupby('Ngày')['Giá đóng cửa'].agg(lambda v:v.iloc[0] if v.nunique()==1 else np.nan).dropna()
    a=extract(raw)
    try: b=extract(pd.read_csv(path,usecols=['Mã','Ngày','Giá đóng cửa']))
    except (OSError,ValueError,KeyError): b=pd.Series(dtype=float,index=pd.DatetimeIndex([]))
    end=pd.Timestamp(asof).normalize(); a=a[a.index<=end]; b=b[b.index<=end]
    # For synthetic or historical fixtures outside file range, preserve explicit benchmark only
    # in caller-level tests; production must never substitute an unknown proxy.
    overlap=a.index.intersection(b.index)
    conflicts=overlap[~np.isclose(a.loc[overlap],b.loc[overlap],rtol=0,atol=.02)]
    result=b.combine_first(a).sort_index()
    source='VN-Index: index_prices.csv + EOD đúng ngày' if not b.empty else 'VN-Index: EOD đúng ngày'
    if len(conflicts): source+=f' · {len(conflicts)} phiên lệch nguồn (ưu tiên file chỉ số)'
    if result.empty: source='Chưa có VN-Index chính thức'
    return result,source


def analytics(raw, mkt, groups, asof=None):
    """Exact common session endpoints; never forward fill stale stocks or index.
    Prices in thousands VND per source; turnover is relative only. Coverage is per group.
    """
    cols=['Mã','Ngày','Giá đóng cửa','Khối lượng khớp lệnh']
    d=raw.reindex(columns=cols).copy()
    d['Ngày']=pd.to_datetime(d['Ngày'],dayfirst=True,errors='coerce').dt.normalize()
    d['Mã']=d['Mã'].astype(str).str.strip().str.upper()
    for c in cols[2:]: d[c]=pd.to_numeric(d[c],errors='coerce')
    if asof is not None: d=d[d['Ngày']<=pd.Timestamp(asof).normalize()]
    d=d.dropna(subset=['Ngày']).drop_duplicates().drop_duplicates(['Ngày','Mã'],keep=False)
    if d.empty: return pd.DataFrame(),pd.DataFrame(),None
    dates=pd.DatetimeIndex(sorted(d['Ngày'].unique()))[-66:]
    d=d[d['Ngày'].isin(dates)]
    p=d.pivot(index='Ngày',columns='Mã',values=cols[2]).reindex(dates)
    p=p.where(np.isfinite(p)&(p>0))
    v=d.pivot(index='Ngày',columns='Mã',values=cols[3]).reindex(index=dates,columns=p.columns)
    v=v.where(np.isfinite(v)&(v>=0))
    b=pd.Series(mkt,dtype=float).copy(); b.index=pd.to_datetime(b.index,errors='coerce').normalize(); b=b[~b.index.duplicated(keep='last')].reindex(dates); b=b.where(np.isfinite(b)&(b>0))
    latest=dates[-1]; current=p.iloc[-1]; stock=pd.DataFrame(index=p.columns); stock['Giá']=current
    for n in PERIODS:
        r=100*(current/p.iloc[-n-1]-1) if len(p)>n else current*np.nan
        stock[f'% {n}p']=r
        br=100*(b.iloc[-1]/b.iloc[-n-1]-1) if len(b)>n else np.nan
        stock[f'RS {n}']=r-br
    if len(p)>=26:
        prev=100*(p.iloc[-6]/p.iloc[-26]-1); br=100*(b.iloc[-6]/b.iloc[-26]-1)
        stock['RS trước']=prev-br
    else: stock['RS trước']=np.nan
    for n in (20,50):
        ma=p.tail(n).mean().where(p.tail(n).count()==n) if len(p)>=n else current*np.nan
        stock[f'MA{n}']=ma
        stock[f'Trên MA{n}']=(current>ma).astype(float).where(current.notna()&ma.notna())
    turnover=p*v
    if len(p)>=25:
        recent=turnover.tail(5).mean().where(turnover.tail(5).count()==5)
        prior=turnover.iloc[-25:-5].mean().where(turnover.iloc[-25:-5].count()==20)
        stock['GTGD gần']=recent.where(prior>0); stock['GTGD trước']=prior.where(recent.notna()&(prior>0))
    else: stock['GTGD gần']=stock['GTGD trước']=np.nan
    stock['GTGD 5/TB20']=stock['GTGD gần']/stock['GTGD trước']
    # Price-position proxy: 20-session prior closing-price resistance, not intraday high.
    top=p.iloc[-21:-1].max().where(p.iloc[-21:-1].count()==20) if len(p)>=21 else current*np.nan
    stock['Cách đỉnh đóng cửa 20p (%)']=100*(current/top-1)
    gap=stock['Cách đỉnh đóng cửa 20p (%)']; ma=stock['MA20']
    stock['Vị trí giá']=np.select([gap.isna()|ma.isna(),current<ma*.97,gap>0,gap>=-3,abs(current/ma-1)<=.03],['Thiếu dữ liệu','Dưới MA20','Vượt đỉnh đóng cửa','Kiểm định đỉnh','Gần MA20'],default='Trong biên 20p')
    daily=p/p.shift(1)-1
    stock['Cảnh báo giá']=np.where(daily.tail(20).abs().gt(.30).any(), 'Biến động >30%/phiên: kiểm tra điều chỉnh giá', '')
    stock=stock.loc[current.notna()].copy()
    rows=[]
    for name,syms in groups.items():
        total=len(set(syms)); s=stock.loc[stock.index.intersection(syms)]
        if not total: continue
        row={'Ngành':name,'Có giá':len(s),'Rổ':total,'Độ phủ (%)':100*len(s)/total}
        for n in PERIODS: row[f'% {n}p']=s[f'% {n}p'].mean()
        # Exact same cohort for current and prior RS; missing cohort => no rotation.
        rs=s[['RS 20','RS trước']].dropna(); now=s['RS 20'].dropna(); row['RS 20']=now.mean() if len(now)>=3 and len(now)/total>=.6 else np.nan; row['RS luân chuyển']=rs['RS 20'].mean() if len(rs)>=3 and len(rs)/total>=.6 else np.nan; row['Động lượng RS']=float((rs['RS 20']-rs['RS trước']).mean()) if len(rs)>=3 and len(rs)/total>=.6 else np.nan
        for n in (20,50): row[f'Trên MA{n} (%)']=s[f'Trên MA{n}'].mean()*100
        t=s[['GTGD gần','GTGD trước']].dropna(); denom=t['GTGD trước'].sum(); row['GTGD 5/TB20']=t['GTGD gần'].sum()/denom if denom>0 else np.nan
        counts=[len(rs),s['Trên MA20'].count(),s['Trên MA50'].count(),len(t)]
        complete=s[['RS 20','Trên MA20','Trên MA50','GTGD gần','GTGD trước','% 5p']].dropna()
        row['Độ phủ điểm (%)']=100*len(complete)/total
        row['Mã đủ điểm']=len(complete)
        row['Chất lượng điểm']='Rổ ít mã (<3)' if total<3 else 'Thiếu độ phủ (<60%)' if len(complete)/total<.6 or len(complete)<3 else 'Đủ dữ liệu'
        row['Trạng thái']=_rotation(rs['RS 20'].mean(),row['Động lượng RS']) if min(counts[0],len(rs))>=3 and min(counts[0],len(rs))/total>=.6 else 'Thiếu dữ liệu'
        rows.append(row)
    out=pd.DataFrame(rows)
    if out.empty: return out,stock,latest
    eligible=(out['Độ phủ điểm (%)']>=60)&(out['Độ phủ điểm (%)']*out['Rổ']/100>=3-1e-8)&out[list(WEIGHTS)+['% 5p']].notna().all(axis=1)
    out['Điểm ngành']=np.nan
    if eligible.any():
        sub=out.loc[eligible,list(WEIGHTS)]
        # Absolute anchored factors, independent of which other sectors are visible.
        rs=(50+5*sub['RS 20']).clip(0,100)
        ratio=sub['GTGD 5/TB20']; direction=out.loc[eligible,'% 5p']
        # Low turnover is not bullish on a falling market. Neutral 50 for quiet rising market only.
        flow=(50+25*(ratio-1)).clip(0,100).where(direction>0,(50-25*ratio).clip(0,50))
        flow=flow.where(direction.ne(0),50)
        out.loc[eligible,'Điểm ngành']=(30*rs+25*flow+20*sub['Trên MA50 (%)']+20*sub['Trên MA20 (%)'])/95
    return out.sort_values(['Điểm ngành','RS 20','Ngành'],ascending=[False,False,True],na_position='last').reset_index(drop=True),stock,latest

def stock_table(stock, sector_members, cap_map, screener, min_cap=0, period=20):
    t=stock.loc[stock.index.intersection(sector_members)].copy()
    t['RS ngành']=t[f'% {period}p']-t[f'% {period}p'].mean() # before cap filter
    t['Vốn hóa (tỷ)']=[_number(cap_map.get(c)) for c in t.index]; t.loc[t['Vốn hóa (tỷ)']<=0,'Vốn hóa (tỷ)']=np.nan
    sc=screener.drop_duplicates('Mã').set_index('Mã') if 'Mã' in screener else pd.DataFrame()
    t['Điểm kỹ thuật']=pd.to_numeric(sc.get('Score',pd.Series(dtype=float)),errors='coerce').reindex(t.index)
    for col in ('Điểm FA','Trạng thái FA'):
        t[col]=sc.get(col,pd.Series(dtype=object)).reindex(t.index)
    if min_cap>0: t=t[t['Vốn hóa (tỷ)']>=min_cap]
    t=t.sort_values(['Điểm kỹ thuật',f'RS {period}'],ascending=False,na_position='last',kind='stable')
    t.index.name='Mã'; return t.reset_index()[['Mã','Giá','Vốn hóa (tỷ)',f'% {period}p',f'RS {period}','RS ngành','GTGD 5/TB20','Vị trí giá','Cách đỉnh đóng cửa 20p (%)','Điểm kỹ thuật','Cảnh báo giá','Điểm FA','Trạng thái FA']]
