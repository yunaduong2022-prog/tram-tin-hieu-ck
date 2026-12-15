"""Five-tab Streamlit workspace; legacy detailed views remain available on demand."""
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import min_sector_v3160 as C
import min_sector_full_v3161 as F
from pathlib import Path
DATA=Path(__file__).resolve().parent/"data"

@st.cache_data(show_spinner=False,max_entries=2)
def _research_test(_raw,_mkt,groups,key,day):
    return F.exploratory_backtest(_raw,_mkt,groups,day)

@st.cache_data(show_spinner=False,max_entries=2)
def _trail(_raw,_mkt,groups,key,day,sector):
    dates=pd.DatetimeIndex(sorted(pd.to_datetime(_raw["Ngày"],dayfirst=True,errors="coerce").dropna().unique()))
    dates=dates[dates<=day]
    rows=[]
    for dt in dates[-16::5]:
        d,_,_=C.analytics(_raw,_mkt,{sector:groups[sector]},dt)
        if not d.empty and d.iloc[0]["Trạng thái"]!="Thiếu dữ liệu":
            rows.append({"Ngày":dt,"RS 20":d.iloc[0]["RS 20"],"Động lượng RS":d.iloc[0]["Động lượng RS"]})
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False,max_entries=2)
def _metrics(_raw,_mkt,groups,key,asof):
    return C.analytics(_raw,_mkt,groups,asof)

def _table(d, height=480):
    if d.empty: st.info('Không có dữ liệu phù hợp.'); return
    cfg={c:st.column_config.NumberColumn(format='%.2f') for c in d.select_dtypes('number').columns if c not in ('Có giá','Rổ')}
    st.dataframe(d,hide_index=True,use_container_width=True,height=min(height,40+35*len(d)),column_config=cfg)

def render(sub,raw,mkt,mkt_src,groups,key,asof,cap_map,fund_map,screener,on_open,fa_loader,legacy):
    import sector_dashboard as SD
    import sector_ranking as SR
    import stock_drivers as DR
    import nav as NAV
    groups=C.groups_for(groups)
    d,stock,day=_metrics(raw,mkt,groups,key,asof)
    st.markdown('### MIN Sector Intelligence · V3.1.6.1')
    if d.empty: st.info('Chưa có dữ liệu ngành.'); return
    st.caption(f'EOD {day:%d/%m/%Y} · Tham chiếu: {mkt_src} · Rổ watchlist bình quân đều, có thể chồng lấn; không phải chỉ số ngành chính thức. RS = chênh lệch hiệu suất (điểm %).')
    names=d['Ngành'].tolist(); ss=st.session_state
    if ss.get('min_sector_focus') not in names:
        saved=ss.get('_min_sector_focus_saved',ss.get('sector_detail'))
        ss['min_sector_focus']=saved if saved in names else names[0]
    for k,default in [('min_sector_period',20),('min_sector_cap',0)]:
        if k not in ss: ss[k]=ss.get('_'+k+'_saved',default)
    left,right=st.columns([1,4],gap='medium')
    with left:
        st.markdown('**Bộ lọc ngành**')
        sector=st.selectbox('Ngành đang xem',names,key='min_sector_focus')
        period=st.selectbox('Kỳ hiệu suất',[1,5,20,60],format_func=lambda n:f'{n} phiên',key='min_sector_period')
        cap=st.number_input('Vốn hóa tối thiểu (tỷ đồng)',min_value=0,step=1000,key='min_sector_cap')
        for k in ('min_sector_focus','min_sector_period','min_sector_cap'): ss['_'+k+'_saved']=ss[k]
        st.caption('Vốn hóa chỉ lọc bảng cổ phiếu; không đổi chỉ số ngành.')
        if st.button('Xem cổ phiếu ngành',key='min_sector_go'): NAV.goto('Ngành',C.TABS[2])
        if sub in (C.TABS[1],C.TABS[2]):
            detail=st.checkbox('Xem phân tích chi tiết bản cũ',key=f'min_sector_legacy_{C.TABS.index(sub)}')
        else: detail=False
    with right:
        focus=d[d['Ngành']==sector].iloc[0]
        if sub==C.TABS[0]:
            c=st.columns(4)
            for col,state in zip(c,('Dẫn dắt','Cải thiện','Suy yếu','Tụt hậu')):
                hits=d[d['Trạng thái']==state]; col.metric(state,len(hits)); col.caption(' · '.join(hits['Ngành'].head(2)) or '—')
            view=d[['Ngành',f'% {period}p','Điểm ngành','RS 20','Trên MA20 (%)','Trên MA50 (%)','GTGD 5/TB20','Độ phủ điểm (%)','Trạng thái']]
            chart=d.dropna(subset=[f'% {period}p']).copy()
            if not chart.empty:
                values=chart[f'% {period}p']; bound=max(float(values.abs().max()),0.01)
                fig=go.Figure(go.Treemap(labels=chart['Ngành'],parents=['']*len(chart),values=[1]*len(chart),customdata=values,marker=dict(colors=values,colorscale=[[0,'#d95b68'],[.5,'#596471'],[1,'#29a87d']],cmin=-bound,cmax=bound),texttemplate='%{label}<br>%{customdata:+.1f}%',hovertemplate='%{label}: %{customdata:+.2f}%<extra></extra>'));  fig.update_layout(height=360,margin=dict(l=5,r=5,t=10,b=5)); st.plotly_chart(fig,use_container_width=True)
                st.caption('Ô cùng diện tích; màu theo hiệu suất kỳ đã chọn, không đại diện tỷ trọng vốn hóa.')
            _table(view)
            st.caption('Điểm tương đối giữa ngành đủ dữ liệu: RS 30, GTGD 25, MA50 20, MA20 20 (chuẩn hóa tổng 95). Chưa tích hợp 5% khối ngoại/tự doanh. Ngưỡng thử nghiệm, chưa backtest. — = thiếu dữ liệu.')
        elif sub==C.TABS[1]:
            chart=d.dropna(subset=['RS 20','Động lượng RS']); chart=chart[chart['Trạng thái']!='Thiếu dữ liệu']
            if not chart.empty:
                fig=px.scatter(chart,x='RS 20',y='Động lượng RS',color='Trạng thái',hover_name='Ngành',hover_data=['Độ phủ (%)','GTGD 5/TB20'],color_discrete_map={'Dẫn dắt':'#29a87d','Cải thiện':'#549cdb','Suy yếu':'#d4a244','Tụt hậu':'#d95b68','Trung tính':'#8b95a5'})
                fig.add_hline(y=0,line_dash='dot'); fig.add_vline(x=0,line_dash='dot'); fig.update_layout(height=430,margin=dict(l=8,r=8,t=10,b=8)); st.plotly_chart(fig,use_container_width=True)
            else: st.info('Chưa đủ lịch sử/độ phủ để phân loại luân chuyển.')
            st.caption('Mô hình 4 vùng RS, không phải RRG độc quyền. Động lượng = RS20 hiện tại trừ RS20 cách 5 phiên, cùng tập mã đủ dữ liệu. GTGD là hoạt động giao dịch, không phải tiền mua ròng.')
            _table(d[['Ngành','Trạng thái','RS 20','Động lượng RS','GTGD 5/TB20','Độ phủ điểm (%)']])
            st.markdown('**Cảnh báo sớm**')
            _table(F.warnings_table(d))
            st.markdown('**Giao dịch tổ chức · HOSE · phiên gần nhất**')
            flow=F.flow_snapshot(DATA,day,groups)
            _table(flow[flow['Ngành']==sector])
            st.caption('CafeF khối ngoại / HOSE tự doanh: tổng ròng các dòng quan sát, không suy ra mã vắng mặt bằng 0; không cộng các rổ chồng lấn. Không đưa số chưa đủ vào điểm Momentum.')
            if st.checkbox('Xem quỹ đạo RS ngành đang chọn',key='min_sector_trail'):
                trail=_trail(raw,mkt,groups,key,day,sector)
                if len(trail)>1:
                    fig=px.line(trail,x='RS 20',y='Động lượng RS',markers=True,hover_data=['Ngày']); fig.add_hline(y=0,line_dash='dot'); fig.add_vline(x=0,line_dash='dot'); st.plotly_chart(fig,use_container_width=True)
                else: st.info('Chưa đủ dữ liệu quỹ đạo.')
            with st.expander('Kiểm định Sector Momentum · 5/10/20 phiên'):
                st.caption('Nghiên cứu hồi cứu rổ hiện tại (thiên lệch sống sót), giá nguồn chưa xác minh điều chỉnh, không phải lợi nhuận giao dịch. Điểm chỉ dùng dữ liệu tới ngày tín hiệu. Mẫu cách 20 phiên; không tính phí hay khả năng khớp lệnh.')
                if st.button('Chạy kiểm định',key='min_sector_backtest'):
                    bt=_research_test(raw,mkt,groups,key,day)
                    if bt.empty: st.info('Không đủ mẫu kiểm định.')
                    else:
                        cols=[f'Lợi suất {n}p (%)' for n in (5,10,20)]
                        means=bt.groupby(['Ngày tín hiệu','Nhóm'])[cols].mean().groupby('Nhóm').mean().reset_index()
                        _table(means); st.caption(f'{bt["Ngày tín hiệu"].nunique()} mốc tín hiệu; bảng chi tiết có độ phủ kết quả.'); _table(bt)
                        st.download_button('Tải CSV kiểm định',bt.to_csv(index=False).encode('utf-8-sig'),'sector_research.csv','text/csv')
            if detail:
                st.caption('Phân tích toàn thị trường theo rổ và phương pháp cũ, độc lập với bộ lọc ngành trên.')
                legacy('rotation')
        elif sub==C.TABS[2]:
            st.markdown(f'**{sector} · {focus["Có giá"]}/{focus["Rổ"]} mã có giá**')
            # Existing FA adapter, called only for selected members, same engine as screener.
            selected=screener[screener['Mã'].isin(groups[sector])].copy()
            if not selected.empty: selected=fa_loader(selected)
            t=C.stock_table(stock,groups[sector],cap_map,selected,cap,period)
            t['Trạng thái FA']=t['Trạng thái FA'].fillna('Chưa đánh giá')
            _table(t)
            st.caption('Điểm kỹ thuật dùng engine hiện có. RS ngành tính trước lọc vốn hóa. Vị trí giá tham chiếu đỉnh đóng cửa 20 phiên trước; không phải khuyến nghị mua. Không mua đuổi khi chưa xác nhận vượt đỉnh cũ.')
            codes=[c for c in t['Mã'] if c in set(screener['Mã'])]
            if codes:
                code=st.selectbox('Mã xem Stock Research',codes,key='min_sector_open_code')
                if st.button('Mở Stock Research / biểu đồ',key='min_sector_open'): on_open(code)
            if detail:
                st.caption('Bảng cũ có bộ lọc và phương pháp riêng; không chịu bộ lọc vốn hóa mới.')
                legacy('rank',sector)
        elif sub==C.TABS[3]:
            st.markdown(f'**Động lực & rủi ro · {sector}**')
            from research_sector_v3051 import TOPICS
            topics=TOPICS.get(sector.removeprefix('BĐS '))
            if topics: st.markdown('**Chỉ tiêu theo dõi:** '+topics)
            notes=DR.load_drivers(); matches=notes[notes['Phạm vi'].str.casefold()==sector.casefold()]
            if matches.empty: st.info('Chưa có luận điểm riêng cho nhóm này trong data/dong_luc_nganh.csv. Không tự suy diễn.')
            else: _table(matches[['Loại','Nội dung','Giá trị','Đơn vị','Cập nhật','Nguồn']])
            st.caption('Nội dung biên tập từ kho dữ liệu hiện có; ô nguồn/ngày trống chưa được xác minh.')
            if st.checkbox('Đối chiếu yếu tố vĩ mô và giá đầu vào',key='min_sector_macro'):
                from macro_sector_cost_bridge import render_sector_cost_bridge
                render_sector_cost_bridge(raw)
        elif sub==C.TABS[4]:
            st.markdown(f'**{sector} · Tài chính & định giá**')
            SD._render_valuation(sector,groups[sector],SD._clean(raw),cap_map,fund_map)
            # Existing quarterly / TTM tables, same selected group.
            SR._profit_section(sector,groups[sector])
            st.markdown('**Sức khỏe FA · snapshot có ngày**')
            fa=F.fundamental_snapshot(DATA/'fundamentals_history.csv',groups[sector],day)
            count=fa['Điểm FA'].count() if 'Điểm FA' in fa else 0
            st.metric('Trung vị điểm FA thành viên',f'{fa["Điểm FA"].median():.1f}' if count>=3 and count/len(groups[sector])>=.6 else '—')
            st.caption(f'{count}/{len(groups[sector])} mã có điểm; ngưỡng 3 mã và 60% độ phủ. Không phải điểm FA ngành độc lập.')
            _table(fa)
            years=st.selectbox('Lịch sử định giá quý',[3,5],index=1,key='min_sector_val_years')
            val=F.history_valuation(DATA/'financial_history_v3063/valuation.csv',groups[sector],day,years)
            if not val.empty:
                summary=val.groupby('Chỉ số')['Phân vị (%)'].agg(['median','count']).reset_index().rename(columns={'median':'Trung vị phân vị (%)','count':'Số mã'})
                summary.loc[(summary['Số mã']<3)|(summary['Số mã']/len(groups[sector])<.6),'Trung vị phân vị (%)']=float('nan')
                _table(summary); _table(val)
            else: st.info('Chưa đủ lịch sử định giá quý Vietcap (12 quý hợp lệ, gồm quý gần nhất đã kết thúc).')
            st.caption('Phân vị từng mã so với lịch sử cùng nguồn Vietcap, tổng hợp trung vị; không phải P/E ngành chính thức hoặc định giá EOD.')
            with st.expander('Đối chiếu WiData · nhập CSV tùy chọn'):
                st.caption('Xuất/join sectors, sector_price_daily và sector_ratio_daily theo sector_id và trading_date. Dữ liệu nhập độc lập với rổ MIN; chưa kết nối API trực tiếp.')
                f=st.file_uploader('CSV WiData',type=['csv'],key='min_sector_widata')
                if f is not None:
                    try:
                        w=F.read_widata_csv(f,day)
                        if w.empty: st.info('Không có dữ liệu tới ngày phân tích.')
                        else:
                            ids=w['sector_id'].unique(); sid=st.selectbox('ID ngành WiData',ids,format_func=lambda x:f'{x} · {w.loc[w.sector_id==x,"name_vi"].iloc[-1]}'); series=w[w.sector_id==sid]; st.line_chart(series.set_index('trading_date')['close']); _table(series.tail(20))
                    except (ValueError,TypeError,UnicodeError) as e: st.error(str(e))
            st.caption('So sánh lịch sử 3 năm theo dữ liệu từng mã sẵn có, chưa phải chuỗi phân vị định giá ngành WiData. Thiếu dữ liệu không đồng nghĩa 0.')
            
