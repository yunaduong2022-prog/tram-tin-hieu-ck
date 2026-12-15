"""Stock money flow workspace; reused research universe, metadata, scores and links."""
from pathlib import Path
from stock_flow_v3160 import (SOURCES,WINDOWS,read_source,histories,calendar,day,price_maps,summary,
    window_days,joint,momentum,research_rows,rank,file_audit)
from stock_flow_bookmark_v3160 import OPTIONS,PARAM,encode

SORTS={'buy':'Mua ròng cao nhất','sell':'Bán ròng cao nhất','days':'Số phiên mua ròng','ratio':'Ròng / GTGD ước tính (%)'}


def _load(root,source):
    import streamlit as st
    p=Path(root)/SOURCES[source][1]
    try:signature=(p.stat().st_mtime_ns,p.stat().st_size)
    except OSError:signature=(None,None)
    return st.cache_data(show_spinner=False,max_entries=8)(_read_cached)(str(root),source,signature)


def _read_cached(root,source,signature):
    return read_source(root,source)


def money(v):
    return '—' if v is None else f'{v:+,.2f}'.replace(',','_').replace('.',',').replace('_','.')+' tỷ'


def _label(s):return SOURCES[s][0]


def _chart(st, hist, dates, anchor, n, prices, source, code):
    import plotly.graph_objects as go
    import theme as TH
    from stock_flow_v3160 import num
    xs=window_days(dates,anchor,n)
    if not xs:return
    vals=[num(hist.get(d,{}).get('net_val')) for d in xs]
    vals=[None if v is None else v/1e9 for v in vals]
    if not any(v is not None for v in vals):return
    fig=go.Figure(go.Bar(x=xs,y=vals,marker_color=['#26B788' if v is not None and v>=0 else '#E15B6A' for v in vals],name='Ròng (tỷ)'))
    fig.update_layout(template=TH.plotly_template(),height=220,margin=dict(l=5,r=5,t=8,b=10),showlegend=False,yaxis_title='Tỷ đồng',xaxis=dict(type='category',tickangle=-30),hovermode='x unified')
    st.plotly_chart(fig,use_container_width=True,key=f'min3160_bar_{source}_{code}_{anchor}_{n}')
    with st.expander('Giá EOD & dòng tiền tích lũy'):
        if any(v is None for v in vals):st.info('Thiếu ngày trong kỳ; không dựng lũy kế giả.')
        else:
            total=0;cum=[]
            for v in vals:total+=v;cum.append(total)
            fig2=go.Figure(go.Scatter(x=xs,y=cum,name='Ròng tích lũy (tỷ)',line=dict(color='#36BAA1')))
            fig2.add_trace(go.Scatter(x=xs,y=[prices.get(d) for d in xs],name='Giá EOD (nghìn)',yaxis='y2',connectgaps=False,line=dict(color='#D9B66D')))
            fig2.update_layout(template=TH.plotly_template(),height=255,margin=dict(l=5,r=5,t=20,b=10),yaxis=dict(title='Tỷ đồng'),yaxis2=dict(title='Giá (nghìn)',overlaying='y',side='right'),xaxis=dict(type='category'),legend=dict(orientation='h'))
            st.plotly_chart(fig2,use_container_width=True,key=f'min3160_cum_{source}_{code}_{anchor}_{n}')
    with st.expander('Chi tiết giao dịch từng phiên'):
        import pandas as pd
        rows=[]
        for d in reversed(xs):
            r=hist.get(d,{})
            rows.append({'Ngày':d,'Giá EOD':prices.get(d),'GT mua (tỷ)':None if num(r.get('buy_val')) is None else num(r['buy_val'])/1e9,'GT bán (tỷ)':None if num(r.get('sell_val')) is None else num(r['sell_val'])/1e9,'GT ròng (tỷ)':None if num(r.get('net_val')) is None else num(r['net_val'])/1e9,'Nguồn':r.get('data_source'),'Thu thập UTC':r.get('collected_utc')})
        st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)


def _detail(st, codes, fm, navigate, hist, dates, asof, anchor, n, source, prices):
    from stock_menu_v315 import _choose_code,_open
    a,b=st.columns([3,1],vertical_alignment='bottom')
    with a:code=_choose_code(st,codes,'min3160_code')
    if code is None:return
    with b:_open(st,code,navigate,compact=True)
    name=fm.get(code,{}).get('Tên công ty');st.markdown(f'**{code}**'+(f' · {name}' if isinstance(name,str) and name.strip() else ''))
    sources=list(SOURCES) if source=='Cả hai' else [s for s in SOURCES if _label(s)==source]
    for s,col in zip(sources,st.columns(len(sources))):
        with col:
            own=hist[s].get(code,{})
            latest=max((d for d in own if d<=anchor),default=None)
            st.markdown('#### '+_label(s))
            st.caption('Ngày có bản ghi mới nhất (đến kỳ chọn): '+(latest or '—'))
            if not latest:st.info('Chưa có lịch sử hợp lệ cho mã.');continue
            selected=summary(own,dates,anchor,n)
            if not selected['complete']:st.warning(f'Kỳ chọn: {selected["coverage"]}/{n} phiên có dữ liệu. Không kết luận hiện tại.')
            # Show historical record's own ending date explicitly when current source stale.
            view_end=latest if latest in dates else anchor
            if view_end!=anchor:st.caption('Đang xem lịch sử kết thúc '+view_end+'; không phải cùng kỳ EOD.')
            if view_end!=asof:st.caption('Lịch sử, không phải dòng tiền phiên EOD hiện tại.')
            cols=st.columns(4)
            for w,c in zip(WINDOWS,cols):
                r=summary(own,dates,view_end,w)
                c.caption(f'Ròng {w}P · {r["coverage"]}/{w}')
                val=r['net'];tone='green' if val is not None and val>0 else 'red' if val is not None and val<0 else 'gray'
                c.markdown(f':{tone}[**{money(val)}**]')
            if selected['complete'] and anchor==asof:st.caption(momentum(own,dates,anchor))
            elif view_end!=asof:st.caption('Nhận diện hiện tại: chưa đủ dữ liệu hoặc đang xem lịch sử.')
            view=summary(own,dates,view_end,n)
            if view['complete']:st.caption(f'{view["buy_days"]} phiên mua · {view["sell_days"]} phiên bán · {n-view["buy_days"]-view["sell_days"]} phiên ròng 0')
            st.caption('Nguồn bản ghi cuối: '+str(own[latest].get('data_source','—')))
            _chart(st,own,dates,view_end,n,prices.get(code,{}),s,code)
            with st.expander('Lịch sử bản ghi nguồn (tối đa 60)'):
                import pandas as pd
                from stock_flow_v3160 import num
                history=[]
                for dt in sorted((d for d in own if d<=anchor),reverse=True)[:60]:
                    r=own[dt]
                    item={'Ngày':dt,'Nguồn':r.get('data_source')}
                    for field,label in [('buy_vol','KL mua (cp)'),('sell_vol','KL bán (cp)'),('net_vol','KL ròng (cp)'),('buy_val','GT mua (tỷ)'),('sell_val','GT bán (tỷ)'),('net_val','GT ròng (tỷ)')]:
                        v=num(r.get(field));item[label]=v/1e9 if v is not None and field.endswith('_val') else v
                    history.append(item)
                st.caption('Bản ghi nguồn có thể không liên tiếp. Không phải cửa sổ phiên đầy đủ.')
                st.dataframe(pd.DataFrame(history),hide_index=True,use_container_width=True)
    if len(sources)==2:
        st.markdown('**Đối chiếu hai nguồn · cùng ngày kết thúc '+anchor+'**')
        a,b=(summary(hist[s].get(code,{}),dates,anchor,n) for s in SOURCES)
        st.info(('Lịch sử: ' if anchor!=asof else '')+joint(a,b))


def render_flow(df,codes,fund_map,navigate,*,watch_codes=(),cap_records=None,r2_status=None,data_dir='data'):
    import streamlit as st
    import pandas as pd
    import stock_tabs as old
    from stock_metadata_v3151 import UNKNOWN,filter_rows
    from stock_stats_v3153 import build_metrics,liquid_codes
    from stock_master_v3154 import master_rows,cap_values,filter_caps,cap_range_valid,PRESETS
    from stock_presets_v3155 import PRESETS as FILTER_PRESETS,preset,filter_snapshot,PARAM as STATS_PARAM
    if not codes or df.empty:st.info('Chưa có rổ EOD.');return
    asof=day(df.loc[df['Mã'].isin(codes),'Ngày'].max())
    dates=calendar(df,codes,asof,Path(data_dir)/'index_prices.csv')
    if not dates or not asof:st.info('Chưa có lịch EOD hợp lệ.');return
    frames={};statuses={};hist={}
    for s in SOURCES:
        frames[s],statuses[s]=_load(data_dir,s);hist[s]=histories(frames[s],asof)
    # Separate per-source freshness, even when user chooses one source.
    audits={s:file_audit(data_dir,s,frames[s],statuses[s],codes,dates,asof) for s in SOURCES}
    a,b=st.columns(2)
    for s,col in zip(SOURCES,(a,b)):
        r=audits[s];late=r['latest']!=asof or r['same_day']<len(codes)
        col.markdown(f'**{_label(s)}** · '+('⚠️ ' if late else '')+(r['latest'] or '—'))
        col.caption(f'{r["same_day"]}/{len(codes)} mã có bản ghi EOD {asof} · {r["complete20"]} đủ 20 phiên · {r["status"]}')
    if any(r['same_day']<len(codes) for r in audits.values()):st.caption('Dữ liệu thiếu hoặc chậm theo mã; không dùng giá trị 0 thay bản ghi thiếu.')
    view=st.radio('Chế độ',OPTIONS['min3160_view'],horizontal=True,key='min3160_view')
    a,b,c=st.columns([1.5,1,1.5])
    source=a.radio('Nguồn dòng tiền',OPTIONS['min3160_source'],horizontal=True,key='min3160_source')
    n=b.selectbox('Kỳ thống kê',list(WINDOWS),index=3,key='min3160_period',format_func=lambda x:f'{x} phiên')
    anchors=['latest']+list(reversed(dates[-60:-1]))
    if st.session_state.get('min3160_anchor') not in anchors:st.session_state['min3160_anchor']='latest'
    pick=c.selectbox('Ngày kết thúc',anchors,key='min3160_anchor',format_func=lambda x:f'EOD mới nhất ({asof})' if x=='latest' else x+' · lịch sử')
    anchor=asof if pick=='latest' else pick
    if anchor!=asof:st.warning('Đang xem kỳ lịch sử. Vốn hóa, thanh khoản TB20 và điểm sức mạnh vẫn là bối cảnh EOD mới nhất, không dùng để backtest.')
    # At most 80 observed dates for all selectable historical anchors and windows.
    turnover,prices=price_maps(df,codes,dates[-80:])
    if view=='Chi tiết cổ phiếu':
        _detail(st,codes,fund_map,navigate,hist,dates,asof,anchor,n,source,prices)
    else:
        metrics,_=build_metrics(df,codes)
        cap_records=cap_records or {};caps=cap_values(cap_records)
        rows=master_rows(old._sector_exchange(codes,df['Ngày'].max()).to_dict('records'),cap_records,fund_map)
        industries=['Tất cả']+sorted({g for r in rows for g in r['Nhóm ngành'] if g!=UNKNOWN})+([UNKNOWN] if any(UNKNOWN in r['Nhóm ngành'] for r in rows) else [])
        exchanges=['Tất cả']+sorted({r['Sàn'] for r in rows if r['Sàn']!=UNKNOWN})+([UNKNOWN] if any(r['Sàn']==UNKNOWN for r in rows) else [])
        p1,p2,p3,p4=st.columns([2.2,1,1.3,2],vertical_alignment='bottom')
        choice=p1.selectbox('Cấu hình lọc nhanh',['Tùy chỉnh',*FILTER_PRESETS],key='min3160_preset')
        def apply():
            # Reuse only shared filters, not price-statistics sort/view or flow rank settings.
            d=preset(st.session_state['min3160_preset'])
            st.session_state.update({k:v for k,v in d.items() if not k.startswith('min3152_') and k!='min315_stats_view'})
        def save():
            token=encode(st.session_state);st.session_state['_min3160_restored']=token
            if STATS_PARAM in st.query_params:del st.query_params[STATS_PARAM]
            st.query_params[PARAM]=token;st.toast('Đã lưu cấu hình vào URL (theo EOD mới nhất). Ctrl+D để lưu bookmark.')
        p2.button('Áp dụng',key='min3160_apply',disabled=choice=='Tùy chỉnh',on_click=apply)
        p3.button('Lưu bộ lọc',key='min3160_save',on_click=save)
        excl=p4.checkbox('Loại vốn hóa snapshot',key='min3155_exclude_snapshot')
        for k,opts in [('min315_industry',industries),('min315_exchange',exchanges)]:
            if st.session_state.get(k) not in opts:st.session_state[k]='Tất cả'
        a,b,c,d,e=st.columns([1.4,1,1.2,1.2,1.2])
        industry=a.selectbox('Ngành',industries,key='min315_industry')
        exchange=b.selectbox('Sàn (ghi nhận)',exchanges,key='min315_exchange')
        scope=c.selectbox('Phạm vi',['Toàn bộ mã','Watchlist'],key='min315_scope')
        liq=d.selectbox('GTGD TB20 ước tính',[0,1,5,10,20,50],format_func=lambda v:f'≥ {v} tỷ' if v else 'Tất cả',key='min3153_liq')
        cap=e.selectbox('Vốn hóa (tỷ)',[*PRESETS,'custom'],format_func=lambda v:'Khoảng tùy chỉnh' if v=='custom' else f'≥ {v:,} tỷ'.replace(',','.') if v else 'Tất cả',key='min3154_cap_mode')
        lo,hi=cap,0
        if cap=='custom':
            a,b=st.columns(2);lo=a.number_input('Vốn hóa từ (tỷ)',min_value=0.,step=100.,key='min3154_cap_min');hi=b.number_input('Vốn hóa đến (0 = không giới hạn)',min_value=0.,step=100.,key='min3154_cap_max')
        if not cap_range_valid(lo,hi):st.warning('Khoảng vốn hóa không hợp lệ.')
        filtered=filter_snapshot(filter_rows(rows,industry,exchange,watch_codes if scope=='Watchlist' else None),excl)
        selected=liquid_codes(filter_caps([r['Mã'] for r in filtered],caps,lo,hi),metrics,liq)
        a,b=st.columns(2)
        sort=a.selectbox('Sắp xếp dòng tiền',list(SORTS),format_func=SORTS.get,key='min3160_sort')
        rsource=b.selectbox('Nguồn xếp hạng',list(SOURCES),format_func=_label,key='min3160_rank_source') if source=='Cả hai' else next(s for s in SOURCES if _label(s)==source)
        records=research_rows(selected,hist,dates,anchor,turnover);ordered=rank(records,rsource,n,sort)
        count=sum(r[rsource][n]['complete'] for r in records);ranked=sum(r['rank'] is not None for r in records)
        st.caption(f'{len(selected)}/{len(codes)} mã phù hợp · {count} đủ {n} phiên ({_label(rsource)}) · {ranked} được xếp hạng · đến {anchor}')
        if not count:st.warning('Không có mã đủ dữ liệu cho nguồn/kỳ đang chọn. Có thể chọn ngày lịch sử hoặc kiểm tra đồng bộ dữ liệu.')
        lookup={r['Mã']:r for r in filtered}
        cols=[('Hạng','num0'),('Mã CK','txt'),('Ngành','txt'),('Sàn','txt'),('Vốn hóa (tỷ)','cap'),('Điểm /100','num1'),('GTGD TB20 (tỷ, ước tính)','num1')]
        active=list(SOURCES) if source=='Cả hai' else [rsource]
        for s in active:
            short='NN' if s=='foreign' else 'TD'
            cols += [(f'{short} {w}P (tỷ)','signed') for w in WINDOWS]+[(f'{short} đủ kỳ','txt'),(f'{short} ngày cuối','txt')]
        cols += [('Phiên mua','num0'),('Ròng/GTGD* (%)','chg'),('Trạng thái','txt')]
        display=[]
        for r in ordered:
            c=r['code'];m=lookup[c];mcap=caps.get(c);v=r[rsource][n]
            row=[r['rank'],c,m['Ngành'],m['Sàn']+('*' if 'HISTORICAL' in str(m.get('Nguồn sàn')) else ''),[mcap,m.get('Loại vốn hóa')=='snapshot'] if mcap is not None else None,metrics.get(c,{}).get('strength'),metrics.get(c,{}).get('value20')]
            for s in active:row += [r[s][w]['net'] for w in WINDOWS]+[f'{r[s][n]["coverage"]}/{n}',r[s+'_latest']]
            state=joint(r['foreign'][n],r['proprietary'][n]) if source=='Cả hai' else r[rsource+'_momentum'] if v['complete'] else 'Chưa đủ dữ liệu kỳ chọn'
            if anchor!=asof and not state.startswith('Chưa'):state='Lịch sử: '+state
            row += [v['buy_days'],v['ratio'],state];display.append(row)
        if display:old._dark_table(cols,display,height=580,research_links=True)
        st.caption('NN = khối ngoại; TD = tự doanh. Ròng tính tỷ đồng; — là thiếu dữ liệu. Chỉ xếp hạng theo nguồn đã chọn, không cộng hai nguồn. Điểm sức mạnh là điểm V3.1.5.5 tại EOD mới nhất.')
        st.caption('Ròng/GTGD* = ròng cùng kỳ / tổng (giá đóng cửa × KL khớp lệnh) cùng ngày, chỉ là tỷ lệ tham khảo; tử số có thể bao gồm giao dịch khác phạm vi khớp lệnh.')
    with st.expander('Nguồn dữ liệu, độ phủ & chẩn đoán Windows → R2 → Streamlit'):
        st.caption('Ngày giao dịch xác định từ EOD rổ nghiên cứu và lịch VN-Index có bản ghi. Không giả định ngày làm việc là phiên. Kỳ đầy đủ yêu cầu đúng tất cả ngày trong cửa sổ; không cộng các bản ghi rời rạc.')
        st.caption('R2: '+str((r2_status or {}).get('status','Chưa xác nhận'))+' · manifest UTC '+str((r2_status or {}).get('created_utc','—')) if isinstance(r2_status,dict) else 'R2: chưa xác nhận trạng thái đồng bộ')
        st.dataframe(pd.DataFrame([{'Nguồn':r['source'],'File':r['status'],'Ngày cuối':r['latest'],'Có lịch sử':r['with_history'],'Có EOD':r['same_day'],'Đủ 20P':r['complete20'],'Checksum manifest':r['manifest_status'],'Manifest UTC':r['manifest_utc'],'SHA256':r['sha256']} for r in audits.values()]),hide_index=True,use_container_width=True)
        st.caption('Chỉ đọc file đã đồng bộ. Checksum khớp chỉ xác nhận file trùng manifest, không xác nhận dữ liệu mới. Không dùng bảng TOP làm lịch sử đầy đủ.')
        audit_rows=[]
        for c in codes:
            for s in SOURCES:
                own=hist[s].get(c,{});r=summary(own,dates,asof,20)
                audit_rows.append({'Mã':c,'Nguồn':_label(s),'Ngày cuối':max(own,default=None),'Có EOD':asof in own,'Độ phủ 20P':r['coverage'],'Đủ 20P':r['complete']})
        st.download_button('Tải CSV kiểm tra độ phủ dòng tiền',pd.DataFrame(audit_rows).to_csv(index=False).encode('utf-8-sig'),file_name='min_flow_coverage.csv',mime='text/csv',key='min3160_audit')
    st.caption('Dữ liệu nghiên cứu giao dịch của hai nhóm nhà đầu tư, không phải dự báo giá hoặc kết luận tích lũy toàn thị trường.')
