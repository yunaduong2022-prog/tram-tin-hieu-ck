"""The primary brokerage workflow: rank sectors, then inspect leaders without navigating away."""
import hashlib
import pandas as pd
import streamlit as st
import plotly.express as px
import min_sector_leaders_v3163 as L


def _style(frame):
    frame=frame.copy()
    nums=frame.select_dtypes('number').columns
    colors=[c for c in nums if c.startswith('%') or c.startswith('RS') or c=='GTGD tăng (%)']
    def color(v):
        try: v=float(str(v).replace(',',''))
        except (ValueError,TypeError): return ''
        return 'color: #22b88b' if v>0 else 'color: #ed6576' if v<0 else ''
    for c in frame.columns:
        if frame[c].isna().any():
            frame[c]=frame[c].map(lambda v:'—' if pd.isna(v) else f'{v:,.2f}' if c in nums else str(v))
    styler=frame.style.format({c:'{:,.2f}' for c in nums if pd.api.types.is_numeric_dtype(frame[c])},na_rep='—')
    if colors: styler=styler.map(color,subset=colors)
    return styler


def render(p,v,mkt,groups,day,cap_map,screener,on_open,company_names,meta,legacy_groups=None):
    ss=st.session_state
    st.markdown('#### Dòng dẫn sóng thị trường')
    universe=st.radio('Rổ phân tích',['Ngành nghiên cứu','Dòng chủ đề bản cũ'],horizontal=True,key='min_sector_lead_universe')
    if universe=='Dòng chủ đề bản cũ' and legacy_groups: groups=legacy_groups
    # Shared key with other sector tabs; initialize using the same saved value.
    if 'min_sector_period' not in ss: ss['min_sector_period']=ss.get('_min_sector_period_saved',1)
    if 'min_sector_cap' not in ss: ss['min_sector_cap']=ss.get('_min_sector_cap_saved',0)
    a,b,c=st.columns([1.2,1.6,1])
    n=a.selectbox('Kỳ hiệu suất',list(L.PERIOD_LABELS),format_func=L.PERIOD_LABELS.get,key='min_sector_period')
    mode=b.selectbox('Xếp hạng ngành',['Sóng ngành dẫn dắt','GTGD bình quân','GTGD tăng so kỳ trước'],key='min_sector_lead_rank')
    cap=c.number_input('Vốn hóa tối thiểu (tỷ)',min_value=0,step=1000,key='min_sector_cap')
    ss['_min_sector_period_saved']=n; ss['_min_sector_cap_saved']=cap
    d,s,br=L.period_leaders(p,v,mkt,groups,n)
    if d.empty: st.info('Chưa đủ phiên để tính kỳ đã chọn.'); return
    lead=d[d['Dẫn sóng']]; traded=d.dropna(subset=['GTGD TB (tỷ)']).sort_values('GTGD TB (tỷ)',ascending=False); rising=d.dropna(subset=['GTGD tăng (%)']).sort_values('GTGD tăng (%)',ascending=False)
    a,b,c,e=st.columns(4)
    a.metric('VN-Index · cùng kỳ',f'{br:+.2f}%' if pd.notna(br) else '—')
    b.metric('Nhóm dẫn sóng',len(lead)); b.caption(' · '.join(lead['Ngành'].head(2)) or 'Chưa có nhóm xác nhận')
    c.metric('GTGD TB cao nhất',f'{traded.iloc[0]["GTGD TB (tỷ)"]:,.0f} tỷ' if len(traded) else '—'); c.caption(traded.iloc[0]['Ngành'] if len(traded) else 'Thiếu độ phủ')
    e.metric('GTGD tăng mạnh nhất',f'{rising.iloc[0]["GTGD tăng (%)"]:+.1f}%' if len(rising) else '—'); e.caption(rising.iloc[0]['Ngành'] if len(rising) else 'Thiếu lịch sử')
    st.caption('Cửa sổ 1/5/20/60 phiên giao dịch; hiệu suất trung vị từ 5 mã, trung bình nếu ít hơn. Dẫn sóng: top 6 hiệu suất dương, vượt VN-Index, ít nhất 50% mã tăng. GTGD ≈ giá đóng cửa × KL khớp lệnh, không phải mua ròng.')
    rank={'Sóng ngành dẫn dắt':'% kỳ','GTGD bình quân':'GTGD TB (tỷ)','GTGD tăng so kỳ trước':'GTGD tăng (%)'}[mode]
    d=d.sort_values(rank,ascending=False,na_position='last',kind='stable').reset_index(drop=True)
    names=d['Ngành'].tolist(); saved=ss.get('_min_sector_focus_saved'); context=(str(day),n,mode,universe)
    if ss.get('_min_sector_lead_context')!=context:
        # On rank or period change default to the new strongest group.
        saved=names[0]; ss['_min_sector_lead_context']=context
    selected=saved if saved in names else names[0]
    left,right=st.columns([1.25,1],gap='medium')
    with left:
        st.markdown('**Xếp hạng ngành / dòng**')
        view=d[['Ngành','% kỳ','RS kỳ','GTGD TB (tỷ)','GTGD tăng (%)','Mã đủ kỳ','Rổ','Dẫn sóng']].copy()
        view['Dẫn sóng']=view['Dẫn sóng'].map({True:'DẪN SÓNG',False:''})
        view.insert(0,'#',range(1,len(view)+1))
        view['Độ phủ']=view['Mã đủ kỳ'].astype(str)+'/'+view['Rổ'].astype(str)
        view=view.drop(columns=['Mã đủ kỳ','Rổ'])
        # Fingerprint row order to prevent stale row selection after data changes.
        token=hashlib.sha1(repr((context,names)).encode()).hexdigest()[:12]
        event=st.dataframe(_style(view),hide_index=True,use_container_width=True,height=min(600,40+35*len(view)),on_select='rerun',selection_mode='single-row',key='min_sector_lead_table_'+token)
        rows=list(event.selection.rows) if hasattr(event,'selection') else list(event.get('selection',{}).get('rows',[]))
        prev=ss.get('_min_sector_lead_rows')
        current=(token,tuple(rows))
        pick_key='min_sector_lead_pick_'+token
        if current!=prev and rows and 0<=rows[0]<len(names):
            ss[pick_key]=names[rows[0]]
        ss['_min_sector_lead_rows']=current
        if ss.get(pick_key) not in names: ss[pick_key]=selected
        selected=st.selectbox('Ngành đang xem',names,key=pick_key,label_visibility='collapsed')
        st.caption('Bấm chọn một hàng để xem ngay cổ phiếu bên phải. Rổ nghiên cứu có thể chồng lấn; không cộng tổng các nhóm. Vốn hóa từ Stock Master; chưa xác minh giá điều chỉnh.')
        with st.expander('Độ phủ và phương pháp'):
            st.dataframe(d[['Ngành','Mã đủ kỳ','Mã đủ GTGD','Mã so GTGD','Rổ','Chất lượng']],hide_index=True,use_container_width=True)
    ss['_min_sector_focus_saved']=selected
    # Other tabs recreate their own widget using the saved industry.
    ss['min_sector_focus']=selected
    with right:
        st.markdown('**Cổ phiếu mạnh · '+selected+'**')
        r=d[d['Ngành']==selected].iloc[0]
        st.caption(f'{r["Mã đủ kỳ"]}/{r["Rổ"]} mã đủ giá hai mốc · {r["Chất lượng"]}')
        members=s.loc[s.index.intersection(groups[selected])].dropna(subset=['% kỳ']).copy()
        members['Vốn hóa (tỷ)']=pd.to_numeric(pd.Series(cap_map).reindex(members.index),errors='coerce')
        if cap>0: members=members[members['Vốn hóa (tỷ)'].ge(cap)]
        members=members.sort_values('% kỳ',ascending=False,kind='stable')
        if members.empty: st.info('Không có mã phù hợp bộ lọc.');return
        members['Tên']=members.index.map(lambda c:company_names.get(c,''))
        # Old curated leaders retained as a distinct tag from actual performance leader.
        curated=meta.get(selected,{}).get('leaders',set())
        members['Leader']=['Dẫn đầu kỳ' if c==r['Mã dẫn đầu'] else 'Đại diện rổ' if c in curated else '' for c in members.index]
        members.index.name='Mã'; table=members.reset_index()[['Mã','Tên','Giá','Vốn hóa (tỷ)','% kỳ','% phiên','RS kỳ','GTGD TB (tỷ)','Leader']]
        st.dataframe(_style(table),hide_index=True,use_container_width=True,height=min(500,40+35*len(table)),key='min_sector_lead_stocks')
        codes=[c for c in members.index if c in set(screener['Mã'])]
        if codes:
            a,b=st.columns([1,1.3]); code=a.selectbox('Mã xem Research',codes,key='min_sector_lead_code_'+token+str(selected))
            b.button('Mở Stock Research',on_click=on_open,args=(code,),key='min_sector_lead_open')
        if st.toggle('So sánh cổ phiếu (đầu kỳ = 100)',value=True,key='min_sector_lead_compare'):
            q=L.comparison(p,list(members.index[:8]),n,mkt)
            if not q.empty:
                fig=px.line(q,markers=n==1); fig.update_traces(connectgaps=False); fig.update_layout(height=300,margin=dict(l=10,r=10,t=10,b=10),legend=dict(orientation='h'),yaxis_title='Đầu kỳ = 100',xaxis_title=None);st.plotly_chart(fig,use_container_width=True,key='min_sector_lead_compare_chart')
        st.caption('Xếp theo hiệu suất cùng kỳ. Lọc vốn hóa chỉ đổi bảng mã, không đổi xếp hạng ngành. Leader là mã mạnh nhất theo kỳ, không phải tín hiệu mua.')
