"""Sector-only research workspace. Exact EOD endpoints, no forward fill.
Period turnover is matched close × volume proxy, not net buying.
"""
import numpy as np
import pandas as pd

PERIOD_LABELS={1:'Phiên (1p)',5:'Tuần (5p)',20:'Tháng (20p)',60:'Quý (60p)'}
# Editorial research candidates; not a verified official industry classification.
ADDITIONS={'Công nghệ':['CMG','ELC','ITD'],'Bảo hiểm':['BMI','BIC','MIG','PVI','PTI'],
           'Nhựa':['BMP','AAA'],'Đường':['LSS','SLS','KTS'],'Thịt & chăn nuôi':['DBC'],
           'May mặc':['TCM','TNG','MSH','STK'],'Đá xây dựng':['DHA','VLB','KSB','NNC'],
           'Xi măng':['HT1','BCC','BTS']}

def research_groups(groups, raw, directory):
    """Keep existing research baskets, add locally identifiable candidates only.
    Broad materials/mining remain overlapping themes; no cross-basket total.
    """
    result={k:list(dict.fromkeys(v)) for k,v in groups.items()}
    known=set(directory['symbol'].astype(str).str.upper()) if 'symbol' in directory else set()
    priced=set(raw['Mã'].astype(str).str.upper())
    for name,codes in ADDITIONS.items():
        valid=[c for c in codes if c in known and c in priced]
        if valid: result[name]=list(dict.fromkeys(result.get(name,[])+valid))
    return result


def price_panels(raw,day):
    x=raw[['Mã','Ngày','Giá đóng cửa','Khối lượng khớp lệnh']].copy()
    x['Ngày']=pd.to_datetime(x['Ngày'],dayfirst=True,errors='coerce').dt.normalize()
    x['Mã']=x['Mã'].astype(str).str.strip().str.upper()
    x=x[x['Ngày'].le(pd.Timestamp(day))].drop_duplicates(['Ngày','Mã'],keep=False)
    dates=pd.DatetimeIndex(sorted(x['Ngày'].unique()))[-121:]
    x=x[x['Ngày'].isin(dates)]
    def pivot(col):
        x[col]=pd.to_numeric(x[col],errors='coerce'); return x.pivot(index='Ngày',columns='Mã',values=col).reindex(dates)
    p=pivot('Giá đóng cửa'); v=pivot('Khối lượng khớp lệnh').reindex_like(p)
    return p.where(np.isfinite(p)&p.gt(0)),v.where(np.isfinite(v)&v.ge(0))


def period_leaders(p,v,benchmark,groups,n):
    if n not in PERIOD_LABELS: raise ValueError('Unsupported period')
    if len(p)<=n: return pd.DataFrame(),pd.DataFrame(),np.nan
    ret=(p.iloc[-1]/p.iloc[-n-1]-1)*100
    dayret=(p.iloc[-1]/p.iloc[-2]-1)*100
    b=pd.Series(benchmark,dtype=float); b.index=pd.to_datetime(b.index).normalize(); b=b[~b.index.duplicated(keep=False)].reindex(p.index)
    br=(b.iloc[-1]/b.iloc[-n-1]-1)*100 if b.iloc[-1]>0 and b.iloc[-n-1]>0 else np.nan
    val=p*v/1e6 # VND thousands × shares / 1e6 = billion VND proxy
    now=val.iloc[-n:]; cur=now.mean().where(now.count()==n)
    old=val.iloc[-2*n:-n]; prior=old.mean().where(old.count()==n) if len(old)==n else cur*np.nan
    s=pd.DataFrame({'Giá':p.iloc[-1],'% kỳ':ret,'% phiên':dayret,'RS kỳ':ret-br,'GTGD TB (tỷ)':cur,'GTGD trước':prior})
    s['GTGD tăng (%)']=100*(cur/prior-1).where(prior.gt(0))
    rows=[]
    for name,codes in groups.items():
        total=len(set(codes)); g=s.loc[s.index.intersection(codes)]; r=g['% kỳ'].dropna(); t=g['GTGD TB (tỷ)'].dropna()
        pair=g[['GTGD TB (tỷ)','GTGD trước']].dropna(); pair=pair[pair['GTGD trước']>0]
        adequate=lambda k: total>0 and k>=2 and k/total>=.6
        perf=(r.median() if len(r)>=5 else r.mean()) if adequate(len(r)) else np.nan
        ratio=100*(pair['GTGD TB (tỷ)'].sum()/pair['GTGD trước'].sum()-1) if adequate(len(pair)) else np.nan
        rows.append({'Ngành':name,'% kỳ':perf,'RS kỳ':perf-br,'Tỷ lệ tăng (%)':100*r.gt(0).mean() if len(r) else np.nan,
                     'GTGD TB (tỷ)':t.sum() if adequate(len(t)) else np.nan,'GTGD tăng (%)':ratio,
                     'Mã đủ kỳ':len(r),'Mã đủ GTGD':len(t),'Mã so GTGD':len(pair),'Rổ':total,
                     'Mã dẫn đầu':r.idxmax() if len(r) else None,'Chất lượng':'Rổ ít mã' if total<2 else 'Thiếu độ phủ' if not adequate(len(r)) else 'Đủ hiệu suất'})
    d=pd.DataFrame(rows)
    if not d.empty:
        d=d.sort_values('% kỳ',ascending=False,na_position='last',kind='stable').reset_index(drop=True)
        d['Dẫn sóng']=(d.index<6)&d['% kỳ'].gt(0)&d['RS kỳ'].gt(0)&d['Tỷ lệ tăng (%)'].ge(50)
    return d,s,br


def comparison(p,codes,n,benchmark):
    q=p.reindex(columns=codes).iloc[-n-1:].copy()
    if len(q)!=n+1:return pd.DataFrame()
    q=q.loc[:,q.iloc[0].gt(0)&q.iloc[-1].gt(0)]
    q=q.div(q.iloc[0]).mul(100)
    b=pd.Series(benchmark,dtype=float); b.index=pd.to_datetime(b.index).normalize(); b=b[~b.index.duplicated(keep=False)].reindex(q.index)
    if b.iloc[0]>0 and b.iloc[-1]>0:q['VN-Index']=100*b/b.iloc[0]
    return q
