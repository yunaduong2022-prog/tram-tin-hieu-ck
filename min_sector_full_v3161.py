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
        elif pd.isna(r.get('Động lượng RS')): msg='Chưa đủ lịch sử luân chuyển'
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
    day=pd.Timestamp(day); y=pd.to_numeric(d.year_report,errors='coerce'); q=pd.to_numeric(d.quarter_report,errors='coerce'); d=d[y.between(1900,2200)&y.mod(1).eq(0)&q.isin([1,2,3,4])].copy()
    d['period']=pd.PeriodIndex(d.year_report.astype(int).astype(str)+'Q'+d.quarter_report.astype(int).astype(str),freq='Q'); end=day.to_period('Q')-1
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



def financial_history(root,members,day):
    """Quarter and TTM totals on comparable cohorts; known publication dates only."""
    cols=['Quý','Doanh thu (tỷ)','LNST mẹ (tỷ)','DT YoY (%)','LNST YoY (%)','Số mã so sánh','Rổ','DT TTM (tỷ)','LNST mẹ TTM (tỷ)','Số mã TTM']
    from stock_financial_history_v3063 import source_rows
    end=pd.Timestamp(day).to_period('Q')-1
    members=sorted(set(members)); records=[]
    for ticker in members:
        for x in source_rows(ticker,Path(root),'quarterly.csv',pd.Timestamp(day).date()):
            records.append(dict(ticker=ticker,period=pd.Period(x['period'].replace('-',''),freq='Q'),rev=x['revenue_vnd'],profit=x['parent_profit_vnd']))
    if not records: return pd.DataFrame(columns=cols)
    d=pd.DataFrame(records); d[['rev','profit']]=d[['rev','profit']].apply(pd.to_numeric,errors='coerce'); d=d.replace([np.inf,-np.inf],np.nan)
    def at(q): return d[d.period==q].set_index('ticker')[['rev','profit']]
    def enough(n): return n>=3 and n/len(members)>=.6
    out=[]
    for q in pd.period_range(end-7,end,freq='Q'):
        now=at(q); prior=at(q-4); paired=now.join(prior,lsuffix='_now',rsuffix='_old',how='inner').dropna(); n=len(paired)
        row={'Quý':str(q),'Số mã so sánh':n,'Rổ':len(members)}
        for label,field,yoy in [('Doanh thu (tỷ)','rev','DT YoY (%)'),('LNST mẹ (tỷ)','profit','LNST YoY (%)')]:
            a=paired[field+'_now'].sum(); b=paired[field+'_old'].sum(); row[label]=a/1e9 if enough(n) else np.nan; row[yoy]=100*(a/b-1) if enough(n) and b>0 else np.nan
        four=pd.concat([at(q-i) for i in range(4)],axis=1,keys=range(4)).dropna(); k=len(four);row['Số mã TTM']=k
        for label,field in [('DT TTM (tỷ)','rev'),('LNST mẹ TTM (tỷ)','profit')]: row[label]=sum(four[i][field].sum() for i in range(4))/1e9 if enough(k) else np.nan
        out.append(row)
    return pd.DataFrame(out,columns=cols)


def macro_context(path,sector,day):
    """Existing local macro evidence, explicit observation period and source; not forecast."""
    try: d=pd.read_csv(path)
    except (OSError,ValueError):return pd.DataFrame()
    required={'id','label','period','asof','value','unit','source','source_url'}
    if not required.issubset(d):return pd.DataFrame()
    ids=['GDP_Q','CPI_OCT_YOY','CREDIT_YTD','INTERBANK_ON']
    if any(k in sector.casefold() for k in ['xây dựng','thép','vật liệu','hạ tầng','đá']): ids+=['PUBLIC_INV_10M','IIP_10M']
    if any(k in sector.casefold() for k in ['cảng','dệt','may','thủy sản','khu công nghiệp','vận tải']): ids+=['TRADE_BALANCE_10M','USDVND_CENTRAL']
    d['asof']=pd.to_datetime(d["asof"],errors='coerce');d=d[d.id.isin(ids)&d["asof"].le(pd.Timestamp(day))&d.source.notna()&d.source_url.notna()].sort_values('asof').drop_duplicates('id',keep='last')
    return d[['label','period','value','unit','source','source_url']].rename(columns={'label':'Chỉ tiêu','period':'Kỳ','value':'Giá trị','unit':'Đơn vị','source':'Nguồn','source_url':'Liên kết'})


def flow_period(root,dates,groups):
    dates=list(dates)
    if not dates:return pd.DataFrame()
    frames=[]
    for dt in dates:
        f=flow_snapshot(root,dt,groups); f['Phiên']=pd.Timestamp(dt); frames.append(f)
    d=pd.concat(frames,ignore_index=True); rows=[]
    for (sector,source),g in d.groupby(['Ngành','Nguồn']):
        observed=g['Ròng quan sát (tỷ)'].notna(); n=int(observed.sum())
        rows.append({'Ngành':sector,'Nguồn':source,'Ròng quan sát (tỷ)':g['Ròng quan sát (tỷ)'].sum(min_count=1),'Phiên có dòng':n,'Số phiên':len(dates),'Mã-phiên có dòng':int(g['Số mã có dòng'].sum()),'Mã-phiên trong rổ':int(g['Rổ'].sum()),'Chất lượng':'Đã đối chiếu nguồn; độ phủ như cột bên' if g['Chất lượng'].eq('Đã đối chiếu tổng nguồn').all() else 'Chưa đối chiếu đủ nguồn/kỳ'})
    return pd.DataFrame(rows)


def valuation_series(path,members,day,years):
    try:d=pd.read_csv(path)
    except (OSError,ValueError):return pd.DataFrame()
    cols={'ticker','year_report','quarter_report','period_date','pe_vietcap','pb_vietcap'}
    if not cols.issubset(d):return pd.DataFrame()
    end=pd.Timestamp(day).to_period('Q')-1; y=pd.to_numeric(d.year_report,errors='coerce');q=pd.to_numeric(d.quarter_report,errors='coerce'); stamp=pd.to_datetime(d.period_date,errors='coerce')
    d=d[y.between(1900,2200)&y.mod(1).eq(0)&q.isin([1,2,3,4])&(stamp.le(pd.Timestamp(day))|d.period_date.isna())&d.ticker.isin(members)].copy()
    d['period']=pd.PeriodIndex(d.year_report.astype(int).astype(str)+'Q'+d.quarter_report.astype(int).astype(str),freq='Q');d=d[d.period.between(end-years*4+1,end)].drop_duplicates(['ticker','period'],keep=False)
    rows=[]
    for period in pd.period_range(end-years*4+1,end,freq='Q'):
        g=d[d.period==period];row={'Quý':str(period)}
        for col,label in [('pe_vietcap','P/E'),('pb_vietcap','P/B')]:
            v=pd.to_numeric(g[col],errors='coerce');v=v[np.isfinite(v)&v.gt(0)];n=len(v);row[label]=v.median() if n>=3 and n/len(set(members))>=.6 else np.nan;row['Số mã '+label]=n
        rows.append(row)
    return pd.DataFrame(rows)
