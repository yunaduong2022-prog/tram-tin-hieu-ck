"""Five-tab Streamlit workspace; legacy detailed views remain available on demand."""
import pandas as pd
import numpy as np
import hashlib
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
            rows.append({"Ngày":dt,"RS 20":d.iloc[0]["RS luân chuyển"],"Động lượng RS":d.iloc[0]["Động lượng RS"]})
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False,max_entries=2)
def _metrics(_raw,_mkt,groups,key,asof):
    return C.analytics(_raw,_mkt,groups,asof)

@st.cache_data(show_spinner=False,max_entries=8)
def _benchmark(_raw,_mkt,path,asof,revision):
    return C.sector_benchmark(_raw,_mkt,path,asof)

@st.cache_data(show_spinner=False,max_entries=16)
def _finance(root,members,day,revision):
    return F.financial_history(root,members,day)


def _table(d, height=420):
    if d.empty: st.info('Không có dữ liệu phù hợp.'); return
    cfg={c:st.column_config.NumberColumn(format='%.2f') for c in d.select_dtypes('number').columns if c not in ('Có giá','Rổ')}
    st.dataframe(d.style.format({c:'{:,.2f}' for c in cfg},na_rep='—'),hide_index=True,use_container_width=True,height=min(height,40+35*len(d)),column_config={})

def render(sub,raw,mkt,mkt_src,groups,key,asof,cap_map,fund_map,screener,on_open,fa_loader,legacy):
    import sector_dashboard as SD
    import sector_ranking as SR
    import stock_drivers as DR
    import nav as NAV
    groups=C.groups_for(groups)
    path=DATA/'index_prices.csv'
    revision=(str(key),str(asof),path.stat().st_mtime_ns if path.exists() else 0)
    if raw['Mã'].astype(str).str.upper().isin(['VNINDEX','VN-INDEX']).any() or 'thử nghiệm' not in str(mkt_src):
        mkt,mkt_src=_benchmark(raw,mkt,path,asof,revision)
    key=(revision,hashlib.sha256(pd.util.hash_pandas_object(mkt,index=True).values.tobytes()).hexdigest())
    d,stock,day=_metrics(raw,mkt,groups,key,asof)
    st.markdown('### MIN Sector Intelligence · V3.1.6.2')
    if d.empty: st.info('Chưa có dữ liệu ngành.'); return
    st.caption(f'EOD {day:%d/%m/%Y} · Tham chiếu: {mkt_src} · Rổ watchlist bình quân đều, có thể chồng lấn; không phải chỉ số ngành chính thức. RS = chênh lệch hiệu suất (điểm %).')
    names=d['Ngành'].tolist(); ss=st.session_state
    if ss.get('min_sector_focus') not in names:
        saved=ss.get('_min_sector_focus_saved',ss.get('sector_detail'))
        ss['min_sector_focus']=saved if saved in names else names[0]
    for k,default in [('min_sector_period',1),('min_sector_cap',0)]:
        if k not in ss: ss[k]=ss.get('_'+k+'_saved',default)
    left,right=st.columns([1,4],gap='medium')
    with left:
        st.markdown('**Bộ lọc ngành**')
        sector=st.selectbox('Ngành đang xem',names,key='min_sector_focus')
        period=st.selectbox('Kỳ hiệu suất',[1,5,20,60],format_func=lambda n:{1:'Phiên (1p)',5:'Tuần (5p)',20:'Tháng (20p)',60:'Quý (60p)'}[n],key='min_sector_period')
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
            missing=int(d['Trạng thái'].eq('Thiếu dữ liệu').sum()); neutral=int(d['Trạng thái'].eq('Trung tính').sum())
            st.caption(f'{d["Điểm ngành"].count()}/{len(d)} nhóm có điểm · {missing} chưa phân loại · {neutral} trung tính')
            view=d[['Ngành','% 1p','% 5p','% 20p','% 60p','Điểm ngành','RS 20','Trên MA20 (%)','Trên MA50 (%)','GTGD 5/TB20','Độ phủ điểm (%)','Trạng thái']]
            chart=d.dropna(subset=[f'% {period}p']).sort_values(f'% {period}p',ascending=False).copy()
            if not chart.empty:
                values=chart[f'% {period}p']; bound=max(float(values.abs().quantile(.85)),0.01)
                fig=go.Figure(go.Treemap(labels=chart['Ngành'],parents=['']*len(chart),values=[1]*len(chart),customdata=values,marker=dict(colors=values,colorscale=[[0,'#b92f44'],[.48,'#62323d'],[.5,'#3a414c'],[.52,'#285749'],[1,'#149766']],cmin=-bound,cmax=bound),texttemplate='%{label}<br>%{customdata:+.1f}%',hovertemplate='%{label}: %{customdata:+.2f}%<extra></extra>'));  fig.update_layout(height=360,margin=dict(l=5,r=5,t=10,b=5)); st.plotly_chart(fig,use_container_width=True)
                st.caption('Ô cùng diện tích; xanh tăng, đỏ giảm; cường độ giới hạn ở phân vị 85% để dễ đọc, không đại diện vốn hóa.')
            _table(view)
            st.caption('Điểm tương đối: RS 30, GTGD 25, MA50 20, MA20 20 (chuẩn hóa tổng 95). Không đưa dòng tổ chức thiếu độ phủ vào điểm. Ngưỡng nghiên cứu, chưa kiểm định độc lập. — = thiếu dữ liệu.')
        elif sub==C.TABS[1]:
            chart=d.dropna(subset=['RS luân chuyển','Động lượng RS']); chart=chart[chart['Trạng thái']!='Thiếu dữ liệu']
            if not chart.empty:
                fig=px.scatter(chart,x='RS luân chuyển',y='Động lượng RS',color='Trạng thái',hover_name='Ngành',hover_data=['Độ phủ (%)','GTGD 5/TB20'],color_discrete_map={'Dẫn dắt':'#29a87d','Cải thiện':'#549cdb','Suy yếu':'#d4a244','Tụt hậu':'#d95b68','Trung tính':'#8b95a5'})
                fig.add_hline(y=0,line_dash='dot'); fig.add_vline(x=0,line_dash='dot'); fig.update_traces(marker=dict(size=10)); fig.update_layout(height=380,margin=dict(l=8,r=8,t=10,b=8)); st.plotly_chart(fig,use_container_width=True)
            else: st.info('Chưa đủ lịch sử/độ phủ để phân loại luân chuyển.')
            st.caption('Mô hình 4 vùng RS, không phải RRG độc quyền. Trục RS luân chuyển và động lượng dùng cùng tập mã đủ dữ liệu hai mốc; RS20 xếp hạng có thể dùng tập rộng hơn. GTGD là hoạt động giao dịch, không phải tiền mua ròng.')
            st.markdown('**Trạng thái & cảnh báo sớm**')
            warnings=F.warnings_table(d).merge(d[['Ngành','Trạng thái','Độ phủ điểm (%)']],on='Ngành',how='left')
            _table(warnings[['Ngành','Trạng thái','Cảnh báo','Điểm ngành','RS 20','Động lượng RS','GTGD 5/TB20','Trên MA20 (%)','Độ phủ điểm (%)']])
            st.markdown('**Giao dịch tổ chức · HOSE**')
            flow_n=st.radio('Kỳ giao dịch',[1,5,20],format_func=lambda n:f'{n} phiên',horizontal=True,key='min_sector_flow_period')
            sessions=pd.DatetimeIndex(sorted(pd.to_datetime(raw['Ngày'],dayfirst=True,errors='coerce').dropna().unique()));sessions=sessions[sessions<=day][-flow_n:]
            flow=F.flow_period(DATA,sessions,groups)
            for source in ('Khối ngoại','Tự doanh'):
                st.markdown('**'+source+' · xếp theo ròng quan sát**')
                _table(flow[flow['Nguồn']==source].sort_values('Ròng quan sát (tỷ)',ascending=False,na_position='last'),300)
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
            rank=st.selectbox('Xếp hạng theo',['Điểm kỹ thuật',f'RS {period}','Điểm FA','Vốn hóa (tỷ)'],key='min_sector_rank')
            t=t.sort_values(rank,ascending=False,na_position='last',kind='stable')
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
            else:
                for kind in ['Động lực','Rủi ro','Đầu vào','Đầu ra','Chỉ số theo dõi']:
                    block=matches[matches['Loại']==kind]
                    if not block.empty:
                        st.markdown('**'+kind+'**')
                        for msg in block['Nội dung'].dropna(): st.markdown('• '+str(msg))
                verified=matches[matches['Giá trị'].notna()&matches['Nguồn'].notna()&matches['Cập nhật'].notna()]
                if not verified.empty:_table(verified[['Loại','Nội dung','Giá trị','Đơn vị','Cập nhật','Nguồn']])
            st.caption('Khung phân tích biên tập, không phải kết luận cập nhật khi chưa có nguồn và ngày.')
            st.markdown('**Dữ liệu vĩ mô đã lưu · kỳ quan sát và nguồn**')
            _table(F.macro_context(DATA/'macro_vn.csv',sector,day))
            st.caption('Dữ liệu từ module Vĩ mô, không phải cập nhật realtime; không suy diễn tác động định lượng.')
            if st.checkbox('Đối chiếu yếu tố vĩ mô và giá đầu vào',key='min_sector_macro'):
                from macro_sector_cost_bridge import render_sector_cost_bridge
                render_sector_cost_bridge(raw)
        elif sub==C.TABS[4]:
            st.markdown(f'**{sector} · Tài chính & định giá**')
            st.caption('P/E và P/B nguồn fundamentals/nhập tay: snapshot tham khảo, không mặc định là định giá ngày EOD.')
            val_now=SD.valuation_frame(sector,groups[sector],SD._clean(raw),cap_map,fund_map)
            if not val_now.empty:
                _table(val_now[['Mã CP','Vốn hóa (tỷ)','Thanh khoản (CP)','P/E hiện tại','P/B hiện tại']])
            st.markdown('**Tài chính quý và TTM · Vietcap**')
            qpath=DATA/'financial_history_v3063/quarterly.csv'
            q=_finance(DATA,tuple(groups[sector]),day,qpath.stat().st_mtime_ns if qpath.exists() else 0)
            if not q.empty and q[['DT YoY (%)','LNST YoY (%)','DT TTM (tỷ)','LNST mẹ TTM (tỷ)']].notna().any().any():
                fig=px.line(q,x='Quý',y=['DT YoY (%)','LNST YoY (%)'],markers=True);fig.update_layout(height=260,legend=dict(orientation='h'));st.plotly_chart(fig,use_container_width=True,key='min_sector_quarter_chart')
                _table(q)
            else:st.info('Kho lịch sử quý chưa đủ mã có ngày công bố hợp lệ cho rổ này. Không suy diễn doanh thu/LNST.')
            st.caption('So sánh YoY cùng tập mã ở hai quý; TTM cùng tập mã đủ 4 quý. Ngưỡng 3 mã và 60% rổ; không dùng ngày công bố trống.')
            with st.expander('Dữ liệu tài chính nhập tay (nếu có)'):
                SR._profit_section(sector,groups[sector])
            st.markdown('**Sức khỏe FA · cùng nguồn với Sức mạnh cổ phiếu**')
            selected=screener[screener['Mã'].isin(groups[sector])].copy()
            if not selected.empty: selected=fa_loader(selected)
            fa=C.stock_table(stock,groups[sector],cap_map,selected,0,period)[['Mã','Điểm FA','Trạng thái FA']]
            count=fa['Điểm FA'].count()
            st.metric('Trung vị điểm FA thành viên',f'{fa["Điểm FA"].median():.1f}' if count>=3 and count/len(groups[sector])>=.6 else '—')
            st.caption(f'{count}/{len(groups[sector])} mã có điểm hiện hành; không phải điểm FA ngành độc lập.')
            _table(fa)
            with st.expander('Snapshot FA lịch sử (không so trực tiếp với FA hiện hành)'):
                _table(F.fundamental_snapshot(DATA/'fundamentals_history.csv',groups[sector],day))
            years=st.selectbox('Lịch sử định giá quý',[3,5],index=1,key='min_sector_val_years')
            path=DATA/'financial_history_v3063/valuation.csv'
            val=F.history_valuation(path,groups[sector],day,years)
            history=F.valuation_series(path,groups[sector],day,years)
            if not history.empty and history[['P/E','P/B']].notna().any().any():
                for ratio in ('P/E','P/B'):
                    if history[ratio].notna().any():
                        fig=px.line(history,x='Quý',y=ratio,markers=True);fig.update_layout(height=230);st.plotly_chart(fig,use_container_width=True,key='min_sector_val_'+ratio)
                with st.expander('Độ phủ định giá theo quý'):_table(history)
            if not val.empty:
                summary=val.groupby('Chỉ số')['Phân vị (%)'].agg(['median','count']).reset_index().rename(columns={'median':'Trung vị phân vị (%)','count':'Số mã'})
                summary.loc[(summary['Số mã']<3)|(summary['Số mã']/len(groups[sector])<.6),'Trung vị phân vị (%)']=float('nan')
                _table(summary)
                with st.expander('Phân vị từng mã'):_table(val)
            else: st.info('Chưa đủ lịch sử định giá quý Vietcap cho rổ này (12 quý hợp lệ, gồm quý gần nhất đã kết thúc).')
            st.caption('Biểu đồ là trung vị P/E, P/B dương các mã có dữ liệu từng quý, không phải chỉ số ngành chính thức; độ phủ có thể thay đổi; ngày định giá trống được coi là nhãn quý, không phải ngày công bố.')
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
            st.caption('Thiếu dữ liệu không đồng nghĩa 0. Chưa kết nối WiData API trực tiếp.')
            
