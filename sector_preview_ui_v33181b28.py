"""B29 upgrades the existing B28 local-only integration. Native theme and navigation."""
import pandas as pd
import sector_preview_v33181b28 as P
import sector_investment_v33181b29 as I
import sector_subindustry_v33181b35a as B35
import min_sector_v3160 as C


def _context(st,doc,asof):
    st.caption(f'B35D · XEM TRƯỚC NỘI BỘ — HOSE · Danh mục {doc["observed_at"]} · EOD {str(asof)[:10]}.')
    st.caption('Rổ quan sát hiện tại, không phải rổ lịch sử hoặc xác minh điều kiện giao dịch. GTGD = giá đóng cửa × khối lượng khớp, không phải mua ròng. Chưa publish.')


def _calc(st,doc,raw,asof,period):
    b,_=C.sector_benchmark(raw,None,P.ROOT/'data/index_prices.csv',asof)
    return P.calculate(doc,raw,asof,b,period)


def _period(st,key):
    saved=st.session_state.get('b28_period_shared','Tuần')
    if saved not in P.PERIODS:saved='Tuần'
    if st.session_state.get('b28_period_page') != key:st.session_state[key]=saved
    st.session_state['b28_period_page']=key
    if key not in st.session_state:st.session_state[key]=saved
    value=st.radio('Kỳ quan sát',list(P.PERIODS),horizontal=True,key=key)
    st.session_state['b28_period_shared']=value
    return P.PERIODS[value]


_SIGNED={'% kỳ','RS kỳ','GTGD tăng (%)'}


def _frame(st,table,height=380,**kwargs):
    if table.empty:st.info('Chưa có dữ liệu phù hợp.');return
    from min_table_alignment_v33181b31 import sector_display, native_alignment
    # Streamlit native canvas can ignore Styler.na_rep for numeric nulls.
    # Only display copies of affected columns as formatted text; calculations and sort radios stay numeric.
    view=B35.display_missing(table)
    numeric_signed={c for c in _SIGNED if c in view and pd.api.types.is_numeric_dtype(view[c])}
    styler=sector_display(view,numeric_signed)
    def colors(col):
        return ['color: #8b95a5' if pd.isna(v) else 'color: #29a87d; font-weight:600' if v>0 else 'color: #d95b68; font-weight:600' if v<0 else '' for v in pd.to_numeric(table[col.name],errors='coerce')]
    text_signed=[c for c in _SIGNED if c in view and c not in numeric_signed]
    if text_signed:styler=styler.apply(colors,subset=text_signed)
    options=dict(kwargs)
    options['column_config']=native_alignment(styler.data,options.get('column_config'))
    st.dataframe(styler,hide_index=True,width='stretch',height=min(height,42+35*len(table)),**options)


def _open(st,code,callback,openable,key):
    if code in openable:st.button(code,key=key,on_click=callback,args=(code,),help='Mở trang phân tích '+code)
    else:st.caption(code+' · chưa có trang biểu đồ trong kho giá.')


def _stock_links(st,codes,callback,openable,key):
    if not codes:return
    st.caption('Mở phân tích cổ phiếu')
    for i in range(0,len(codes),5):
        cols=st.columns(min(5,len(codes)-i))
        for j,(col,c) in enumerate(zip(cols,codes[i:i+5])):
            with col:_open(st,c,callback,openable,f'{key}_{i+j}_{c}')


def _metrics(st,row):
    from sector_sync_v33181b32 import metric_card
    cols=st.columns(3)
    for col,key,label,suffix in zip(cols,['% kỳ','RS kỳ','GTGD tăng (%)'],['Hiệu suất','RS so VN-Index','GTGD so kỳ trước'],['%',' đpt','%']):
        val=row.get(key) if row is not None else None
        metric_card(col,label,'—' if pd.isna(val) else f'{val:+.2f}{suffix}', 'neutral' if pd.isna(val) or val==0 else 'green' if val>0 else 'red')
    st.caption(I.note(row))


def home(st,doc,raw,asof,goto,open_symbol,openable):
    _context(st,doc,asof); r=_calc(st,doc,raw,asof,_period(st,'b28_home_period'))
    d=I.sector_table(r)
    if r['reason']:st.info(r['reason'])
    d=d.dropna(subset=['% kỳ','RS kỳ']).head(5) if not d.empty else d
    if not d.empty:
        st.caption('Xếp theo RS kỳ · không đồng nghĩa dòng tiền mua ròng.')
        _frame(st,d[['Ngành','% kỳ','RS kỳ','Mã dẫn đầu','Độ phủ']])
        parent=st.selectbox('Ngành cần xem',d['Ngành'].tolist(),key='b28_home_parent')
        row=d.loc[d['Ngành']==parent].iloc[0]
        st.caption(I.note(row))
        def go():
            st.session_state['b28_parent_pending']=parent
            st.session_state['b35_child_pending']=B35.ALL
            goto('Ngành','Dòng dẫn sóng')
        st.button('Xem cả ngành',key='b28_home_go',on_click=go)
        code=str(row['Mã dẫn đầu']);_open(st,code,open_symbol,openable,'b28_home_stock')
    else:st.button('Xem danh mục ngành',key='b28_home_catalog',on_click=goto,args=('Ngành','Dòng dẫn sóng'))


def _members(st,t,open_symbol,openable,key,names,caps,detail=None):
    from sector_sync_v33181b32 import short_name, filter_members
    t=I.enrich(t,names,caps);t['Tên doanh nghiệp']=t['Tên doanh nghiệp'].map(short_name)
    a,b=st.columns(2)
    cap=a.selectbox('Vốn hóa TC tối thiểu (tỷ)',[0,1000,5000,10000],key=key+'_cap32')
    liq=b.selectbox('GTGD TB tối thiểu (tỷ)',[0,1,5,10,20],key=key+'_liq32')
    ranked=filter_members(t.dropna(subset=['% kỳ']),cap,liq)
    cols=['Mã','Tên doanh nghiệp','% kỳ','RS kỳ','Vốn hóa TC (tỷ)','GTGD TB (tỷ)','GTGD tăng (%)']
    _frame(st,ranked.reindex(columns=cols).head(10))
    st.caption('Vốn hóa TC = tham chiếu nội bộ, chưa xác minh cùng ngày EOD. Bộ lọc chỉ áp dụng bảng dẫn dắt; không đổi rổ ngành.')
    choices=[c for c in ranked['Mã'].head(10) if c in openable]
    if choices:
        code=st.selectbox('Mã phân tích',choices,key=key+'_ranked_select')
        st.button('Mở phân tích '+code,key=key+'_ranked_open',on_click=open_symbol,args=(code,))
    with st.expander('Xem cả ngành / nhóm · tất cả mã',expanded=False):
        if detail is not None:detail()
        else:_frame(st,t,height=650)
        if len(t):
            code=st.selectbox('Mở mã trong toàn bộ danh mục',t['Mã'].tolist(),key=key+'_all')
            _open(st,code,open_symbol,openable,key+'_all_open')


def sectors(st,doc,raw,asof,open_symbol,openable,overview=None,screener=None,cap_map=None,fa_loader=None):
    _context(st,doc,asof);r=_calc(st,doc,raw,asof,_period(st,'b28_sector_period'));cat=r['catalog'];names,caps=I.reference_metadata();themes=I.themes(doc,current=True)
    benchmark,_=C.sector_benchmark(raw,None,P.ROOT/'data/index_prices.csv',asof)
    audit=I.price_gap_audit(doc,raw,asof,benchmark)
    period_label=next(k for k,v in P.PERIODS.items() if v==r['period'])
    price_status=audit.loc[audit['Kỳ']==period_label].set_index('Mã')['Trạng thái'] if not audit.empty else pd.Series(dtype=str)
    if r['reason']:st.info(r['reason'])
    if overview:overview(st,r)
    left,right=st.columns([1.15,1],gap='medium')
    with left:
        st.markdown('#### Sức mạnh ngành')
        order=st.radio('Xếp theo',['RS kỳ','% kỳ','Điểm ngành'],horizontal=True,key='b29_sort')
        d=I.sector_table(r,order);parents=list(d['Ngành']) if not d.empty else []
        if not parents:st.info('Chưa có nhóm ngành.');return
        pending=st.session_state.pop('b28_parent_pending',None)
        if pending in parents:st.session_state['b28_sector_parent']=pending
        if st.session_state.get('b28_sector_parent') not in parents:st.session_state['b28_sector_parent']=parents[0]
        cols=['Ngành','% kỳ','RS kỳ','GTGD tăng (%)','Điểm ngành','Độ phủ']
        table=d.reindex(columns=cols)
        # Widget identity includes the displayed order, so an old row index cannot select the wrong industry.
        import hashlib
        identity=hashlib.sha256('|'.join(parents).encode()).hexdigest()[:12]
        table_key=f'b29_sector_grid_{r["period"]}_{r["asof"].date()}_{order}_{identity}'
        def pick():
            indices=st.session_state.get(table_key,{}).get('selection',{}).get('rows',[])
            if len(indices)==1 and 0<=indices[0]<len(table):st.session_state['b28_parent_pending']=str(table.iloc[indices[0]]['Ngành'])
        _frame(st,table,height=550,key=table_key,on_select=pick,selection_mode='single-row')
        parent=st.session_state['b28_sector_parent']
        st.caption('Đang xem: '+parent+' · chọn một hàng trong bảng để đổi ngành.')
        st.caption('— = chưa đủ dữ liệu; Độ phủ = số mã đủ giá / số mã trong rổ. Xếp hạng số bằng bộ chọn phía trên; cột có ô thiếu được định dạng chữ để hiện dấu —.')
    with right:
        research=B35.current_catalog(doc)
        opts={c:('all' if c==B35.ALL else 'research',None if c==B35.ALL else c) for c in B35.options(research,parent)}
        if parent not in B35.NO_SPLIT:
            for c,codes in sorted(cat['children'].get(parent,{}).items()):
                if set(codes)!=set(B35.members(research,parent,c)):
                    opts['Chuẩn · '+c]=('canonical',c)
        selection_key='b35_child_'+parent
        pending=st.session_state.pop('b35_child_pending',None)
        if isinstance(pending,str) and pending.startswith('MIN · '):pending=pending[6:]
        if pending in opts:st.session_state[selection_key]=pending
        saved=st.session_state.get(selection_key)
        if isinstance(saved,str) and saved.startswith('MIN · '):st.session_state[selection_key]=saved[6:]
        if st.session_state.get(selection_key) not in opts:st.session_state[selection_key]=B35.ALL
        def option_label(c):
            mode,sub=opts[c]
            count=len(cat['children'].get(parent,{}).get(sub,[])) if mode=='canonical' else len(B35.members(research,parent,c))
            return f'{c} ({count} mã)'
        choice=st.session_state[selection_key]
        if len(opts)>1:
            choice=st.selectbox('Phân ngành con',list(opts),format_func=option_label,key=selection_key)
        mode,selected=opts[choice];child=choice
        canonical=selected if mode=='canonical' else None
        t=P.member_table(r,parent,canonical)
        if mode=='research':t=t[t['Mã'].isin(B35.members(research,parent,selected))].copy()
        st.markdown('#### '+parent+(' · Cổ phiếu dẫn dắt' if mode=='all' else ' · '+str(selected)))
        row=d.loc[d['Ngành']==parent].iloc[0] if mode=='all' else B35.group_metrics(r,t['Mã'].tolist(),selected)
        _metrics(st,row)
        if mode!='all':
            st.caption('KPI của nhóm đang chọn, trước bộ lọc vốn hóa/GTGD; ngưỡng ≥2 mã và ≥60% độ phủ. Bảng trái vẫn là ngành chính. Nhóm nghiên cứu không phải phân loại lịch sử.')
            st.caption('Độ phủ hiệu suất: '+B35.coverage_message(row,len(t),'Độ phủ')+' | GTGD: '+B35.coverage_message(row,len(t),'Độ phủ GTGD'))
            if r['reason']:st.info(r['reason'])
            elif selected==B35.PENDING:st.caption('Nhóm chờ rà soát: không tính KPI dù đủ giá.')
        elif parent in B35.NO_SPLIT:st.caption('Giữ chung toàn ngành; không chia ngành con.')
        t['Nhóm con MIN']=t['Mã'].map({c:z['child'] for c,z in research['rows'].items()})
        st.caption(f'{len(t)} mã trong danh mục; {t["% kỳ"].count()} có hiệu suất đủ kỳ.')
        if len(opts)>1:
            with st.expander('Sức mạnh ngành con · so sánh',expanded=True):
                st.caption('Hiệu suất bình quân, RS kỳ và GTGD theo cùng kỳ quan sát. ≥2 mã và ≥60% độ phủ riêng từng chỉ tiêu; ứng viên biên tập chưa được xác minh. Không tính điểm ngành con.')
                comp=B35.groups_table(r,research,parent)
                _frame(st,comp.drop(columns=['Bằng chứng']))
        if len(t) and t['% kỳ'].isna().any():
            missing=t.loc[t['% kỳ'].isna(),['Mã']].copy()
            missing['Trạng thái giá']=missing['Mã'].map(price_status).fillna('Chưa có kết quả kiểm định').replace('ĐỦ GIÁ HAI MỐC','Đủ hai mốc; kiểm tra điều kiện tính hiệu suất')
            with st.expander(f'Chi tiết {len(missing)} mã chưa có hiệu suất',expanded=False):
                _frame(st,missing,height=300)
        def detail():
            from sector_unified_v33181b30 import full_members
            minimum=st.number_input('Vốn hóa tham chiếu tối thiểu (tỷ)',min_value=0,step=500,key='b30_cap_'+parent+'_'+child)
            sc=screener
            if fa_loader is not None and sc is not None and st.checkbox('Tính FA cho các mã có dữ liệu',key='b30_fa_'+parent+'_'+child):
                selected=sc[sc['Mã'].isin(t['Mã'])].copy()
                if not selected.empty:sc=fa_loader(selected)
            full=full_members(r,parent,canonical,cap_map if cap_map is not None else caps,sc,minimum)
            full=full[full['Mã'].isin(t['Mã'])].copy()
            full['Nhóm con MIN']=full['Mã'].map({c:z['child'] for c,z in research['rows'].items()})
            st.caption(f'{len(full)}/{len(t)} mã qua bộ lọc · chỉ lọc bảng cổ phiếu, không đổi điểm/rổ ngành.')
            _frame(st,full[['Mã','Nhóm con MIN','Giá','Vốn hóa TC (tỷ)','% kỳ','RS kỳ','Điểm kỹ thuật','Vị trí giá','Điểm FA','Trạng thái FA']],height=650)
        _members(st,t,open_symbol,openable,'b29_'+parent+'_'+child,names,caps,detail=detail if overview else None)
        if len(opts)>1:
            with st.expander('Nguồn phân loại và kiểm định',expanded=False):
                ev=B35.evidence_table(research,parent)
                _frame(st,ev,height=500)
                st.download_button('Tải kiểm định ngành con (nội bộ)',ev.to_csv(index=False).encode('utf-8-sig'),'MIN_B35D_SUBINDUSTRY.csv','text/csv',key='b35_download_'+parent)
        elif parent not in B35.NO_SPLIT:
            st.caption('Chưa có nhóm con đủ căn cứ; toàn bộ thành viên vẫn thuộc ngành chính.')
    with st.expander('Nhóm đầu tư chuyên đề · có thể chồng lấn',expanded=bool(st.session_state.get('b29_theme_pending'))):
        st.caption('Chỉ nghiên cứu theo hoạt động kinh doanh; không phải ngành chuẩn, không tính tổng GTGD, điểm ngành hay tỷ trọng thị trường.')
        labels=sorted({g for z in themes.values() for g in z['groups']})
        if labels:
            pending=st.session_state.pop('b29_theme_pending',None)
            if pending in labels:st.session_state['b29_theme']=pending
            group=st.selectbox('Nhóm đầu tư',labels,key='b29_theme')
            tt=I.theme_table(r,themes,group);_members(st,tt,open_symbol,openable,'b29_theme_'+group,names,caps)
            for c in tt['Mã']:
                rec=themes[c];st.caption(f'{c} · {rec["note"]} · rà soát {rec["reviewed"]}');st.link_button('Nguồn '+c,rec['url'])
        else:st.info('Chưa có nhóm đầu tư đủ bằng chứng.')
    with st.expander('Kiểm định phân ngành con · độc lập với EOD',expanded=False):
        all_research=B35.current_catalog(doc,board=None)
        summary=B35.classification_summary(research)
        st.caption('Độ phủ phân nhóm gồm nhóm nghiên cứu và ngành chủ động không chia; không đồng nghĩa xác minh từng doanh nghiệp. Bảng HOSE theo snapshot đang dùng.')
        _frame(st,summary,height=500)
        full_export=B35.full_classification_export(all_research)
        st.download_button('Tải phân ngành toàn danh mục (nội bộ)',full_export.to_csv(index=False).encode('utf-8-sig'),'MIN_B35D_FULL_CLASSIFICATION.csv','text/csv',key='b35c_full_classification')
        queue=B35.review_queue(all_research)
        st.caption(f'{len(queue)} mã toàn danh mục cần đối chiếu thêm, gồm ứng viên và trường hợp chưa phân nhóm/xung đột.')
        st.download_button('Tải danh sách rà soát toàn danh mục (nội bộ)',queue.to_csv(index=False).encode('utf-8-sig'),'MIN_B35D_REVIEW_QUEUE.csv','text/csv',key='b35b_review_queue')
    with st.expander('Kiểm định độ phủ dữ liệu EOD',expanded=False):
        b=benchmark
        from sector_sync_v33181b32 import coverage_summary, previous_observation, board_changes
        import os
        coverage=coverage_summary(doc,raw,asof,b)
        previous=previous_observation(doc,os.environ.get(P.ENV),st.get_option('server.address'),P.ROOT,P.load_private)
        if previous is not None:
            changes=board_changes(previous,doc)
            coverage['Thay đổi sàn theo nguồn']=coverage['Mã'].map({c:a+' → '+z for c,(a,z) in changes.items()}).fillna('—')
            st.caption(f"So danh mục {previous['observed_date']} → {doc['observed_date']}: {sum(a=='HNX' and z=='HOSE' for a,z in changes.values())} mã đổi HNX → HOSE theo nguồn; chưa xác minh niêm yết.")
        else:st.caption('Chưa có snapshot ngày trước để đối chiếu chuyển sàn theo từng mã.')
        st.caption(f'{int(coverage["Có giá EOD"].sum())}/{len(coverage)} mã có giá cuối phiên trong kho EOD; không suy diễn giá thiếu.')
        st.download_button('Tải danh sách độ phủ theo mã (nội bộ)',coverage.to_csv(index=False).encode('utf-8-sig'),'MIN_B32_PRICE_COVERAGE.csv','text/csv',key='b32_price_coverage')
        counts=audit.groupby(['Kỳ','Trạng thái']).size().rename('Số mã').reset_index() if not audit.empty else pd.DataFrame()
        _frame(st,counts)
        st.download_button('Tải báo cáo thiếu giá CSV (nội bộ)',audit.to_csv(index=False).encode('utf-8-sig'),'MIN_B29_EOD_COVERAGE.csv','text/csv',key='b29_gap_download')
        st.caption('Phân loại thiếu giá theo hai mốc kỳ, không kết luận hủy niêm yết hoặc tự bổ sung giá.')
    st.caption('Điểm ngành theo công thức MIN hiện có (RS20, GTGD, MA20/50), không đổi theo kỳ. Hiệu suất, RS kỳ và GTGD đổi theo Phiên/Tuần/Tháng/Quý.')


def stock(st,doc,raw,asof,code,goto=None):
    _context(st,doc,asof);cat=P.catalog(doc,'HOSE');row=cat['rows'].get(str(code).upper().strip())
    if not row:st.caption('Mã không nằm trong danh mục HOSE quan sát; không suy diễn trạng thái niêm yết.');return
    st.markdown(f'**{row["symbol"]} · Ngành chuẩn MIN: {row["parent"]} · {row["canonical_child"]}**')
    research=B35.current_catalog(doc);sub=research['rows'].get(row['symbol'])
    if sub and not sub['state'].startswith('EXCLUDED_') and sub['child']!=B35.UNSPLIT:
        st.caption('Nhóm con MIN nghiên cứu: '+sub['child']+' · '+sub['state']+' · không đổi ngành chuẩn.')
        if sub['source'].startswith('https://'):st.link_button('Nguồn phân nhóm MIN',sub['source'])
        elif sub['source']:st.caption('Nguồn: '+sub['source'])
        if goto and sub['child'] in B35.options(research,row['parent']) and sub['child']!=B35.ALL:
            def child_go():
                st.session_state['b28_parent_pending']=row['parent']
                st.session_state['b35_child_pending']=sub['child']
                goto('Ngành','Dòng dẫn sóng')
            st.button('Xem nhóm con MIN',key='b35_stock_child',on_click=child_go)
    tmap=I.themes(doc,current=True);rec=tmap.get(row['symbol'])
    if rec:
        st.caption('Nhóm đầu tư nghiên cứu: '+' · '.join(rec['groups'])+' (không đổi ngành chuẩn)')
        st.caption(rec['note']+' · rà soát '+rec['reviewed']);st.link_button('Nguồn doanh nghiệp',rec['url'])
        if goto:
            def theme_go(g):
                st.session_state['b29_theme_pending']=g;goto('Ngành','Dòng dẫn sóng')
            for i,g in enumerate(rec['groups']):st.button('Xem nhóm '+g,key='b29_stock_theme_'+str(i),on_click=theme_go,args=(g,))
    period=_period(st,'b28_stock_period');r=_calc(st,doc,raw,asof,period);t=P.member_table(r,row['parent'])
    st.caption(f'{len(t)} mã cùng ngành HOSE · kỳ {period} phiên.')
    if r['reason']:st.info(r['reason'])
    if sub and sub['child'] not in (B35.PENDING,B35.UNSPLIT) and not sub['state'].startswith('EXCLUDED_'):
        peers=t[t['Mã'].isin(B35.members(research,row['parent'],sub['child']))]
        with st.expander('So sánh cùng phân ngành con · '+sub['child'],expanded=False):
            _metrics(st,B35.group_metrics(r,peers['Mã'].tolist(),sub['child']))
            _frame(st,peers[['Mã','% kỳ','RS kỳ','GTGD TB (tỷ)']],height=380)
    if not t.empty:
        _frame(st,t[t['Mã']==row['symbol']][['Mã','% kỳ','RS kỳ','GTGD TB (tỷ)']])
        with st.expander('So sánh sức mạnh cổ phiếu cùng ngành',expanded=True):
            names,caps=I.reference_metadata();peer=I.enrich(t,names,caps)
            st.caption('Cùng rổ và kỳ với Dòng dẫn sóng; xếp theo hiệu suất kỳ, không phải điểm kỹ thuật.')
            _frame(st,peer[['Mã','Tên doanh nghiệp','% kỳ','RS kỳ','Vốn hóa TC (tỷ)','GTGD TB (tỷ)']],height=420)
    if goto and row['parent'] in cat['parents']:
        def go():
            st.session_state['b28_parent_pending']=row['parent'];st.session_state['b35_child_pending']=B35.ALL;goto('Ngành','Dòng dẫn sóng')
        st.button('Xem cả ngành',key='b28_stock_go',on_click=go)
