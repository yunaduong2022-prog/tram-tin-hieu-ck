"""Three-tab native Streamlit preview. Existing engines, no private data writes."""
import os
import pandas as pd
import sector_unified_v33181b30 as U
import sector_preview_v33181b28 as P
import sector_preview_ui_v33181b28 as V
import sector_investment_v33181b29 as I
import sector_subindustry_v33181b35a as B35
import min_sector_v3160 as C
import min_sector_full_v3161 as F
DATA=P.ROOT/'data'

def _benchmark(raw,asof):return C.sector_benchmark(raw,None,DATA/'index_prices.csv',asof)[0]

def _period(st,key):return V._period(st,key)

def overview(st,r):
    import plotly.graph_objects as go
    from sector_sync_v33181b32 import metric_card, heat_color
    d=I.sector_table(r); scores=r['scores']; states=['Dẫn dắt','Cải thiện','Suy yếu','Tụt hậu']
    with st.expander('Tổng quan ngành · bản đồ nhiệt và trạng thái RS',expanded=True):
        cols=st.columns(4)
        for c,label,tone in zip(cols,states,['green','blue','amber','red']):metric_card(c,label,str(int(scores['Trạng thái'].eq(label).sum())) if not scores.empty else '—',tone)
        total=len(r['catalog']['parents']); known=int(scores['Trạng thái'].isin(states+['Trung tính']).sum()) if not scores.empty else 0
        st.caption(f'{total} ngành chính · {known}/{total} có trạng thái RS20 · {total-known} chưa đủ dữ liệu trạng thái. RS20 độc lập với kỳ hiệu suất.')
        if not d.empty:
            x=d['% kỳ']; colors=[heat_color(v) for v in x]
            label=[n+'<br>'+('—' if pd.isna(v) else f'{v:+.2f}%') for n,v in zip(d['Ngành'],x)]
            fig=go.Figure(go.Treemap(labels=label,parents=['']*len(d),values=[1]*len(d),marker=dict(colors=colors),customdata=d['Độ phủ'],hovertemplate='%{label}<br>Độ phủ %{customdata}<extra></extra>'))
            fig.update_layout(height=250,margin=dict(l=0,r=0,t=0,b=0));st.plotly_chart(fig,use_container_width=True,key='b30_overview_heatmap')
            st.caption('Ô bằng nhau · hiệu suất bình quân kỳ đã chọn, xám = thiếu độ phủ; cường độ màu theo |hiệu suất| (giới hạn 10%); không đại diện vốn hóa.')

def rotation(st,doc,raw,asof):
    import plotly.express as px
    V._context(st,doc,asof);n=_period(st,'b30_rotation_period');b=_benchmark(raw,asof);r=U.calculate(doc,raw,asof,b,n);d=r['scores']
    st.markdown('#### Luân chuyển sức mạnh tương đối · RS20')
    st.caption('RS20 và động lượng dùng cửa sổ cố định của engine MIN; bộ lọc kỳ áp dụng cho giao dịch tổ chức.')
    if not d.empty:
        x=d[d['Trạng thái'].isin(['Cải thiện','Dẫn dắt','Tụt hậu','Suy yếu','Trung tính'])].dropna(subset=['RS luân chuyển','Động lượng RS'])
        if not x.empty:
            colors={'Dẫn dắt':'#29a87d','Cải thiện':'#549cdb','Suy yếu':'#d4a244','Tụt hậu':'#d95b68','Trung tính':'#8b95a5'}
            fig=px.scatter(x,x='RS luân chuyển',y='Động lượng RS',color='Trạng thái',text='Ngành',color_discrete_map=colors,hover_data=['Độ phủ (%)'])
            lo=min(-1,float(x['RS luân chuyển'].min())*1.2);hi=max(1,float(x['RS luân chuyển'].max())*1.2);yl=min(-1,float(x['Động lượng RS'].min())*1.2);yh=max(1,float(x['Động lượng RS'].max())*1.2)
            for a,c,e,f,k in [(lo,0,0,yh,'Cải thiện'),(0,hi,0,yh,'Dẫn dắt'),(lo,0,yl,0,'Tụt hậu'),(0,hi,yl,0,'Suy yếu')]:
                fig.add_shape(type='rect',x0=a,x1=c,y0=e,y1=f,fillcolor=colors[k],opacity=.12,line_width=0,layer='below');fig.add_annotation(x=(a+c)/2,y=f,text=k,showarrow=False,yanchor='top',font=dict(color=colors[k]))
            fig.add_hline(y=0,line_dash='dot');fig.add_vline(x=0,line_dash='dot');fig.update_traces(textposition='top center');fig.update_layout(height=430,xaxis_range=[lo,hi],yaxis_range=[yl,yh]);st.plotly_chart(fig,use_container_width=True,key='b30_rotation')
        else:st.info('Chưa đủ độ phủ để phân loại RS.')
        V._frame(st,F.warnings_table(d).merge(d[['Ngành','Trạng thái','Độ phủ điểm (%)']],on='Ngành',validate='one_to_one'),height=500)
    else:st.info(r['reason'] or 'Chưa đủ dữ liệu RS.')
    with st.expander('Hiệu suất nhóm con MIN · nghiên cứu',expanded=False):
        cat=B35.current_catalog(doc);parents=[p for p in cat['groups'] if len(B35.options(cat,p))>1]
        if parents:
            parent=st.selectbox('Ngành xem nhóm con',parents,key='b35_rotation_parent')
            V._frame(st,B35.groups_table(r,cat,parent))
            st.caption('Không phải trạng thái RS20 hay điểm luân chuyển của nhóm con. Không cộng giao dịch tổ chức theo nhóm nghiên cứu.')
    st.markdown('#### Giao dịch tổ chức · ròng quan sát HOSE')
    days=U.sessions(b,asof,n)
    if not days or r['reason']:st.info('Chưa đủ lịch VN-Index / danh mục hợp lệ cho kỳ.');return
    flow=F.flow_period(DATA,days,r['catalog']['parents'])
    for label in ('Khối ngoại','Tự doanh'):
        st.markdown('**'+label+'**');t=flow[flow['Nguồn']==label].sort_values('Ròng quan sát (tỷ)',ascending=False);valid=t.dropna(subset=['Ròng quan sát (tỷ)'])
        top=pd.concat([valid[valid['Ròng quan sát (tỷ)']>0].head(5),valid[valid['Ròng quan sát (tỷ)']<0].tail(5)])
        if not top.empty:
            fig=px.bar(top,x='Ròng quan sát (tỷ)',y='Ngành',orientation='h',color=top['Ròng quan sát (tỷ)'].gt(0).map({True:'Mua ròng',False:'Bán ròng'}),color_discrete_map={'Mua ròng':'#269b75','Bán ròng':'#ce5365'},hover_data=['Mã-phiên có dòng','Mã-phiên trong rổ','Chất lượng']);fig.update_layout(height=310);st.plotly_chart(fig,use_container_width=True,key='b30_flow_'+label)
        with st.expander('Độ phủ và chi tiết '+label):V._frame(st,t)
    st.caption('CafeF / HOSE: tổng ròng quan sát, không điền 0 cho mã vắng mặt. Rổ ngành chính không chồng lấn; không dùng nhóm đầu tư để cộng tổng.')

def consensus(st,doc,goto=None,compact=False):
    cat=P.catalog(doc);parents=list(cat['parents']);st.markdown('#### Ngành nào đáng chú ý? · Góc nhìn CTCK')
    horizon=st.selectbox('Kỳ chiến lược',['2027','2026'],key='b30_consensus_home' if compact else 'b30_consensus_sector') if not compact else '2027'
    try:
        rows=U.local_reports(os.environ.get('MIN_SECTOR_B30_BROKER_CSV'),st.get_option('server.address'))
        summary,evidence,total=U.broker_summary(rows,parents,doc['observed_date'],horizon)
    except (ValueError,OSError,TypeError) as exc:st.warning('Hồ sơ CTCK nội bộ chưa hợp lệ: '+str(exc));return
    if not total:
        st.info('Chưa có báo cáo CTCK được rà soát cho kỳ này. Không sử dụng số liệu từ website khác hoặc suy diễn đồng thuận.')
        if not compact:st.download_button('Mẫu nhập báo cáo CTCK (CSV)',(','.join(U.FIELDS)+'\n').encode('utf-8-sig'),'MIN_B30_BROKER_TEMPLATE.csv','text/csv',key='b30_template')
    else:
        st.caption(f'{total} CTCK có báo cáo đã duyệt nội bộ · kỳ {horizon} · đến {doc["observed_date"]}. Chưa có nhận định đúng phạm vi đã nhập ≠ trung lập. Mẫu chưa đại diện toàn thị trường.')
        if total<3:st.caption('Mẫu dưới 3 CTCK: chỉ là góc nhìn nguồn đã nhập, chưa đủ để kết luận đồng thuận.')
        top=summary[summary['Khả quan']>0].head(3 if compact else 5)
        for _,z in top.iterrows():
            with st.container(border=True):
                st.markdown('**'+z['Ngành']+'**');st.progress(int(z['Khả quan'])/total,text=f'{z["Khả quan"]}/{total} CTCK khả quan')
                e=evidence[(evidence.sector==z['Ngành'])&(evidence.stance=='Khả quan')]
                if not e.empty:
                    st.text(str(e.iloc[0].thesis));st.caption(str(e.iloc[0].broker)+' · '+str(e.iloc[0].report_date));st.link_button('Báo cáo gốc',str(e.iloc[0].report_url))
                if goto:
                    def select(p=z['Ngành']):st.session_state['b30_analysis_pending']=p;goto('Ngành','Phân tích ngành')
                    st.button('Xem ngành',key='b30_consensus_'+('home_' if compact else 'sector_')+z['Ngành'],on_click=select)
        if not compact:
            V._frame(st,summary,height=450)
            with st.expander('Bằng chứng từng nhận định'):
                V._frame(st,evidence[U.FIELDS],height=450)
    if compact and goto:st.button('Phân tích ngành / chính sách vĩ mô →',key='b30_home_analysis',on_click=goto,args=('Ngành','Phân tích ngành'))

def analysis(st,doc,raw,asof,open_symbol,openable,goto=None):
    V._context(st,doc,asof);consensus(st,doc,goto)
    cat=P.catalog(doc);parents=list(cat['parents']);pending=st.session_state.pop('b30_analysis_pending',None)
    if pending in parents:st.session_state['b30_analysis_mode']='Ngành chuẩn'
    modes=['Ngành chuẩn','Nhóm đầu tư nghiên cứu'];mode=st.radio('Phạm vi phân tích',modes,horizontal=True,key='b30_analysis_mode')
    if mode==modes[1] and pending is None:
        themes=I.themes(doc,current=True);labels=sorted({g for r in themes.values() for g in r['groups']})
        if not labels:st.info('Chưa có nhóm đầu tư có bằng chứng.');return
        label=st.selectbox('Nhóm đầu tư',labels,key='b30_analysis_theme');members=I.theme_members(themes,label)
        st.caption('Nhóm nghiên cứu có thể chồng lấn. Không tổng hợp điểm ngành, GTGD hoặc tài chính cho rổ này.')
        n=_period(st,'b30_theme_analysis_period');r=U.calculate(doc,raw,asof,_benchmark(raw,asof),n);names,caps=I.reference_metadata();V._frame(st,I.enrich(I.theme_table(r,themes,label),names,caps))
        for code in members:
            rec=themes[code];st.text(code+' · '+rec['note']);st.link_button('Nguồn '+code,rec['url'])
        V._stock_links(st,members,open_symbol,openable,'b30_research_stocks');return
    if pending in parents:st.session_state['b30_analysis_parent']=pending
    if st.session_state.get('b30_analysis_parent') not in parents:st.session_state['b30_analysis_parent']=parents[0]
    parent=st.selectbox('Ngành phân tích',parents,key='b30_analysis_parent');members=cat['parents'][parent]
    with st.expander('Phân ngành con MIN · danh mục nghiên cứu',expanded=True):
        research=B35.current_catalog(doc); options=B35.options(research,parent)
        child=B35.ALL
        if len(options)>1:
            k='b35_analysis_child_'+parent
            if st.session_state.get(k) not in options:st.session_state[k]=B35.ALL
            child=st.selectbox('Nhóm con xem chi tiết',options,format_func=lambda c:B35.label(research,parent,c),key=k)
        elif parent in B35.NO_SPLIT:st.caption('Giữ chung toàn ngành; không chia nhóm.')
        n=_period(st,'b35_analysis_period');r=U.calculate(doc,raw,asof,_benchmark(raw,asof),n)
        if len(options)>1:V._frame(st,B35.groups_table(r,research,parent))
        selected=B35.members(research,parent,child)
        table=P.member_table(r,parent);table=table[table['Mã'].isin(selected)]
        ev=B35.evidence_table(research,parent)
        if not ev.empty:
            table=table.merge(ev[['Mã','Nhóm con MIN','Trạng thái','Nguồn']],on='Mã',how='left',validate='one_to_one')
        V._frame(st,table,height=450)
        st.caption('Lọc nhóm con chỉ cho danh mục nghiên cứu; triển vọng và tài chính bên dưới vẫn là toàn ngành chuẩn.')
        if goto:
            def go_child():
                st.session_state['b28_parent_pending']=parent
                st.session_state['b35_child_pending']=child
                goto('Ngành','Dòng dẫn sóng')
            st.button('Xem sức mạnh nhóm đã chọn',key='b35_analysis_go',on_click=go_child)
    st.markdown('#### '+parent+' · Triển vọng và rủi ro')
    from stock_drivers import load_drivers
    notes=load_drivers();matches=notes[notes['Phạm vi'].str.casefold()==parent.casefold()]
    for kind in ('Động lực','Rủi ro','Đầu vào','Đầu ra','Chỉ số theo dõi'):
        msgs=matches.loc[matches['Loại']==kind,'Nội dung'].dropna()
        if len(msgs):st.markdown('**'+kind+'**');[st.text(str(m)) for m in msgs]
    if matches.empty:st.caption('Chưa có luận điểm biên tập riêng cho ngành chuẩn này.')
    st.caption('Khung biên tập hiện có, không phải nhận định CTCK mới.')
    macro=F.macro_context(DATA/'macro_vn.csv',parent,asof)
    st.markdown('#### Chính sách và dữ liệu vĩ mô tác động')
    if not macro.empty:V._frame(st,macro)
    else:st.info('Chưa có chỉ tiêu vĩ mô phù hợp có nguồn.')
    if goto:st.button('Mở Vĩ mô & chính sách',key='b30_macro',on_click=goto,args=('Vĩ mô',None))
    st.markdown('#### Tài chính & định giá · kho hiện hữu')
    st.caption('Rổ chuẩn cùng ngành; dữ liệu F3 chưa được nối trong bản nền này. Chỉ hiển thị kỳ có dữ liệu hợp lệ.')
    q=F.financial_history(DATA,members,asof)
    metrics=['DT YoY (%)','LNST YoY (%)','DT TTM (tỷ)','LNST mẹ TTM (tỷ)']
    if not q.empty and q[metrics].notna().any().any():V._frame(st,q)
    else:st.info('Chưa đủ dữ liệu quý/TTM có ngày công bố hợp lệ.')
    try:funds=pd.read_csv(DATA/'fundamentals.csv')
    except (OSError,ValueError):funds=pd.DataFrame()
    val=U.valuation_snapshot(members,funds,asof);a,b=st.columns(2)
    for col,c in [(a,'P/E'),(b,'P/B')]:
        n=val[c].count() if c in val else 0;col.metric(c+' snapshot',f'{val[c].median():.2f}' if n>=3 and n/len(members)>=.6 else '—');col.caption(f'{n}/{len(members)} mã · trung vị snapshot có ngày, không phải định giá EOD')
    if not val.empty:V._frame(st,val)
    h=F.valuation_series(DATA/'financial_history_v3063/valuation.csv',members,asof,3)
    if not h.empty and h[['P/E','P/B']].notna().any().any():
        st.line_chart(h.set_index('Quý')[['P/E','P/B']]);V._frame(st,h)
    else:st.info('Chưa đủ lịch sử định giá quý. Không suy ra mức chiết khấu 1 năm/3 năm.')
    st.markdown('#### Doanh nghiệp cùng ngành');V._stock_links(st,members,open_symbol,openable,'b30_analysis_stocks')

def render(st,sub,doc,raw,asof,open_symbol,openable,goto=None,screener=None,cap_map=None,fa_loader=None):
    sub=U.route(sub)
    if sub==U.TABS[0]:return V.sectors(st,doc,raw,asof,open_symbol,openable,overview=overview,screener=screener,cap_map=cap_map,fa_loader=fa_loader)
    if sub==U.TABS[1]:return rotation(st,doc,raw,asof)
    return analysis(st,doc,raw,asof,open_symbol,openable,goto)
