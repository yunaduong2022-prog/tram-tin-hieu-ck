"""Shared local preview for Home / Sector / Stock. No production writes."""
import pandas as pd
import sector_preview_v33181b28 as P
import min_sector_v3160 as C


def _context(st,doc,asof):
    st.caption(f'B28 · XEM TRƯỚC NỘI BỘ — HOSE · Danh mục quan sát {doc["observed_at"]} · EOD {str(asof)[:10]}.')
    st.caption('Rổ theo danh mục quan sát hiện tại, không phải rổ lịch sử hoặc xác minh điều kiện giao dịch. Không publish. GTGD = giá đóng cửa × khối lượng khớp, không phải mua ròng.')


def _calc(st,doc,raw,asof,period):
    b,_=C.sector_benchmark(raw,None,P.ROOT/'data/index_prices.csv',asof)
    return P.calculate(doc,raw,asof,b,period)


def _period(st,key):
    saved=st.session_state.get('b28_period_shared','Tuần')
    if saved not in P.PERIODS:saved='Tuần'
    if st.session_state.get('b28_period_page') != key:
        st.session_state[key]=saved
    st.session_state['b28_period_page']=key
    if key not in st.session_state:st.session_state[key]=saved
    value=st.radio('Kỳ quan sát',list(P.PERIODS),horizontal=True,key=key)
    st.session_state['b28_period_shared']=value
    return P.PERIODS[value]


def _frame(st,table,height=380,**kwargs):
    if table.empty:st.info('Chưa có dữ liệu phù hợp.');return
    cfg={c:st.column_config.NumberColumn(format='%.2f') for c in table.select_dtypes('number').columns if c not in ('Rổ','Mã đủ kỳ')}
    st.dataframe(table,hide_index=True,use_container_width=True,height=min(height,40+35*len(table)),column_config=cfg,**kwargs)


def _open(st,code,callback,openable,key):
    if code in openable:st.button('Xem cổ phiếu '+code,key=key,on_click=callback,args=(code,))
    else:st.caption('Mã chưa có trang biểu đồ trong kho giá hiện tại.')


def home(st,doc,raw,asof,goto,open_symbol,openable):
    _context(st,doc,asof); r=_calc(st,doc,raw,asof,_period(st,'b28_home_period'))
    d=r['sectors']
    if r['reason']:st.info(r['reason'])
    if not d.empty:
        d=d.dropna(subset=['% kỳ','RS kỳ']).head(5)
        _frame(st,d[['Ngành','% kỳ','RS kỳ','Mã dẫn đầu','Mã đủ kỳ','Rổ']])
        if not d.empty:
            parent=st.selectbox('Ngành cần xem',d['Ngành'].tolist(),key='b28_home_parent')
            def go():
                st.session_state['b28_parent_pending']=parent
                goto('Ngành','Dòng dẫn sóng')
            st.button('Xem cả ngành',key='b28_home_go',on_click=go)
            code=str(d.loc[d['Ngành']==parent,'Mã dẫn đầu'].iloc[0]);_open(st,code,open_symbol,openable,'b28_home_stock')
    if d.empty:
        st.button('Xem danh mục ngành',key='b28_home_catalog',on_click=goto,args=('Ngành','Dòng dẫn sóng'))


def sectors(st,doc,raw,asof,open_symbol,openable):
    _context(st,doc,asof); r=_calc(st,doc,raw,asof,_period(st,'b28_sector_period'));cat=r['catalog'];d=r['sectors']
    if r['reason']:st.info(r['reason'])
    left,right=st.columns([1.15,1],gap='medium')
    with left:
        st.markdown('#### Sức mạnh ngành')
        names=list(d['Ngành']) if not d.empty else list(cat['parents'])
        if not names:st.info('Chưa có nhóm ngành.');return
        pending=st.session_state.pop('b28_parent_pending',None)
        if pending in names:st.session_state['b28_sector_parent']=pending
        if st.session_state.get('b28_sector_parent') not in names:st.session_state['b28_sector_parent']=names[0]
        if not d.empty:
            cols=['Ngành','% kỳ','RS kỳ','GTGD tăng (%)','Điểm ngành','Mã đủ kỳ','Rổ']
            table=d.reindex(columns=cols).reset_index(drop=True)
        else:table=pd.DataFrame([{'Ngành':p,'Rổ':len(cat['parents'][p])} for p in names])
        table_key='b28_sector_grid_'+str(r['period'])+'_'+str(r['asof'].date())
        def pick():
            state=st.session_state.get(table_key,{})
            indices=state.get('selection',{}).get('rows',[])
            if len(indices)==1 and 0<=indices[0]<len(table):
                st.session_state['b28_parent_pending']=str(table.iloc[indices[0]]['Ngành'])
        _frame(st,table,height=550,key=table_key,on_select=pick,selection_mode='single-row')
        parent=st.selectbox('Chọn ngành',names,key='b28_sector_parent')
    with right:
        st.markdown('#### '+parent+' · Cổ phiếu dẫn dắt')
        children=sorted(cat['children'].get(parent,{}));child=st.selectbox('Ngành con chính thức',['Toàn ngành',*children],key='b28_child_'+parent)
        t=P.member_table(r,parent,None if child=='Toàn ngành' else child)
        st.caption(f'{len(t)} mã trong danh mục; {t["% kỳ"].count()} có hiệu suất đủ kỳ. Không lọc vốn hóa.')
        ranked=t.dropna(subset=['% kỳ'])
        _frame(st,ranked[['Mã','% kỳ','RS kỳ','GTGD TB (tỷ)','GTGD tăng (%)']].head(10))
        with st.expander('Xem cả ngành · tất cả mã',expanded=False):_frame(st,t,height=650)
        if len(t):
            code=st.selectbox('Mở mã cổ phiếu',t['Mã'].tolist(),key='b28_open_'+parent+'_'+child)
            _open(st,code,open_symbol,openable,'b28_sector_stock')
        with st.expander('Ngành con đề xuất · không dùng để tính điểm',expanded=False):
            rr=P.research_rows(cat,parent)
            _frame(st,pd.DataFrame([{'Mã':z['symbol'],'Đề xuất':z['proposed_child'],'Trạng thái':z['state'],'Nguồn':z['evidence_type'],'Bằng chứng':z['evidence_url'] or z['reason']} for z in rr]))
    st.caption('Điểm ngành dùng công thức MIN hiện có (RS 20, GTGD, MA20/50), không đổi theo kỳ; hiệu suất, RS kỳ và GTGD đổi theo Phiên/Tuần/Tháng/Quý. Không phải khuyến nghị mua.')


def stock(st,doc,raw,asof,code,goto=None):
    _context(st,doc,asof); cat=P.catalog(doc,'HOSE'); row=cat['rows'].get(str(code).upper().strip())
    if not row:st.caption('Mã không nằm trong danh mục HOSE quan sát; không suy diễn trạng thái niêm yết.');return
    st.markdown(f'**{row["symbol"]} · {row["parent"]} · {row["canonical_child"]}**')
    if row['proposed_child'] and row['state']!='EXISTING_CANONICAL':st.caption('Ngành con đề xuất: '+row['proposed_child']+' · '+row['state']+' · chưa áp dụng.')
    period=_period(st,'b28_stock_period');r=_calc(st,doc,raw,asof,period)
    t=P.member_table(r,row['parent']); st.caption(f'{len(t)} mã cùng ngành HOSE · kỳ {period} phiên.')
    if r['reason']:st.info(r['reason'])
    if not t.empty:_frame(st,t[t['Mã']==row['symbol']][['Mã','% kỳ','RS kỳ','GTGD TB (tỷ)']])
    if goto and row['parent'] in cat['parents']:
        def go():
            st.session_state['b28_parent_pending']=row['parent'];goto('Ngành','Dòng dẫn sóng')
        st.button('Xem cả ngành',key='b28_stock_go',on_click=go)
