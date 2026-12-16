"""The primary brokerage workflow: rank sectors, then inspect leaders without navigating away."""
import hashlib
import pandas as pd
import streamlit as st
import plotly.express as px
import min_sector_leaders_v3163 as L


def _style(frame):
    frame=frame.copy()
    nums=frame.select_dtypes('number').columns
    colors=[c for c in nums if c.startswith('%') or c.startswith('RS') or c in ('GTGD tăng (%)','Tỷ trọng rổ (%)')]
    def color(v):
        try: v=float(str(v).replace(',',''))
        except (ValueError,TypeError): return ''
        return 'color: #22b88b' if v>0 else 'color: #ed6576' if v<0 else ''
    for c in frame.columns:
        if frame[c].isna().any():
            frame[c]=frame[c].map(lambda v:'—' if pd.isna(v) else f'{v:,.2f}' if c in nums else str(v))
    formats={c:'{:,.2f}' for c in nums if pd.api.types.is_numeric_dtype(frame[c])}
    if '#' in frame: formats['#']='{:d}'
    styler=frame.style.format(formats,na_rep='—')
    if colors: styler=styler.map(color,subset=colors)
    return styler



def _select_sector(state,name):
    """One canonical selection for stocks, chart and other sector tabs."""
    state['_min_sector_focus_saved']=name


def _number(value,signed=False,decimals=2,suffix=''):
    if pd.isna(value): return '—'
    return format(float(value),f'{"+" if signed else ""},.{decimals}f')+suffix


def _sector_grid(view, context, selected, state):
    """One compact table: native name buttons, numeric cells, fixed-height scroll."""
    fields=list(view.columns)
    widths={'#':.42,'Ngành':2.5,'% kỳ':.92,'RS kỳ':.86,'GTGD TB (tỷ)':1.22,
            'GTGD tăng (%)':1.28,'Tỷ trọng rổ (%)':1.2,'Dẫn sóng':1.2,'Độ phủ':.7}
    weights=[widths[k] for k in fields]
    token=hashlib.sha1(repr((context,view['Ngành'].tolist())).encode()).hexdigest()[:12]
    # Scope styles to this single container; no global button/layout changes.
    min_width=680 if len(fields)==7 else 860
    st.markdown(f"""<style>
    .st-key-min_sector_rank_grid [data-testid="stHorizontalBlock"] {{min-width:{min_width}px;gap:0!important;align-items:stretch!important;}}
    .st-key-min_sector_rank_grid [data-testid="stColumn"] {{padding:4px 6px;border-right:1px solid rgba(130,145,165,.19);}}
    .st-key-min_sector_rank_grid [data-testid="stMarkdownContainer"] p {{font-size:.83rem;line-height:1.25;margin:0;overflow-wrap:normal;}}
    .st-key-min_sector_rank_grid [data-testid="stButton"] button {{min-height:28px;padding:2px 0!important;border:none;border-radius:0;background:transparent!important;justify-content:flex-start;text-align:left;}}
    .st-key-min_sector_rank_grid [data-testid="stButton"] button:hover {{color:#22b88b;background:rgba(34,184,139,.08)!important;}}
    .st-key-min_sector_rank_grid [class*="st-key-min_sector_rank_active_"] [data-testid="stButton"] button {{color:#22b88b;}}
    .st-key-min_sector_rank_grid [data-testid="stColumn"]:not(:nth-child(2)) [data-testid="stMarkdownContainer"] p {{text-align:right;font-variant-numeric:tabular-nums;}}
    .st-key-min_sector_rank_grid [data-testid="stButton"] button p {{text-align:left;}}
    .st-key-min_sector_rank_grid [class*="st-key-min_sector_rank_row_"] {{border-bottom:1px solid rgba(130,145,165,.23);}}
    .st-key-min_sector_rank_grid [class*="st-key-min_sector_rank_active_"] {{background:rgba(34,184,139,.14);border-bottom:1px solid rgba(34,184,139,.45);}}
    .st-key-min_sector_rank_grid .st-key-min_sector_rank_header {{background:rgba(130,145,165,.14);}}
    .st-key-min_sector_rank_grid [data-testid="stVerticalBlock"] {{gap:0!important;}}
    .st-key-min_sector_rank_grid {{overflow-x:auto;}}
    </style>""",unsafe_allow_html=True)
    with st.container(height=min(480,max(110,35*len(view)+62)),border=True,key='min_sector_rank_grid'):
        with st.container(key='min_sector_rank_header'):
            for col,field in zip(st.columns(weights,gap=None),fields):
                col.markdown(f'**{field}**')
        for i,row in view.iterrows():
            name=row['Ngành']; active=name==selected
            prefix='active' if active else 'row'
            with st.container(key=f'min_sector_rank_{prefix}_{token}_{i}'):
                cols=st.columns(weights,gap=None,vertical_alignment='center')
                for col,field in zip(cols,fields):
                    if field=='Ngành':
                        col.button(f'{"✓ " if active else ""}**{name}**',key=f'min_sector_direct_{token}_{i}',
                                   type='tertiary',use_container_width=True,
                                   on_click=_select_sector,args=(state,name))
                    elif field=='#': col.markdown(str(int(row[field])))
                    elif field in ('Dẫn sóng','Độ phủ'): col.markdown(str(row[field]))
                    else:
                        value=row[field]; signed=field in ('% kỳ','RS kỳ','GTGD tăng (%)')
                        text=_number(value,signed=signed)
                        if signed and pd.notna(value) and value!=0:
                            text=f':{"green" if value>0 else "red"}[{text}]'
                        col.markdown(text)


def _stock_grid(members, n, context, selected, codes, company_names, on_open, detail=False):
    """Visible compact table with a native ticker button in each row (no duplicate selector)."""
    specs=[('Mã','Mã',1.15),('Giá','Giá',.95),('Vốn hóa (tỷ)','VH (tỷ)',1.25),
           ('% kỳ','% kỳ',.9)]
    if n!=1: specs.append(('% phiên','% phiên',.9))
    specs += [('RS kỳ','RS kỳ',.9),('GTGD TB (tỷ)','GTGD TB (tỷ)',1.25),('Leader','Leader',1.05)]
    weights=[x[2] for x in specs]
    token=hashlib.sha1(repr((context,selected,list(members.index))).encode()).hexdigest()[:12]
    st.caption('Bấm mã để mở Stock Research. VH = vốn hóa; GTGD TB = giá trị giao dịch bình quân kỳ chọn (tỷ đồng). RS kỳ = chênh lệch hiệu suất so VN-Index (điểm %).')
    with st.container(height=min(470,max(120,58*len(members)+64)),border=True,key='min_sector_stock_grid'):
        for col,(_,title,_) in zip(st.columns(weights,gap='small'),specs):
            col.markdown(f'**{title}**')
        for i,(code,row) in enumerate(members.iterrows()):
            cols=st.columns(weights,gap='small',vertical_alignment='center')
            name=company_names.get(code,'')
            with cols[0]:
                # NAV.goto() uses st.rerun(); keep navigation in the main run.
                if st.button(f'**{code}**',key=f'min_sector_stock_direct_{token}_{i}',
                             use_container_width=True,disabled=code not in codes,
                             help=name or 'Chưa có tên doanh nghiệp'):
                    on_open(code)
                if detail and name: st.caption(name)
            for col,(field,_,_) in zip(cols[1:],specs[1:]):
                value=row[field]
                if field=='Leader':
                    text=':orange[**★**]' if value=='Dẫn đầu kỳ' else 'Đại diện' if value=='Đại diện rổ' else '—'
                    col.markdown(text)
                else:
                    signed=field in ('% kỳ','% phiên','RS kỳ')
                    text=_number(value,signed=signed,decimals=2,
                                 suffix='%' if field.startswith('%') else '')
                    if signed and pd.notna(value) and value!=0:
                        text=f':{"green" if value>0 else "red"}[{text}]'
                    col.markdown(text)
    st.caption('★ Dẫn đầu kỳ (toàn rổ trước lọc); Đại diện = mã đại diện rổ. — = chưa có dữ liệu hoặc không có nhãn Leader. Tên doanh nghiệp xem khi rê chuột vào mã.')


def cap_control(label='Vốn hóa tối thiểu (tỷ)',suffix=''):
    ss=st.session_state
    if 'min_sector_cap' not in ss: ss['min_sector_cap']=ss.get('_min_sector_cap_saved',0)
    choices=[0,1000,3000,5000,10000,50000,100000,'custom']
    key='min_sector_cap_preset'+suffix
    # Synchronize both widgets on every tab change or numeric edit.
    if key not in ss or (ss[key]!='custom' and ss[key]!=ss['min_sector_cap']):
        ss[key]=ss['min_sector_cap'] if ss['min_sector_cap'] in choices else 'custom'
    def apply():
        if ss[key]!='custom': ss['min_sector_cap']=ss[key]
    st.selectbox('Vốn hóa nhanh',choices,format_func=lambda v:'Tùy chỉnh' if v=='custom' else 'Tất cả' if v==0 else f'{v:,.0f} tỷ',key=key,on_change=apply)
    return st.number_input(label,min_value=0,step=1000,key='min_sector_cap')


def _lead_cap_control():
    ss=st.session_state
    choices=[0,1000,3000,5000,10000,50000,100000,'custom']
    key='min_sector_cap_preset_lead'
    current=ss.get('_min_sector_cap_saved',ss.get('min_sector_cap',0))
    if key not in ss: ss[key]=current if current in choices else 'custom'
    def apply_preset():
        if ss[key]=='custom': ss['min_sector_lead_custom_cap']=ss.get('_min_sector_cap_saved',0)
        else: ss['_min_sector_cap_saved']=ss[key]
    preset=st.selectbox('Vốn hóa nhanh',choices,format_func=lambda v:'Tùy chỉnh' if v=='custom' else 'Tất cả' if v==0 else f'{v:,.0f} tỷ',key=key,on_change=apply_preset)
    if preset=='custom':
        if 'min_sector_lead_custom_cap' not in ss: ss['min_sector_lead_custom_cap']=current
        value=st.number_input('Vốn hóa tối thiểu (tỷ)',min_value=0,step=1000,key='min_sector_lead_custom_cap')
    else: value=preset
    ss['min_sector_cap']=value
    return value


def _lead_period():
    ss=st.session_state
    key='min_sector_lead_period'
    if key not in ss: ss[key]=ss.get('_min_sector_period_saved',1)
    n=st.radio('Kỳ hiệu suất',list(L.PERIOD_LABELS),format_func=lambda x:L.PERIOD_LABELS[x].split(' (')[0],horizontal=True,key=key)
    ss['min_sector_period']=n
    return n


def render(p,v,mkt,groups,day,cap_map,screener,on_open,company_names,meta,legacy_groups=None,shares=None):
    ss=st.session_state
    st.markdown('#### Dòng dẫn sóng thị trường')
    universe=st.radio('Rổ phân tích',['Nhóm ngành','Chủ đề đầu tư'],horizontal=True,key='min_sector_lead_universe_v3164')
    if universe=='Chủ đề đầu tư' and legacy_groups: groups=legacy_groups
    # Shared key with other sector tabs; initialize using the same saved value.
    if 'min_sector_period' not in ss: ss['min_sector_period']=ss.get('_min_sector_period_saved',1)
    if 'min_sector_cap' not in ss: ss['min_sector_cap']=ss.get('_min_sector_cap_saved',0)
    a,b,c=st.columns([1.2,1.6,1])
    with a: n=_lead_period()
    mode=b.selectbox('Xếp hạng ngành',['Sóng ngành dẫn dắt','GTGD bình quân','GTGD tăng so kỳ trước'],key='min_sector_lead_rank')
    with c: cap=_lead_cap_control()
    ss['_min_sector_period_saved']=n; ss['_min_sector_cap_saved']=cap
    d,s,br=L.period_leaders(p,v,mkt,groups,n)
    if d.empty: st.info('Chưa đủ phiên để tính kỳ đã chọn.'); return
    lead=d[d['Dẫn sóng']]; traded=d.dropna(subset=['GTGD TB (tỷ)']).sort_values('GTGD TB (tỷ)',ascending=False); rising=d.dropna(subset=['GTGD tăng (%)']).sort_values('GTGD tăng (%)',ascending=False)
    a,b,c,e=st.columns(4)
    a.metric('VN-Index · cùng kỳ',f'{br:+.2f}%' if pd.notna(br) else '—')
    b.metric('Nhóm dẫn sóng',len(lead)); b.caption(' · '.join(lead['Ngành'].head(2)) or 'Chưa có nhóm xác nhận')
    c.metric('GTGD TB cao nhất',f'{traded.iloc[0]["GTGD TB (tỷ)"]:,.0f} tỷ' if len(traded) else '—'); c.caption(traded.iloc[0]['Ngành'] if len(traded) else 'Thiếu độ phủ')
    e.metric('GTGD tăng mạnh nhất',f'{rising.iloc[0]["GTGD tăng (%)"]:+.1f}%' if len(rising) else '—'); e.caption(rising.iloc[0]['Ngành'] if len(rising) else 'Thiếu lịch sử')
    st.caption('1/5/20/60 phiên · Bình quân đều · Giá dẫn sóng: tối đa 6 nhóm tăng giá, vượt VN-Index, ≥50% mã tăng và đủ độ phủ. GTGD ≈ giá đóng cửa × KL khớp lệnh; không phải mua ròng.')
    rank={'Sóng ngành dẫn dắt':'% kỳ','GTGD bình quân':'GTGD TB (tỷ)','GTGD tăng so kỳ trước':'GTGD tăng (%)'}[mode]
    order=['Dẫn sóng',rank] if mode=='Sóng ngành dẫn dắt' else [rank]
    d=d.sort_values(order,ascending=False,na_position='last',kind='stable').reset_index(drop=True)
    names=d['Ngành'].tolist(); saved=ss.get('_min_sector_focus_saved'); context=(str(day),n,mode,universe)
    if ss.get('_min_sector_lead_context')!=context:
        # On rank or period change default to the new strongest group.
        saved=names[0]; ss['_min_sector_lead_context']=context
    selected=saved if saved in names else names[0]
    left,right=st.columns([.9,1.1],gap='medium')
    with left:
        st.markdown('**Xếp hạng ngành / dòng**')
        view=d[['Ngành','% kỳ','RS kỳ','GTGD TB (tỷ)','GTGD tăng (%)','Tỷ trọng rổ (%)','Mã đủ kỳ','Rổ','Dẫn sóng','Xác nhận GTGD']].copy()
        view['Dẫn sóng']=view['Dẫn sóng'].map({True:'Giá',False:'—'})
        view['Dẫn sóng']=view['Dẫn sóng'].where(view['Xác nhận GTGD']!='Có','Giá + GTGD')
        view=view.drop(columns=['Xác nhận GTGD'])
        view.insert(0,'#',range(1,len(view)+1))
        view['Độ phủ']=view['Mã đủ kỳ'].astype(str)+'/'+view['Rổ'].astype(str)
        view=view.drop(columns=['Mã đủ kỳ','Rổ'])
        show=st.radio('Bảng ngành',['Gọn','Chi tiết'],horizontal=True,key='min_sector_lead_sector_display')
        if show=='Gọn':
            view=view[['#','Ngành','% kỳ','RS kỳ','GTGD TB (tỷ)','GTGD tăng (%)','Tỷ trọng rổ (%)']]
        st.caption('Bấm tên ngành trong bảng để cập nhật cổ phiếu bên phải.')
        _sector_grid(view,context,selected,ss)
        st.caption('Tỷ trọng = GTGD nhóm / GTGD mã duy nhất quan sát trong rổ đang chọn; không phải tỷ trọng toàn sàn. Các nhóm có thể chồng lấn. Chủ đề đầu tư giữ rổ cũ, gồm cả nhóm ngành.')
        with st.expander('Độ phủ và phương pháp'):
            st.dataframe(d[['Ngành','Trung vị (%)','Mã tăng','Mã đủ kỳ','Mã đủ GTGD','Mã so GTGD','Rổ','Chất lượng']],hide_index=True,use_container_width=True)
    ss['_min_sector_focus_saved']=selected
    # Other tabs recreate their own widget using the saved industry.
    ss['min_sector_focus']=selected
    with right:
        st.markdown('**Cổ phiếu mạnh · '+selected+'**')
        r=d[d['Ngành']==selected].iloc[0]
        members,before=L.filtered_members(s,groups[selected],cap_map,cap)
        st.caption(f'{len(members)}/{before} mã sau lọc · {r["Mã đủ kỳ"]}/{r["Rổ"]} mã đủ giá hai mốc · {r["Chất lượng"]}')
        st.markdown(L.sector_note(r,members))
        unfiltered,_=L.filtered_members(s,groups[selected],cap_map,0)
        concentration=L.gain_concentration(unfiltered['% kỳ'])
        if concentration is not None and concentration[1]>=.60:
            st.caption(f'⚠ Tăng tập trung: {concentration[0]} chiếm {concentration[1]:.1%} tổng mức tăng của các mã tăng giá trong rổ trước lọc. Không thay đổi xếp hạng.')
        if members.empty: st.info('Không có mã phù hợp bộ lọc.');return
        curated=meta.get(selected,{}).get('leaders',set())
        members['Leader']=['Dẫn đầu kỳ' if c==r['Mã dẫn đầu'] else 'Đại diện rổ' if c in curated else '' for c in members.index]
        members.index.name='Mã'
        display=st.radio('Bảng cổ phiếu',['Gọn','Chi tiết'],horizontal=True,key='min_sector_lead_display')
        codes=set(screener['Mã']) if 'Mã' in screener else set()
        _stock_grid(members,n,context,selected,codes,company_names,on_open,detail=display=='Chi tiết')
        if st.toggle('So sánh cổ phiếu',value=True,key='min_sector_lead_compare'):
            if n==1:
                bars=members['% kỳ'].head(8).rename('Hiệu suất (%)').copy()
                if pd.notna(br): bars.loc['VN-Index']=br
                chart=bars.rename_axis('Mã').reset_index()
                chart['Hướng']=chart['Hiệu suất (%)'].map(lambda x:'Tăng' if x>0 else 'Giảm' if x<0 else 'Tham chiếu')
                fig=px.bar(chart,x='Hiệu suất (%)',y='Mã',orientation='h',color='Hướng',color_discrete_map={'Tăng':'#269b75','Giảm':'#d55b6b','Tham chiếu':'#8b95a3'},text_auto='.2f');fig.update_yaxes(autorange='reversed');fig.update_layout(showlegend=False,height=280,margin=dict(l=8,r=12,t=10,b=8));st.plotly_chart(fig,use_container_width=True,key='min_sector_lead_compare_chart')
            else:
                q=L.comparison(p,list(members.index[:8]),n,mkt)
                if not q.empty:
                    q.index=q.index.strftime('%d/%m/%Y')
                    fig=px.line(q); fig.update_traces(connectgaps=False);fig.update_xaxes(type='category',nticks=7);fig.update_layout(height=280,margin=dict(l=10,r=10,t=10,b=10),legend=dict(orientation='h'),yaxis_title='Đầu kỳ = 100',xaxis_title='Ngày giao dịch');st.plotly_chart(fig,use_container_width=True,key='min_sector_lead_compare_chart')
        if shares is not None:
            with st.expander('Kiểm tra giá và vốn hóa tham chiếu'):
                audit=L.cap_audit(members,shares)
                if not audit.empty: st.dataframe(_style(audit),hide_index=True,use_container_width=True)
                st.caption('Đối chiếu số học với shares_outstanding.csv (có thể cũ hoặc nhập tay). Không thay thế Stock Master; cần xác minh giá giao dịch và số CP cùng ngày trước khi dùng để định giá.')
        st.caption('Xếp theo hiệu suất cùng kỳ. Lọc vốn hóa chỉ đổi bảng mã, không đổi xếp hạng ngành. Leader là mã mạnh nhất theo kỳ, không phải tín hiệu mua.')
