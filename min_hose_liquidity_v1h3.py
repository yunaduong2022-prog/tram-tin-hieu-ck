"""Single same-session HOSE turnover reader. No cross-scope subtraction.
Only verified archives; public backfill is an explicit CLI, not a page side effect.
"""
from pathlib import Path
from datetime import date
import math
import json

ROOT=Path(__file__).resolve().parent
SSI='SSI DailyIndex'
CAFE='CafeF PriceHistory / VNINDEX'
NQS='Người Quan Sát · thống kê VN-Index'
NQS_URL='https://dulieu.nguoiquansat.vn/du-lieu-giao-dich/thong-ke-gia/VN-Index'


def parts(row, source, close):
    try:
        if not isinstance(row,dict) or not row or close is None or not math.isfinite(float(close)) or float(close)<=0:return None
    except (TypeError,ValueError):return None
    m,z=row.get('matched_value'),row.get('deal_value')
    if type(m) is not int or m<=0:return None
    partial=source==CAFE and 'deal_value' not in row
    if not partial and (type(z) is not int or z<0):return None
    total=None if partial else m+z
    if source==SSI:
        if row.get('scope')!='SSI_DAILY_INDEX' or type(row.get('total_value')) is not int or row['total_value']!=total:return None
    elif source in (CAFE,NQS):
        try:
            p=float(row['close']);v=row['volume']
            if not math.isfinite(p) or abs(p-float(close))>.02 or type(v) is not int or v<=0 or m<10**9 or not 1000<=m/v<=1_000_000:return None
        except (KeyError,TypeError,ValueError):return None
        if not partial and 'total_value' in row and row['total_value']!=total:return None
        if source==NQS and (row.get('scope')!='VNINDEX' or row.get('source_url')!=NQS_URL or row.get('total_value')!=total):return None
    else:return None
    return dict(matched=m/1e9,deal=None if partial else z/1e9,total=None if partial else total/1e9,deal_share=None if partial else 100*z/total,matched_source=source)


def one(data,day,close,ssi=None,source=None):
    from ssi_market_breadth import load_breadth
    from hose_public_v3310 import load
    data=Path(data);day=str(day)[:10];ssi=ssi or load_breadth
    # SSI archive was validated against the canonical close at collection time.
    a=parts(ssi(data,day),SSI,close)
    # Public archive path is relative to data's parent (standard repository layout).
    b=parts(load(data.parent,'index',day),CAFE,close) if data.name=='data' else None
    try:
        record=json.loads((data/'min_hose_liquidity_v1h3'/(day+'.json')).read_text(encoding='utf-8-sig'))
        c=parts(record,NQS,close) if record.get('schema')==1 and record.get('date')==day and record.get('market')=='HOSE' and record.get('source')==NQS else None
    except (OSError,ValueError,TypeError,AttributeError):c=None
    if source:return {SSI:a,CAFE:b,NQS:c}.get(source)
    return a or (b if b and b['deal'] is not None else None) or c or b


def series(canonical,asof,data=ROOT/'data',ssi=None):
    import pandas as pd
    day=pd.Timestamp(asof).normalize(); empty=dict(matched=None,deal=None,total=None,deal_share=None,matched_pct=None,matched_prev_pct=None,matched_source=None,matched_coverage=0)
    if canonical.empty or day not in canonical.index or pd.isna(canonical.loc[day]):return empty
    dates=canonical.loc[:day].index[-21:];current=one(data,day.strftime('%Y-%m-%d'),canonical.loc[day],ssi=ssi)
    if not current:return empty
    src=current['matched_source']; rows=[one(data,d.strftime('%Y-%m-%d'),canonical.loc[d],ssi=ssi,source=src) if pd.notna(canonical.loc[d]) else None for d in dates]
    vals=[r['matched'] if r else None for r in rows]
    return {**empty,**current,'matched_coverage':sum(v is not None for v in vals),'matched_prev_pct':100*(vals[-1]/vals[-2]-1) if len(vals)>1 and vals[-2] else None,'matched_pct':100*(vals[-1]/(sum(vals[:-1])/20)-1) if len(vals)==21 and all(v is not None for v in vals) else None}


def facts_for(session,close,data=ROOT/'data'):
    from morning_note_v1 import fmt,load_index_frame
    import pandas as pd
    # Same canonical index store as Morning Note. No estimate from stock price x volume.
    if one(data,session,close) is None:return []
    f=load_index_frame(None,root=data)
    if not isinstance(f,pd.DataFrame) or not {'Mã','Ngày','Giá đóng cửa'}<=set(f.columns):return []
    x=f[f['Mã'].eq('VNINDEX')].copy(); x['Ngày']=pd.to_datetime(x['Ngày'],errors='coerce').dt.normalize()
    x=x.dropna(subset=['Ngày','Giá đóng cửa']);x=x[x['Ngày']<=pd.Timestamp(session)]
    # Reject conflicting values instead of silently picking one.
    s=x.groupby('Ngày')['Giá đóng cửa'].agg(lambda a:float(a.iloc[0]) if a.nunique()==1 else float('nan')).sort_index()
    day=pd.Timestamp(session)
    if day in s.index and (pd.isna(s.loc[day]) or close is not None and abs(s.loc[day]-close)>.02):return []
    if day not in s.index and close is not None:s.loc[day]=close;s=s.sort_index()
    r=series(s,day,data)
    if r['matched'] is None or r['deal'] is None:return []
    src=r['matched_source']; out=[('GT giao dịch HOSE',fmt(r['total'],1)+' tỷ',src),('GT khớp lệnh HOSE',fmt(r['matched'],1)+' tỷ',src),('GT thỏa thuận HOSE',fmt(r['deal'],1)+' tỷ',src),('Tỷ trọng thỏa thuận',fmt(r['deal_share'],1)+'%',src)]
    for k,label in [('matched_prev_pct','Khớp lệnh so phiên trước'),('matched_pct','Khớp lệnh so TB20')]:
        if r[k] is not None:out.append((label,('+' if r[k]>0 else '')+fmt(r[k],1)+'%',src))
    return out


def render_panel(st,canonical,asof,data=ROOT/'data',compact=False):
    from morning_note_v1 import fmt,pct
    r=series(canonical,asof,data)
    if r['matched'] is None:
        st.caption('HOSE · Chưa xác minh riêng giá trị khớp lệnh và thỏa thuận cùng phiên.');return
    st.markdown('**Cơ cấu thanh khoản HOSE**')
    cols=st.columns(3)
    for c,label,k in zip(cols,['Tổng GTGD','Khớp lệnh','Thỏa thuận'],['total','matched','deal']):c.metric(label,fmt(r[k],1)+' tỷ' if r[k] is not None else '—')
    if r['deal'] is None:st.caption('Chỉ xác minh được khớp lệnh; chưa đủ dữ liệu cơ cấu.')
    st.caption(f"Thỏa thuận: {fmt(r['deal_share'],1)+'%' if r['deal_share'] is not None else '—'} tổng GTGD · Khớp lệnh so phiên trước: {pct(r['matched_prev_pct'])} · So TB20: {pct(r['matched_pct'])} · {r['matched_source']}")


def render_page(st,frame,asof):
    from investor_dashboard_v3303 import canonical_index
    from morning_note_v1 import market,fmt
    import pandas as pd
    st.header('Thanh khoản & độ rộng HOSE')
    canonical=canonical_index(frame,asof)
    if canonical.empty:
        st.info('Chưa có chuỗi VN-Index hợp lệ.');return
    dates=[d.date() for d in canonical.index if pd.notna(canonical.loc[d])]
    if not dates:
        st.info('Chưa có phiên hợp lệ.');return
    day=st.selectbox('Phiên giao dịch',list(reversed(dates[-252:])),format_func=lambda d:d.strftime('%d/%m/%Y'),key='min_h3_liquidity_day')
    render_panel(st,canonical,day)
    facts=market(day,float(canonical.loc[pd.Timestamp(day)])); f={k:v for k,v,_ in facts}
    if not f.get('GT khớp lệnh HOSE') and f.get('GT giao dịch HOSE'):
        st.caption('Tổng GTGD (nguồn riêng, chưa tách được phương thức): '+f['GT giao dịch HOSE'])
    for key in ('Độ rộng HOSE','Trần/sàn HOSE','Khối ngoại HOSE','Tự doanh HOSE'):
        if key in f:st.write(f'**{key}:** {f[key]}')
    with st.expander('Nguồn và phạm vi dữ liệu'):
        for k,v,src in facts:st.text(f'{k}: {v} · {src}')
    st.caption('Không ghép phạm vi toàn thị trường với HOSE. Từ phiên 28/12/2026, thay đổi danh mục niêm yết có thể ảnh hưởng so sánh thanh khoản và độ rộng.')


def main():
    import argparse
    from hose_public_v3310 import history_result,save
    from morning_note_v1 import load_index_frame
    import pandas as pd
    p=argparse.ArgumentParser();p.add_argument('--day',required=True,type=date.fromisoformat);p.add_argument('--out',type=Path);p.add_argument('--local-only',action='store_true');a=p.parse_args()
    x=load_index_frame(None);x=x[x['Mã'].eq('VNINDEX')].copy();x['Ngày']=pd.to_datetime(x['Ngày']).dt.date
    x=x[x['Ngày']<=a.day];closes={str(d):float(g.iloc[0]['Giá đóng cửa']) for d,g in x.groupby('Ngày') if g['Giá đóng cửa'].nunique()==1};closes=dict(list(sorted(closes.items()))[-21:])
    if str(a.day) not in closes:raise SystemExit('Missing canonical VNINDEX session; no backfill.')
    keys=list(closes);start=date.fromisoformat(keys[0]);rows={};error=None
    try:
        rows={} if a.local_only else history_result({'Symbol':'VNINDEX','StartDate':start.strftime('%m/%d/%Y'),'EndDate':a.day.strftime('%m/%d/%Y'),'PageIndex':1,'PageSize':100},closes,str(a.day))
        for row in rows.values():
            if parts(row,CAFE,row['close']):save(ROOT,'index',row)
    except Exception as exc:error=type(exc).__name__
    s=pd.Series(list(closes.values()),index=pd.to_datetime(keys));r=series(s,a.day)
    result={'session':str(a.day),'fetched':len(rows),'error':error,'liquidity':r}
    if a.out:a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))

if __name__=='__main__':main()
