"""Sector research additions. Read-only; all history is current-universe exploratory."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import min_sector_v3160 as C


def flow_snapshot(root, day, groups):
    """Observed HOSE rows only. Absent is not zero; incomplete totals stay flagged."""
    root=Path(root); date=pd.Timestamp(day).strftime('%Y-%m-%d'); rows=[]
    for label,folder in [('Khối ngoại','cafef_market_daily'),('Tự doanh','hose_proprietary_daily')]:
        try:
            doc=json.loads((root/folder/(date+'.json')).read_text(encoding='utf-8-sig'))
            if doc.get('date')!=date or doc.get('market')!='HOSE': raise ValueError('date/market')
            obj=doc.get('foreign',{}) if label=='Khối ngoại' else doc
            valid=obj.get('detail_valid') is True; reconciled=obj.get('detail_reconciled') is True
            seen={}; duplicates=set()
            if valid:
                for x in obj.get('detail_rows',[]):
                    code=str(x.get('symbol','')).strip().upper(); b=C._number(x.get('buy')); s=C._number(x.get('sell')); n=C._number(x.get('net'))
                    if not code or not all(np.isfinite(z) for z in (b,s,n)) or min(b,s)<0 or abs(b-s-n)>1000: continue
                    if code in seen: duplicates.add(code)
                    seen[code]=n
            for code in duplicates: seen.pop(code,None)
            status='Đã đối chiếu tổng nguồn' if valid and reconciled and not duplicates else 'Chi tiết chưa đối chiếu đủ' if valid else 'Chi tiết không hợp lệ'
        except (OSError,ValueError,TypeError,AttributeError): seen={}; status='Thiếu dữ liệu'; obj={}
        for sector,members in groups.items():
            values=[seen[s] for s in set(members) if s in seen]
            rows.append({'Ngành':sector,'Nguồn':label,'Ròng quan sát (tỷ)':sum(values)/1e9 if values else np.nan,'Số mã có dòng':len(values),'Rổ':len(set(members)),'Chất lượng':status})
    return pd.DataFrame(rows)


def warnings_table(d):
    x=d.copy(); messages=[]
    for _,r in x.iterrows():
        if pd.isna(r.get('Điểm ngành')): msg='Thiếu dữ liệu'
        elif r['% 5p']<0 and r['GTGD 5/TB20']>1.2 and r['Trên MA20 (%)']<50: msg='Áp lực bán tăng'
        elif r['RS 20']>0 and r['Động lượng RS']<0: msg='Suy yếu tương đối'
        elif r['RS 20']<0 and r['Động lượng RS']>0 and r['GTGD 5/TB20']>1.1 and r['% 5p']>0: msg='Cải thiện, giao dịch tăng'
        elif r['Trạng thái']=='Dẫn dắt' and r['Trên MA20 (%)']>=60 and r['% 5p']>0: msg='Dẫn dắt có lan tỏa'
        else: msg='Theo dõi'
        messages.append(msg)
    x['Cảnh báo']=messages
    return x[['Ngành','Cảnh báo','Điểm ngành','RS 20','Động lượng RS','GTGD 5/TB20','Trên MA20 (%)']]


def history_valuation(path,members,day,years=5):
    """Same provider Vietcap; per-stock historical percentiles, not official sector P/E."""
    try: d=pd.read_csv(path)
    except (OSError,ValueError): return pd.DataFrame()
    if not {'ticker','year_report','quarter_report','pe_vietcap','pb_vietcap'}.issubset(d): return pd.DataFrame()
    day=pd.Timestamp(day); y=pd.to_numeric(d.year_report,errors='coerce'); q=pd.to_numeric(d.quarter_report,errors='coerce'); d=d[y.notna()&q.isin([1,2,3,4])].copy()
    d['period']=pd.PeriodIndex(year=d.year_report.astype(int),quarter=d.quarter_report.astype(int),freq='Q'); end=day.to_period('Q')-1
    d=d[d.ticker.isin(members)&d.period.between(end-years*4+1,end)].drop_duplicates(['ticker','period'],keep=False)
    rows=[]
    for ticker,g in d.groupby('ticker'):
        for field,label in [('pe_vietcap','P/E'),('pb_vietcap','P/B')]:
            s=pd.to_numeric(g.set_index('period')[field],errors='coerce').sort_index(); s=s.where(np.isfinite(s)&s.gt(0)).dropna()
            if len(s)<12 or s.index[-1]!=end: continue
            current=s.iloc[-1]; hist=s.iloc[:-1]
            rows.append({'Mã':ticker,'Chỉ số':label,'Kỳ cuối':str(end),'Giá trị kỳ cuối':current,'Trung vị lịch sử':hist.median(),'Phân vị (%)':100*((hist<current).sum()+.5*(hist==current).sum())/len(hist),'Số quý so sánh':len(hist)})
    return pd.DataFrame(rows)


def fundamental_snapshot(path,members,day):
    """Latest dated FA snapshot, not backfilled. Median existing stock FA, separate from momentum."""
    try: d=pd.read_csv(path)
    except (OSError,ValueError): return pd.DataFrame()
    if not {'Ngày chụp','Mã','Điểm FA','ROE','P/E','P/B'}.issubset(d): return pd.DataFrame()
    d['Ngày chụp']=pd.to_datetime(d['Ngày chụp'],errors='coerce'); d=d[d['Ngày chụp'].le(pd.Timestamp(day))]
    if d.empty:return d
    d=d[d['Ngày chụp'].eq(d['Ngày chụp'].max())&d['Mã'].isin(members)].drop_duplicates('Mã',keep=False)
    for c in ('Điểm FA','ROE','P/E','P/B'): d[c]=pd.to_numeric(d[c],errors='coerce').where(lambda x:np.isfinite(x))
    d['Điểm FA']=d['Điểm FA'].where(d['Điểm FA'].between(0,100))
    return d[['Mã','Ngày chụp','ROE','P/E','P/B','Điểm FA']]


def read_widata_csv(file,day):
    """Optional user export of joined sectors + sector_price_daily/sector_ratio_daily.
    No credentials or HTTP. Reject duplicates, future dates and invalid ratios.
    """
    d=pd.read_csv(file); required={'sector_id','name_vi','trading_date','close','pe','pb'}
    if not required.issubset(d): raise ValueError('Cần các cột: '+', '.join(sorted(required)))
    d=d[list(sorted(required))].copy(); d.trading_date=pd.to_datetime(d.trading_date,format='%Y-%m-%d',errors='coerce')
    if d.trading_date.isna().any() or d.sector_id.isna().any() or d.name_vi.isna().any() or d.duplicated(['sector_id','trading_date']).any(): raise ValueError('Ngày/ID thiếu hoặc dòng trùng')
    for c in ('close','pe','pb'):
        d[c]=pd.to_numeric(d[c],errors='coerce'); d[c]=d[c].where(np.isfinite(d[c])&d[c].gt(0))
    return d[d.trading_date.le(pd.Timestamp(day))].sort_values(['sector_id','trading_date'])


def exploratory_backtest(raw,mkt,groups,day,lookback=130):
    """Nonoverlapping 20-session forward windows; current membership, not point-in-time.
    Signal computed only on <= signal session, forward equal-weight endpoint return.
    Same eligibility for top and comparison; no transaction or trading simulation.
    """
    day=pd.Timestamp(day); d=raw[['Mã','Ngày','Giá đóng cửa','Khối lượng khớp lệnh']].copy(); d['Ngày']=pd.to_datetime(d['Ngày'],dayfirst=True,errors='coerce').dt.normalize(); d=d[d['Ngày'].le(day)]
    dates=pd.DatetimeIndex(sorted(d['Ngày'].dropna().unique()))[-(lookback+66):]; d=d[d['Ngày'].isin(dates)]
    p=d.drop_duplicates(['Ngày','Mã'],keep='last').pivot(index='Ngày',columns='Mã',values='Giá đóng cửa').reindex(dates); p=p.apply(pd.to_numeric,errors='coerce').where(lambda x:np.isfinite(x)&x.gt(0)); rows=[]
    for i in range(65,len(dates)-20,20):
        signal=dates[i]; metrics,_,_=C.analytics(d[d['Ngày'].between(dates[i-65],signal)],mkt,groups,signal); eligible=metrics.dropna(subset=['Điểm ngành']) if 'Điểm ngành' in metrics else pd.DataFrame()
        if len(eligible)<4: continue
        top=set(eligible.head(max(1,len(eligible)//4))['Ngành'])
        for _,r in eligible.iterrows():
            members=list(set(groups[r['Ngành']]).intersection(p.columns)); row={'Ngày tín hiệu':signal,'Ngành':r['Ngành'],'Nhóm':'Top 25%' if r['Ngành'] in top else 'Còn lại','Điểm ngành':r['Điểm ngành']}
            for n in (5,10,20):
                a=p.loc[signal,members]; b=p.loc[dates[i+n],members]; cohort=a.notna(); ret=(b/a-1)[cohort]; count=int(ret.count()); base=int(cohort.sum()); row[f'Độ phủ {n}p (%)']=100*count/base if base else np.nan; row[f'Lợi suất {n}p (%)']=100*ret.mean() if base and count>=3 and count/base>=.8 else np.nan
            rows.append(row)
    return pd.DataFrame(rows)
