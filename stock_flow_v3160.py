"""Read-only, calendar-aligned institutional flow research. No vendor or R2 calls."""
from pathlib import Path
import hashlib
import json
import math

SOURCES={'foreign':('Khối ngoại','foreign_stock_flow.csv',('VNSTOCK5_VCI_FOREIGN','SSI_IBOARD_PUBLIC_FOREIGN')),
         'proprietary':('Tự doanh','proprietary_flow.csv',('CAFEF_','VNSTOCK5_VCI_PROPRIETARY'))}
WINDOWS=(1,5,10,20)
PRICE='Giá đóng cửa'
VOL='Khối lượng khớp lệnh'


def num(x):
    try:
        n=float(x)
        return n if math.isfinite(n) else None
    except (TypeError,ValueError,OverflowError):return None


def day(x):
    from datetime import date,datetime
    if isinstance(x,(date,datetime)):
        try:return x.strftime('%Y-%m-%d')
        except ValueError:return None
    for fmt in ('%Y-%m-%d','%d/%m/%Y','%Y-%m-%d %H:%M:%S'):
        try:return datetime.strptime(str(x),fmt).date().isoformat()
        except (ValueError,TypeError):pass
    return None


def read_source(root,source):
    """Return validated data or a safe failure status. Never substitute ranking TOP."""
    import pandas as pd
    from proprietary_flow_collector import validate,InvalidSource
    name,file,prefix=SOURCES[source];p=Path(root)/file
    if not p.is_file():return pd.DataFrame(),'Thiếu file'
    try:
        d=validate(pd.read_csv(p,encoding='utf-8-sig',dtype={'symbol':str,'trading_date':str},low_memory=False))
        if not d.data_source.astype(str).str.startswith(prefix).all():raise ValueError('Wrong source')
        return d.sort_values(['symbol','trading_date']),'Hợp lệ'
    except (OSError,ValueError,TypeError,KeyError,InvalidSource,OverflowError):
        return pd.DataFrame(),'File không hợp lệ'


def histories(frame,asof):
    if frame.empty or not asof:return {}
    out={}
    for row in frame.to_dict('records'):
        d=day(row['trading_date']);c=row['symbol']
        if d and d<=asof:out.setdefault(c,{})[d]=row
    return out


def calendar(df,codes,asof,index_path='data/index_prices.csv'):
    """Observed EOD sessions (union with canonical VN-Index observations); no weekday guessing."""
    import pandas as pd
    if not asof or df.empty or not {'Mã','Ngày'}.issubset(df):return []
    from stock_strength_v3152 import INDEX_CODES
    dates={day(x) for x in df.loc[df['Mã'].isin(set(codes)|set(INDEX_CODES)),'Ngày'].dropna().drop_duplicates().tolist()} - {None}
    if index_path:
        try:
            d=pd.read_csv(index_path,usecols=['Mã','Ngày'],encoding='utf-8-sig')
            dates.update(d.loc[d['Mã'].isin(INDEX_CODES),'Ngày'].map(day).dropna())
        except (OSError,ValueError,KeyError,TypeError):pass
    return sorted(x for x in dates if x<=asof)


def window_days(dates,anchor,n):
    xs=[d for d in dates if d<=anchor]
    return xs[-n:] if len(xs)>=n and xs[-1]==anchor else []


def summary(hist,dates,anchor,n,turnover=None):
    expected=window_days(dates,anchor,n)
    vals=[num(hist.get(d,{}).get('net_val')) for d in expected]
    valid=[v for v in vals if v is not None]
    complete=len(expected)==n and len(valid)==n
    net=sum(valid)/1e9 if complete else None
    den=[num((turnover or {}).get(d)) for d in expected]
    ratio=100*net/sum(den) if complete and all(x is not None and x>=0 for x in den) and sum(den)>0 else None
    return {'net':net,'coverage':len(valid),'expected':n,'complete':complete,'buy_days':sum(v>0 for v in valid) if complete else None,
            'sell_days':sum(v<0 for v in valid) if complete else None,'ratio':ratio}


def joint(a,b):
    x,y=a['net'],b['net']
    if not a['complete'] or not b['complete'] or x is None or y is None:return 'Chưa đủ dữ liệu cùng kỳ'
    if x>0 and y>0:return 'Hai nguồn mua ròng'
    if x<0 and y<0:return 'Hai nguồn bán ròng'
    if x*y<0:return 'Phân hóa'
    return 'Có nguồn ròng bằng 0'


def momentum(hist,dates,anchor):
    # Compare nonoverlapping 5-session periods; no inference from missing days.
    last=summary(hist,dates,anchor,5)
    ten=window_days(dates,anchor,10)
    if not last['complete'] or not ten:return 'Chưa đủ 10 phiên'
    prev=summary(hist,dates,ten[4],5)
    if not prev['complete']:return 'Chưa đủ 10 phiên'
    a,b=last['net'],prev['net']
    if a>0 and b>0:return 'Mua ròng tăng tốc' if a>b else 'Mua ròng chậm lại' if a<b else 'Mua ròng ổn định'
    if a<0 and b<0:return 'Giảm áp lực bán' if a>b else 'Bán ròng tăng tốc' if a<b else 'Bán ròng ổn định'
    if a>0 and b<=0:return 'Chuyển sang mua ròng'
    if a<0 and b>=0:return 'Chuyển sang bán ròng'
    return 'Ròng 5 phiên bằng 0'


def price_maps(df,codes,dates):
    """Close in thousand VND; turnover estimate in billion VND, exact same dates."""
    out={};px={}
    if not {'Mã','Ngày',PRICE,VOL}.issubset(df):return out,px
    d=df.loc[df['Mã'].isin(codes),['Mã','Ngày',PRICE,VOL]].copy()
    mapping={x:day(x) for x in d['Ngày'].dropna().drop_duplicates().tolist()}
    d['Ngày']=d['Ngày'].map(mapping);d=d[d['Ngày'].isin(dates)]
    d=d[~d.duplicated(['Mã','Ngày'],keep=False)]
    for c,dt,p,v in d.itertuples(index=False,name=None):
        p,v=num(p),num(v)
        if p is not None and p>0:
            px.setdefault(c,{})[dt]=p
            if v is not None and v>=0:out.setdefault(c,{})[dt]=p*v/1e6
    return out,px


def rank(rows,source,n,criterion):
    """Keep missing data unranked at end; buying/selling ranks require appropriate sign."""
    vals={}
    for r in rows:
        m=r[source][n];v=m['net']
        if v is not None:
            if criterion=='buy' and v>0:vals[r['code']]=v
            elif criterion=='sell' and v<0:vals[r['code']]=-v
            elif criterion=='days':vals[r['code']]=m['buy_days']
            elif criterion=='ratio' and m['ratio'] is not None:vals[r['code']]=m['ratio']
    order=sorted(rows,key=lambda r:(r['code'] not in vals,-vals.get(r['code'],0),r['code']))
    prev=None;rank_no=None
    for i,r in enumerate(order,1):
        v=vals.get(r['code'])
        if v is None:r['rank']=None;continue
        if v!=prev:rank_no=i
        r['rank']=rank_no;prev=v
    return order


def research_rows(codes,by_source,dates,anchor,turnover):
    out=[]
    for c in codes:
        row={'code':c}
        for s in SOURCES:
            hist=by_source.get(s,{}).get(c,{})
            row[s]={n:summary(hist,dates,anchor,n,turnover.get(c,{})) for n in WINDOWS}
            row[s+'_latest']=max((d for d in hist if d<=anchor),default=None)
            row[s+'_momentum']=momentum(hist,dates,anchor)
        out.append(row)
    return out


def file_audit(root,source,frame,status,codes,dates,asof):
    p=Path(root)/SOURCES[source][1];state={}
    try:state=json.loads((Path(root)/'.cloud_sync'/'synced.json').read_text(encoding='utf-8'))
    except (OSError,ValueError,TypeError):pass
    if not isinstance(state,dict):state={}
    hashes=state.get('files',{});expected=hashes.get('data/'+p.name) if isinstance(hashes,dict) else None
    digest=None
    if p.is_file():
        try:
            h=hashlib.sha256()
            with p.open('rb') as f:
                for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
            digest=h.hexdigest()
        except OSError:pass
    hist={c:h for c,h in histories(frame,asof).items() if c in set(codes)};n=len(codes)
    return {'source':SOURCES[source][0],'status':status,'asof':asof,'count':n,
            'latest':max((max(h) for h in hist.values() if h),default=None),
            'with_history':sum(bool(hist.get(c)) for c in codes),
            'same_day':sum(asof in hist.get(c,{}) for c in codes),
            'complete20':sum(summary(hist.get(c,{}),dates,asof,20)['complete'] for c in codes) if asof else 0,
            'sha256':digest,'manifest_status':('Khớp' if digest==expected else 'Không khớp') if digest and expected else 'Chưa có bằng chứng manifest',
            'manifest_utc':state.get('created_utc') if isinstance(state.get('created_utc'),str) else None}


def refresh_priority(codes,hist,dates,asof):
    # Missing history then oldest last day, then incomplete 20-day window.
    return sorted((c for c in codes if not summary(hist.get(c,{}),dates,asof,20)['complete']),
                  key=lambda c:(max(hist.get(c,{}),default=''),summary(hist.get(c,{}),dates,asof,20)['coverage'],c))
