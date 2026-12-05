"""Daily VNINDEX brief; pure calculations, no network, no inferred index weights."""
from pathlib import Path
import numpy as np
import pandas as pd
from vnindex_auto import technical_view, INDEX_CODES, C, V


def _state(v):
    if v is None:
        return 'Chưa đủ dữ liệu'
    score = v['score']
    return ('Đà tăng mạnh' if score >= 6 else 'Xu hướng tăng' if score >= 4 else
            'Nhịp hồi phục' if score >= 1 else 'Đi ngang' if score >= -1 else
            'Xu hướng giảm' if score >= -5 else 'Đà giảm mạnh')


def snapshot(index, raw, groups):
    d = index.copy().sort_values('Ngày').drop_duplicates('Ngày', keep='last').reset_index(drop=True)
    d['Ngày'] = pd.to_datetime(d['Ngày']).dt.normalize()
    close = float(d[C].iloc[-1]); day = d['Ngày'].iloc[-1]
    prior = float(d[C].iloc[-2]) if len(d) > 1 else None
    v = technical_view(d, 'D')
    prev = technical_view(d.iloc[:-1], 'D')
    year = d.loc[d['Ngày'] < pd.Timestamp(year=day.year, month=1, day=1)]
    base = float(year[C].iloc[-1]) if len(year) and year['Ngày'].iloc[-1].year == day.year-1 and year['Ngày'].iloc[-1].month == 12 else None
    result = dict(day=day, close=close, change=close-prior if prior else None,
                  pct=(close/prior-1)*100 if prior else None, ytd=(close/base-1)*100 if base else None,
                  state=_state(v), score=v['score'] if v else None, view=v, prev=prev,
                  volume=float(d[V].iloc[-1]), levels=[], sectors=[], breadth=None, liquidity=None)
    if v:
        result['levels'] = [('Hỗ trợ',v['support'],'Pivot/ATR engine'),('Kháng cự',v['resist'],'Pivot/ATR engine')]
        if v['ma'][0] is not None:
            result['levels'].append(('MA20', v['ma'][0], 'Trung bình 20 phiên'))
    if prev:
        if close < prev['support']:
            result['review'] = f'Đóng cửa dưới hỗ trợ phiên trước {prev["support"]:,.2f}; điều kiện rủi ro đã kích hoạt.'
        elif close > prev['resist']:
            result['review'] = f'Đóng cửa vượt kháng cự phiên trước {prev["resist"]:,.2f}; cần theo dõi xác nhận tiếp.'
        else:
            result['review'] = f'Chưa vượt kháng cự {prev["resist"]:,.2f} hoặc thủng hỗ trợ {prev["support"]:,.2f} của phiên trước.'
    if raw is None or raw.empty or len(d)<2:
        return result
    r = raw[['Mã','Ngày',C,V]].copy()
    r['Mã'] = r['Mã'].astype(str).str.upper().str.strip()
    r['Ngày'] = pd.to_datetime(r['Ngày'],format='mixed',dayfirst=True,errors='coerce').dt.normalize()
    r = r[~r['Mã'].isin(INDEX_CODES | {'VN30','VN100','VNMIDCAP','VNSMALLCAP','HNXINDEX','UPCOMINDEX'}) & r['Ngày'].isin(d['Ngày'].tail(21))]
    r[C] = pd.to_numeric(r[C],errors='coerce').where(lambda s: np.isfinite(s)&(s>0))
    r[V] = pd.to_numeric(r[V],errors='coerce').where(lambda s: np.isfinite(s)&(s>=0))
    r = r.drop_duplicates(['Ngày','Mã'],keep='last')
    sessions = pd.DatetimeIndex(d['Ngày'].tail(21))
    c = r.pivot(index='Ngày',columns='Mã',values=C).reindex(sessions)
    vol = r.pivot(index='Ngày',columns='Mã',values=V).reindex(sessions)
    today = c.iloc[-1].dropna(); ret = (c.iloc[-1]/c.iloc[-2]-1).dropna()*100
    if not len(today):
        return result
    up, down = int((ret>1e-8).sum()), int((ret< -1e-8).sum())
    result['breadth'] = dict(up=up,down=down,flat=len(ret)-up-down,missing=len(today)-len(ret),total=len(today))
    val = c*vol/1e6
    current = val.iloc[-1].dropna()
    # Same 21-session cohort prevents missing stocks from distorting comparison.
    common = val.columns[val.notna().all()]
    compare = None
    if len(sessions)==21 and len(common)>0:
        series=val[common].sum(axis=1)
        if series.iloc[:-1].mean()>0:
            compare=(series.iloc[-1]/series.iloc[:-1].mean()-1)*100
    if len(current):
        result['liquidity']=dict(value=float(current.sum()),count=len(current),compare=compare,cohort=len(common))
    for name, members in groups.items():
        members=set(str(x).upper() for x in members)
        perf=ret.reindex(sorted(members)).dropna()
        if perf.empty: continue
        # Median return is a separate daily descriptive metric, not a lead-score.
        med=float(perf.median())
        ordered=perf[perf>0].sort_values(ascending=False) if med>0 else perf[perf<0].sort_values()
        result['sectors'].append(dict(name=name,ret=med,n=len(perf),codes=list(ordered.head(3).items())))
    result['sectors'].sort(key=lambda x:x['ret'],reverse=True)
    return result


def supplied_contributions(path, day):
    try:
        t=pd.read_csv(path)
        t=t[pd.to_datetime(t['date'],errors='coerce').eq(pd.Timestamp(day))]
        t=t.dropna(subset=['symbol','points','source'])
        t=t[t['source'].astype(str).str.strip().ne('')]
        t['points']=pd.to_numeric(t['points'],errors='coerce')
        t=t[np.isfinite(t['points'])]
        if t['symbol'].duplicated().any(): return []
        return t.sort_values('points').to_dict('records')
    except (OSError, ValueError, KeyError): return []


def render(b, data_dir):
    import streamlit as st
    data_dir=Path(data_dir)
    contributions=supplied_contributions(data_dir/'vnindex_contribution_daily.csv',b['day'])
    def fmt(x, digits=2, signed=False):
        try:
            x=float(x)
            if np.isfinite(x): return f'{x:+,.{digits}f}' if signed else f'{x:,.{digits}f}'
        except (TypeError,ValueError): pass
        return '—'
    with st.container(border=True):
        st.markdown(f'**NHẬN ĐỊNH PHIÊN {b["day"]:%d/%m/%Y} · {b["state"].upper()}**')
        br=b['breadth']; liq=b['liquidity']; v=b['view']
        change=b['pct']; direction='tăng' if change is not None and change>0 else 'giảm' if change is not None and change<0 else 'không đổi'
        summary=(f'Chỉ số {direction} {fmt(abs(change))}%. ' if change is not None else 'Chưa đủ dữ liệu so sánh phiên trước. ') + f'Xu hướng chính: {b["state"].lower()}.'
        if br and br['up']+br['down']+br['flat']:
            summary+=' Rổ theo dõi nghiêng về '+('sắc xanh.' if br['up']>br['down'] else 'sắc đỏ.' if br['up']<br['down'] else 'cân bằng.')
        if liq and liq['compare'] is not None: summary+=f' GTGD ước tính trên rổ cố định {fmt(liq["compare"],signed=True)}% so với TB20.'
        st.write(summary)
        a,c,e=st.columns(3)
        a.metric('VNINDEX',fmt(b['close']),f'{fmt(b["change"],signed=True)} điểm ({fmt(change,signed=True)}%)' if change is not None else None)
        if fmt(b['ytd'])!='—': a.caption(f'Từ đầu năm (YTD): {fmt(b["ytd"],signed=True)}%')
        c.metric('GTGD ước tính · rổ',f'{fmt(liq["value"],0)} tỷ' if liq else '—')
        c.caption(f'KL chỉ số: {fmt(b["volume"]/1e6,1)} triệu CP' + (f' · TB20: {fmt(liq["compare"],signed=True)}% ({liq["cohort"]} mã cố định)' if liq and liq['compare'] is not None else ''))
        e.metric('Tăng / Giảm / Đứng giá',f'{br["up"]} / {br["down"]} / {br["flat"]}' if br else '—')
        if br: e.caption(f'Rổ app: {br["total"]} mã có giá; {br["missing"]} thiếu giá phiên trước. Không phải toàn HOSE.')
        left,right=st.columns(2)
        with left:
            st.markdown('**KỊCH BẢN VÀ CÁC MỐC**')
            for label,price,origin in b['levels']:
                st.write(f'{label}: **{fmt(price,0)}** · {fmt((price/b["close"]-1)*100,signed=True)}% · {origin}')
            if v: st.caption(f'Tích cực nếu vượt {fmt(v["resist"],0)} và được xác nhận; tiêu cực nếu đóng cửa dưới {fmt(v["support"],0)}; còn lại tiếp tục quan sát.')
            if b.get('review'): st.caption('Đối chiếu mốc kỹ thuật tái tính từ phiên trước: '+b['review'])
        with right:
            st.markdown('**NHÓM NGÀNH · SỨC MẠNH GIÁ**')
            sectors=b['sectors']; pos=[x for x in sectors if x['ret']>0]; neg=[x for x in sectors if x['ret']<0]
            if sectors: st.caption(f'{len(pos)}/{len(sectors)} nhóm có lợi suất trung vị dương. Nhóm có thể trùng mã; không phải điểm đóng góp.')
            else: st.caption('Chưa có dữ liệu đồng ngày.')
            for x in pos[:3]+neg[::-1][:3]:
                st.write(f'{x["name"]}: **{fmt(x["ret"],signed=True)}%** ({x["n"]} mã có dữ liệu) · '+', '.join(f'{k} {fmt(p,1,True)}%' for k,p in x['codes']))
            st.markdown('**ĐÓNG GÓP ĐIỂM VNINDEX**')
            if contributions:
                for row in [x for x in contributions if x['points']<0][:3]+[x for x in contributions[::-1] if x['points']>0][:3]:
                    st.write(f'{row["symbol"]}: {fmt(row["points"],signed=True)} điểm')
                st.caption('Nguồn: '+', '.join(sorted(set(str(x['source']) for x in contributions))))
            else: st.caption('Chưa có dữ liệu trọng số/đóng góp điểm xác minh theo phiên; không suy diễn từ giá.')
        st.markdown('**QUAN ĐIỂM HỆ THỐNG**')
        if v and v['state']=='giảm': st.write('Ưu tiên kiểm soát rủi ro; chờ xác nhận cải thiện xu hướng trước khi xem xét mở vị thế mới.')
        elif v and v['state']=='tăng': st.write('Theo dõi điểm mua có xác nhận; không mua đuổi. Kiểm tra độ rộng và thanh khoản.')
        else: st.write('Quan sát, chờ xác nhận xu hướng và thanh khoản trước khi thay đổi tỷ trọng.')
        st.caption('Tổng hợp EOD khung ngày, độc lập với khung biểu đồ bên dưới. Ngưỡng xu hướng theo điểm engine hiện tại, chưa được kiểm định dự báo.')
