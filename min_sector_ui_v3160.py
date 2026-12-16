"""Six-tab Streamlit workspace; legacy detailed views remain available on demand."""
import pandas as pd
import numpy as np
import hashlib
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import min_sector_v3160 as C
import min_sector_full_v3161 as F
import min_sector_leaders_v3163 as L
from pathlib import Path
DATA=Path(__file__).resolve().parent/"data"

@st.cache_data(show_spinner=False,max_entries=2)
def _research_test(_raw,_mkt,groups,key,day):
    return F.exploratory_backtest(_raw,_mkt,groups,day)

@st.cache_data(show_spinner=False,max_entries=2)
def _trail(_raw,_mkt,groups,key,day,sector,window):
    dates=pd.DatetimeIndex(sorted(pd.to_datetime(_raw["Ngày"],dayfirst=True,errors="coerce").dropna().unique()))
    dates=dates[dates<=day]
    rows=[]
    raw_dates=pd.to_datetime(_raw['Ngày'],dayfirst=True,errors='coerce').dt.normalize()
    recent=_raw.loc[raw_dates.isin(dates[-(66+window):])].copy()
    for dt in dates[-(window+1):]:
        d,_,_=C.analytics(recent,_mkt,{sector:groups[sector]},dt)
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


@st.cache_data(show_spinner=False,max_entries=2)
def _leader_panels(_raw,day,key):
    return L.price_panels(_raw,day)


def _table(d, height=420):
    if d.empty: st.info('Không có dữ liệu phù hợp.'); return
    # Display-only conversion for nulls; retain numeric values on complete columns.
    d=d.copy()
    nums=list(d.select_dtypes('number').columns)
    for c in d.columns:
        if d[c].isna().any():
            d[c]=d[c].map(lambda v: '—' if pd.isna(v) else f'{v:,.2f}' if c in nums else str(v))
    cfg={c:st.column_config.NumberColumn(format='%.2f') for c in d.select_dtypes('number').columns if c not in ('Có giá','Rổ','Mã đủ điểm')}
    def tint(v):
        try: v=float(str(v).replace(',',''))
        except (ValueError,TypeError):return ''
        return 'color: #22b88b' if v>0 else 'color: #ed6576' if v<0 else ''
    sty=d.style.format({c:'{:,.2f}' for c in cfg},na_rep='—')
    colorcols=[c for c in d if c.startswith('%') or c.startswith('RS') or c=='Ròng quan sát (tỷ)']
    if colorcols:sty=sty.map(tint,subset=colorcols)
    if 'Điểm ngành' in d:
        def score_tint(v):
            try: v=float(v)
            except (ValueError,TypeError):return ''
            return 'color: #22b88b; font-weight:600' if v>=70 else 'color: #e2b767' if v>=40 else 'color: #ed6576'
        sty=sty.map(score_tint,subset=['Điểm ngành'])
    st.dataframe(sty,hide_index=True,use_container_width=True,height=min(height,40+35*len(d)),column_config=cfg)

def render(sub,raw,mkt,mkt_src,groups,key,asof,cap_map,fund_map,screener,on_open,fa_loader,legacy):
    import sector_dashboard as SD
    import sector_ranking as SR
    import stock_drivers as DR
    import nav as NAV
    groups=C.groups_for(groups)
    try: directory=pd.read_csv(DATA/'company_directory.csv')
    except (OSError,ValueError): directory=pd.DataFrame()
    groups=L.research_groups(groups,raw,directory)
    path=DATA/'index_prices.csv'
    revision=(str(key),str(asof),path.stat().st_mtime_ns if path.exists() else 0)
    if raw['Mã'].astype(str).str.upper().isin(['VNINDEX','VN-INDEX']).any() or 'thử nghiệm' not in str(mkt_src):
        mkt,mkt_src=_benchmark(raw,mkt,path,asof,revision)
    key=(revision,hashlib.sha256(pd.util.hash_pandas_object(mkt,index=True).values.tobytes()).hexdigest())
    d,stock,day=_metrics(raw,mkt,groups,key,asof)
    st.markdown('### MIN Sector Intelligence · V3.1.6.5')
    if d.empty: st.info('Chưa có dữ liệu ngành.'); return
    st.caption(f'EOD {day:%d/%m/%Y} · Tham chiếu: {mkt_src} · Rổ nghiên cứu có thể chồng lấn; không phải chỉ số ngành chính thức. RS = chênh lệch hiệu suất (điểm %).')
    if sub==C.TABS[1]:
        from min_sector_leaders_ui_v3163 import render as leaders_render
        from nhom_nganh_data import load_groups
        old_groups,meta=load_groups(groups)
        p,v=_leader_panels(raw,day,key)
        company_names=directory.set_index('symbol')['company_name'].to_dict() if {'symbol','company_name'}.issubset(directory) else {}
        try: shares=pd.read_csv(DATA/'shares_outstanding.csv')
        except (OSError,ValueError): shares=pd.DataFrame()
        return leaders_render(p,v,mkt,groups,day,cap_map,screener,on_open,company_names,meta,old_groups,shares)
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
        from min_sector_leaders_ui_v3163 import cap_control
        cap=cap_control('Vốn hóa tối thiểu (tỷ đồng)',suffix='_other')
        for k in ('min_sector_focus','min_sector_period','min_sector_cap'): ss['_'+k+'_saved']=ss[k]
        st.caption('Vốn hóa chỉ lọc bảng cổ phiếu; không đổi chỉ số ngành.')
        if st.button('Xem Dòng dẫn sóng',key='min_sector_lead_go'): NAV.goto('Ngành',C.TABS[1])
        if st.button('Xem cổ phiếu ngành',key='min_sector_go'): NAV.goto('Ngành',C.TABS[3])
        compact=st.radio('Hiển thị',['Gọn','Chi tiết'],horizontal=True,key='min_sector_display')
        if sub==C.TABS[3]:
            rank=st.selectbox('Xếp hạng theo',['Điểm kỹ thuật','RS kỳ','Điểm FA','Vốn hóa (tỷ)','Hiệu suất kỳ'],key='min_sector_rank_v3163')
        if sub in (C.TABS[2],C.TABS[3]):
            detail=st.checkbox('Xem phân tích chi tiết bản cũ',key=f'min_sector_legacy_{C.TABS.index(sub)}')
        else: detail=False
    with right:
        focus=d[d['Ngành']==sector].iloc[0]
        if sub==C.TABS[0]:
            c=st.columns(4)
            for col,state in zip(c,('Dẫn dắt','Cải thiện','Suy yếu','Tụt hậu')):
                hits=d[d['Trạng thái']==state]; col.metric('RS: '+state,len(hits)); col.caption(' · '.join(hits['Ngành'].head(2)) or '—')
            missing=int(d['Trạng thái'].eq('Thiếu dữ liệu').sum()); neutral=int(d['Trạng thái'].eq('Trung tính').sum())
            st.caption(f'{d["Điểm ngành"].count()}/{len(d)} nhóm có điểm · {missing} chưa phân loại · {neutral} trung tính')
            observed=d.dropna(subset=[f'% {period}p']).sort_values(f'% {period}p',ascending=False)
            scores=d.dropna(subset=['Điểm ngành'])
            if not observed.empty:
                best=observed.iloc[0]; strongest=scores.iloc[0] if not scores.empty else None
                note=f'Hiệu suất quan sát nổi bật: {best["Ngành"]} {best[f"% {period}p"]:+.2f}%.'
                if strongest is not None: note+=f' Điểm sức mạnh cao nhất: {strongest["Ngành"]} ({strongest["Điểm ngành"]:.1f}/100). Điểm sức mạnh và luân chuyển RS là hai chỉ tiêu riêng.'
                st.markdown('**Nhận định nhanh:** '+note)
            view=d[['Ngành','% 1p','% 5p','% 20p','% 60p','Điểm ngành','RS 20','Trên MA20 (%)','Trên MA50 (%)','GTGD 5/TB20','Độ phủ điểm (%)','Trạng thái']]
            chart=d.dropna(subset=[f'% {period}p']).sort_values(f'% {period}p',ascending=False).copy()
            if not chart.empty:
                values=chart[f'% {period}p']; bound=max(float(values.abs().quantile(.85)),0.01)
                fig=go.Figure(go.Treemap(labels=chart['Ngành'],parents=['']*len(chart),values=[1]*len(chart),customdata=values,marker=dict(colors=values,colorscale=[[0,'#b92f44'],[.48,'#62323d'],[.5,'#3a414c'],[.52,'#285749'],[1,'#149766']],cmin=-bound,cmax=bound),texttemplate='%{label}<br>%{customdata:+.1f}%',hovertemplate='%{label}: %{customdata:+.2f}%<extra></extra>'));  fig.update_layout(height=360,margin=dict(l=5,r=5,t=10,b=5)); st.plotly_chart(fig,use_container_width=True)
                st.caption('Ô cùng diện tích; xanh tăng, đỏ giảm; cường độ giới hạn ở phân vị 85% để dễ đọc, không đại diện vốn hóa.')
            view=view.merge(d[['Ngành','Mã đủ điểm','Rổ','Chất lượng điểm']],on='Ngành')
            view['Đủ điểm/rổ']=view['Mã đủ điểm'].astype(str)+'/'+view['Rổ'].astype(str)
            if compact=='Gọn': view=view[['Ngành',f'% {period}p','RS 20','Điểm ngành','Trạng thái','Đủ điểm/rổ','Chất lượng điểm']]
            _table(view.rename(columns={'Trạng thái':'Luân chuyển RS'}))
            st.caption('Hiệu suất bình quân đều như Dòng dẫn sóng; Tổng quan vẫn hiển thị hiệu suất quan sát cho rổ ít mã/thiếu độ phủ, không đưa vào xếp hạng dẫn sóng. Điểm sức mạnh neo tuyệt đối: RS 30, xác nhận GTGD 25, MA50 20, MA20 20 (tổng 95). Luân chuyển là trạng thái RS độc lập. Ngưỡng nghiên cứu chưa kiểm định độc lập. — = thiếu dữ liệu.')
        elif sub==C.TABS[2]:
            chart=d.dropna(subset=['RS luân chuyển','Động lượng RS']); chart=chart[chart['Trạng thái']!='Thiếu dữ liệu']
            if not chart.empty:
                fig=px.scatter(chart,x='RS luân chuyển',y='Động lượng RS',color='Trạng thái',hover_name='Ngành',hover_data=['Độ phủ (%)','GTGD 5/TB20'],color_discrete_map={'Dẫn dắt':'#29a87d','Cải thiện':'#549cdb','Suy yếu':'#d4a244','Tụt hậu':'#d95b68','Trung tính':'#8b95a5'})
                xmin=min(float(chart['RS luân chuyển'].min())*1.15,-1);xmax=max(float(chart['RS luân chuyển'].max())*1.15,1)
                ymin=min(float(chart['Động lượng RS'].min())*1.2,-1);ymax=max(float(chart['Động lượng RS'].max())*1.2,1)
                for x0,x1,y0,y1,color,label in [(xmin,0,0,ymax,'#549cdb','Cải thiện'),(0,xmax,0,ymax,'#29a87d','Dẫn dắt'),(xmin,0,ymin,0,'#d95b68','Tụt hậu'),(0,xmax,ymin,0,'#d4a244','Suy yếu')]:
                    fig.add_shape(type='rect',x0=x0,x1=x1,y0=y0,y1=y1,fillcolor=color,opacity=.13,line_width=0,layer='below')
                    fig.add_annotation(x=(x0+x1)/2,y=y1,text=label,showarrow=False,yanchor='top',font=dict(color=color,size=13))
                for trace in fig.data:
                    trace.text=trace.hovertext; trace.mode='markers+text';trace.textposition='top center'
                fig.add_hline(y=0,line_dash='dot',line_color='#8b95a5'); fig.add_vline(x=0,line_dash='dot',line_color='#8b95a5'); fig.update_traces(marker=dict(size=9),textfont=dict(size=10)); fig.update_layout(height=440,margin=dict(l=8,r=8,t=10,b=8),xaxis_range=[xmin,xmax],yaxis_range=[ymin,ymax]); st.plotly_chart(fig,use_container_width=True)
            else: st.info('Chưa đủ lịch sử/độ phủ để phân loại luân chuyển.')
            st.caption('Mô hình 4 vùng RS, không phải RRG độc quyền. Trục RS luân chuyển và động lượng dùng cùng tập mã đủ dữ liệu hai mốc; RS20 xếp hạng có thể dùng tập rộng hơn. GTGD là hoạt động giao dịch, không phải tiền mua ròng.')
            st.markdown('**Trạng thái & cảnh báo sớm**')
            warnings=F.warnings_table(d).merge(d[['Ngành','Trạng thái','Độ phủ điểm (%)','Chất lượng điểm']],on='Ngành',how='left')
            def explain(r):
                if r['Chất lượng điểm']!='Đủ dữ liệu':return r['Chất lượng điểm']
                rs,delta,turn,breadth=[C._number(r[k]) for k in ('RS 20','Động lượng RS','GTGD 5/TB20','Trên MA20 (%)')]
                if not np.isfinite(rs):return 'Thiếu RS'
                text=['RS dương' if rs>0 else 'RS âm' if rs<0 else 'RS trung tính']
                if np.isfinite(delta):text.append('động lượng cải thiện' if delta>0 else 'động lượng giảm' if delta<0 else 'động lượng đi ngang')
                if np.isfinite(turn):text.append('GTGD tăng' if turn>1.1 else 'GTGD thấp' if turn<.9 else 'GTGD gần bình quân')
                if np.isfinite(breadth):text.append('lan tỏa tốt' if breadth>=60 else 'lan tỏa yếu' if breadth<40 else 'lan tỏa trung tính')
                return '; '.join(text)
            warnings['Giải thích']=warnings.apply(explain,axis=1)
            _table(warnings[['Ngành','Trạng thái','Cảnh báo','Giải thích','Điểm ngành','RS 20','Động lượng RS','GTGD 5/TB20','Trên MA20 (%)','Độ phủ điểm (%)']])
            st.markdown('**Giao dịch tổ chức · HOSE**')
            flow_n=period
            st.caption('Kỳ giao dịch tổ chức: '+L.PERIOD_LABELS[period])
            sessions=pd.DatetimeIndex(sorted(pd.to_datetime(raw['Ngày'],dayfirst=True,errors='coerce').dropna().unique()));sessions=sessions[sessions<=day][-flow_n:]
            flow=F.flow_period(DATA,sessions,groups)
            for source in ('Khối ngoại','Tự doanh'):
                st.markdown('**'+source+' · xếp theo ròng quan sát**')
                ff=flow[flow['Nguồn']==source].sort_values('Ròng quan sát (tỷ)',ascending=False,na_position='last')
                valid=ff.dropna(subset=['Ròng quan sát (tỷ)'])
                top=pd.concat([valid[valid['Ròng quan sát (tỷ)']>0].head(5),valid[valid['Ròng quan sát (tỷ)']<0].tail(5)])
                if not top.empty:
                    fig=px.bar(top,x='Ròng quan sát (tỷ)',y='Ngành',orientation='h',color=top['Ròng quan sát (tỷ)'].gt(0).map({True:'Mua ròng',False:'Bán ròng'}),color_discrete_map={'Mua ròng':'#269b75','Bán ròng':'#ce5365'},hover_data=['Chất lượng','Mã-phiên có dòng','Mã-phiên trong rổ','Phiên có dòng','Số phiên']);fig.update_layout(height=330,margin=dict(l=8,r=8,t=10,b=8),legend=dict(orientation='h'));st.plotly_chart(fig,use_container_width=True,key='min_sector_flow_'+source)
                with st.expander('Chi tiết '+source):_table(ff,300)
            st.caption('CafeF khối ngoại / HOSE tự doanh: tổng ròng các dòng quan sát, không suy ra mã vắng mặt bằng 0; không cộng các rổ chồng lấn. Không đưa số chưa đủ vào điểm Momentum.')
            if st.checkbox('Xem quỹ đạo RS ngành đang chọn',key='min_sector_trail'):
                window=st.radio('Độ dài quỹ đạo',[5,10,20],horizontal=True,key='min_sector_trail_window')
                trail=_trail(raw,mkt,groups,key,day,sector,window)
                if len(trail)>1:
                    fig=px.line(trail,x='RS 20',y='Động lượng RS',markers=True,hover_data=['Ngày']); fig.add_hline(y=0,line_dash='dot'); fig.add_vline(x=0,line_dash='dot')
                    a,b=trail.iloc[-2],trail.iloc[-1];fig.add_annotation(x=b['RS 20'],y=b['Động lượng RS'],ax=a['RS 20'],ay=a['Động lượng RS'],xref='x',yref='y',axref='x',ayref='y',showarrow=True,arrowhead=3,text='');st.plotly_chart(fig,use_container_width=True)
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
        elif sub==C.TABS[3]:
            st.markdown(f'**{sector} · {focus["Có giá"]}/{focus["Rổ"]} mã có giá**')
            # Existing FA adapter, called only for selected members, same engine as screener.
            selected=screener[screener['Mã'].isin(groups[sector])].copy()
            if not selected.empty: selected=fa_loader(selected)
            t=C.stock_table(stock,groups[sector],cap_map,selected,cap,period)
            t['Trạng thái FA']=t['Trạng thái FA'].fillna('Chưa đánh giá')
            rank={'RS kỳ':f'RS {period}','Hiệu suất kỳ':f'% {period}p'}.get(rank,rank)
            t=t.sort_values(rank,ascending=False,na_position='last',kind='stable')
            _table(t if compact=='Chi tiết' else t[['Mã','Giá','Vốn hóa (tỷ)',f'% {period}p',f'RS {period}','Điểm kỹ thuật','Vị trí giá','Điểm FA','Trạng thái FA']])
            st.caption('Điểm kỹ thuật dùng engine hiện có. RS ngành tính trước lọc vốn hóa. Vị trí giá tham chiếu đỉnh đóng cửa 20 phiên trước; không phải khuyến nghị mua. Không mua đuổi khi chưa xác nhận vượt đỉnh cũ.')
            codes=[c for c in t['Mã'] if c in set(screener['Mã'])]
            if codes:
                code=st.selectbox('Mã xem Stock Research',codes,key='min_sector_open_code')
                if st.button('Mở Stock Research / biểu đồ',key='min_sector_open'): on_open(code)
            if detail:
                st.caption('Bảng cũ có bộ lọc và phương pháp riêng; không chịu bộ lọc vốn hóa mới.')
                legacy('rank',sector)
        elif sub==C.TABS[4]:
            st.markdown(f'**Động lực & rủi ro · {sector}**')
            from research_sector_v3051 import TOPICS
            topics=TOPICS.get(sector.removeprefix('BĐS '))
            if topics: st.markdown('**Chỉ tiêu theo dõi:** '+topics)
            notes=DR.load_drivers(); matches=notes[notes['Phạm vi'].str.casefold()==sector.casefold()]
            if matches.empty: st.info('Chưa có luận điểm riêng cho nhóm này trong data/dong_luc_nganh.csv. Không tự suy diễn.')
            else:
                a,b=st.columns(2)
                for col,kind in [(a,'Động lực'),(b,'Rủi ro')]:
                    with col:
                        st.markdown('**'+kind+'**')
                        for msg in matches.loc[matches['Loại']==kind,'Nội dung'].dropna(): st.markdown('• '+str(msg))
                with st.expander('Chuỗi tác động & chỉ tiêu chuyên ngành',expanded=True):
                    for kind in ['Đầu vào','Đầu ra','Chỉ số theo dõi']:
                        messages=matches.loc[matches['Loại']==kind,'Nội dung'].dropna().astype(str).tolist()
                        if messages: st.markdown('**'+kind+':** '+' · '.join(messages))
                verified=matches[matches['Giá trị'].notna()&matches['Nguồn'].notna()&matches['Cập nhật'].notna()]
                if not verified.empty:_table(verified[['Loại','Nội dung','Giá trị','Đơn vị','Cập nhật','Nguồn']])
            st.caption('Khung phân tích biên tập, không phải kết luận cập nhật khi chưa có nguồn và ngày.')
            st.markdown('**Dữ liệu vĩ mô đã lưu · kỳ quan sát và nguồn**')
            macro=F.macro_context(DATA/'macro_vn.csv',sector,day)
            if not macro.empty:
                low=sector.casefold()
                if any(k in low for k in ('thép','đá','xi măng','vật liệu','xây dựng','hạ tầng')):
                    relevant=r'đầu tư công|IIP|lãi suất|GDP'
                    impact='Giải ngân và sản xuất có thể hỗ trợ nhu cầu; chi phí vốn và đầu vào ảnh hưởng biên lợi nhuận.'
                elif any(k in low for k in ('cảng','may','thủy sản','vận tải','khu công nghiệp')):
                    relevant=r'thương mại|tỷ giá|GDP|lãi suất'
                    impact='Thương mại và tỷ giá có thể tác động đơn hàng, sản lượng và chi phí; cần đối chiếu từng doanh nghiệp.'
                elif any(k in low for k in ('ngân hàng','chứng khoán','BĐS'.casefold(),'tài chính')):
                    relevant=r'tín dụng|lãi suất|GDP|CPI'
                    impact='Tín dụng và điều kiện thanh khoản ảnh hưởng khả năng tài trợ, nhu cầu vốn và chi phí vốn; lãi suất liên ngân hàng không phải lãi suất cho vay.'
                else:
                    relevant=r'GDP|CPI|lãi suất'
                    impact='Theo dõi tăng trưởng nhu cầu và áp lực giá/chi phí; chưa đủ bằng chứng để kết luận tác động định lượng.'
                macro=macro[macro['Chỉ tiêu'].str.contains(relevant,case=False,regex=True)]
                st.caption(impact)
            if not macro.empty:
                cols=st.columns(min(3,len(macro)))
                for i,(_,r) in enumerate(macro.iterrows()):
                    with cols[i%len(cols)]:
                        st.metric(str(r['Chỉ tiêu']),f'{r["Giá trị"]} {r["Đơn vị"]}');st.caption(str(r['Kỳ'])+' · '+str(r['Nguồn']))
                with st.expander('Nguồn và liên kết dữ liệu'):_table(macro)
            else: st.info('Chưa có chỉ tiêu vĩ mô phù hợp đã xác minh.')
            st.caption('Dữ liệu từ module Vĩ mô, không phải cập nhật realtime; không suy diễn tác động định lượng.')
            if st.checkbox('Đối chiếu yếu tố vĩ mô và giá đầu vào',key='min_sector_macro'):
                from macro_sector_cost_bridge import render_sector_cost_bridge
                render_sector_cost_bridge(raw)
        elif sub==C.TABS[5]:
            st.markdown(f'**{sector} · Tài chính & định giá**')
            st.caption('P/E và P/B nguồn fundamentals/nhập tay: snapshot tham khảo, không mặc định là định giá ngày EOD. Vốn hóa lấy Stock Master, giá nguồn chưa xác minh điều chỉnh; không dùng snapshot để khẳng định định giá rẻ/đắt.')
            val_now=SD.valuation_frame(sector,groups[sector],SD._clean(raw),cap_map,fund_map)
            if not val_now.empty:
                head=val_now.iloc[0]; a,b,c=st.columns(3)
                for col,label,value in [(a,'P/E snapshot',head['P/E hiện tại']),(b,'P/B snapshot',head['P/B hiện tại']),(c,'Vốn hóa rổ (tỷ)',head['Vốn hóa (tỷ)'])]:
                    number=C._number(value);col.metric(label,f'{number:,.2f}' if pd.notna(number) else '—')
                comp=val_now.iloc[1:].copy(); comp['P/E hiện tại']=pd.to_numeric(comp['P/E hiện tại'],errors='coerce'); comp=comp[comp['P/E hiện tại'].gt(0)]
                if not comp.empty:
                    fig=px.bar(comp.sort_values('P/E hiện tại'),x='P/E hiện tại',y='Mã CP',orientation='h');fig.update_layout(height=250,margin=dict(l=10,r=10,t=10,b=10));st.plotly_chart(fig,use_container_width=True,key='min_sector_pe_compare')
                with st.expander('Chi tiết định giá từng mã'):_table(val_now[['Mã CP','Vốn hóa (tỷ)','Thanh khoản (CP)','P/E hiện tại','P/B hiện tại']])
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
            
