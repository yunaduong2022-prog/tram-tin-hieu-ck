"""Presentation only: compare the existing eligible FA universe and scores."""
from statistics import median
import research_data_v301 as R

# Research grouping, not a change to FA membership or formula. VGC and BCM
# are diversified; include as KCN-related, not as pure plays. Other KCN tickers
# from the export do not enter the table unless already in the FA universe.
KCN=frozenset('IDC KBC SZC BCM VGC SIP LHG NTC D2D TIP SZL MH3'.split())

def subgroup(code,name):
    if name=='bds_fa' and code in KCN:return 'BĐS KCN và doanh nghiệp liên quan (tham khảo)',KCN
    return '',frozenset()

def median_row(rows,columns):
    out={'Mã':'Trung vị'}
    for k in columns:
        if k in ('Mã','HẠNG'):continue
        v=[n for r in rows if (n:=R.number(r.get(k))) is not None]
        out[k]=median(v) if v else None
    return out

def compact_columns(rows,name):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    # Retain engine order; hide auxiliary benchmark/year-specific fields in details.
    # The score is the original total, not recalculated from displayed subset.
    main=[k for k in keys if k not in ('Mã','HẠNG','Điểm FA','Độ phủ (%)') and not any(x in k for x in ('mốc','CFO 202','MNTTT YoY'))]
    if name=='bds_fa':
        wanted=['ROE (%)','Biên LNG (%)','Tăng trưởng LNST (%)','Nợ vay/VCSH (lần)','P/B','P/E (lần)','P/E']
        main=[k for k in wanted if k in keys]
    # Keep score and at most six metrics; all original columns remain in detail.
    return ['Mã']+main[:6]+[k for k in ('Điểm FA',) if k in keys]

def score_color(point,weight):
    p=R.number(point);w=R.number(weight)
    if p is None or w is None or w<=0 or not 0<=p<=w:return ''
    ratio=p/w
    if ratio>=.8:return 'color: #54bf99; font-weight: 600'
    if ratio<=.3:return 'color: #e27d86; font-weight: 600'
    return ''

def value_mapping(results,weights,labels,code,records):
    """Map value columns to unique criterion; combined/ambiguous values remain neutral."""
    out={};ambiguous=set()
    for k,w in weights.items():
        a,b=records(results,{k:w},labels,code)
        keys={v for r in a for v in r if v not in ('Mã','Điểm FA','Độ phủ (%)')}
        if len(keys)!=1:continue
        col=next(iter(keys));pkey=labels.get(k,k)+f' /{w:g}'
        if col in out:ambiguous.add(col)
        out[col]=(pkey,w)
    return {k:v for k,v in out.items() if k not in ambiguous}

def render_tables(st,results,weights,labels,code,name,universe,records):
    import pandas as pd
    label,members=subgroup(code,name);all_count=len(results)
    if members:
        compatible={s:r for s,r in results.items() if s in members}
        scope=st.radio('Phạm vi so sánh',['Cùng phân ngành','Toàn ngành'],horizontal=True,key='peer_scope_'+code)
        if scope=='Cùng phân ngành':
            results=compatible
            st.caption(label+' · '+str(len(results))+' mã đủ dữ liệu so sánh. BCM/VGC có hoạt động KCN.')
            outside=sorted(members-set(universe))
            if outside:st.caption('Chưa thuộc rổ FA ngành hiện tại: '+', '.join(outside)+'.')
        if len(compatible)<2:st.caption('Phân ngành chưa đủ hai mã đối chiếu; chọn Toàn ngành để xem rổ rộng hơn.')
    a,b=records(results,weights,labels,code)
    if not a:return
    from stock_reading_v314 import rank_rows,rank_labels
    a=rank_rows(a);b=rank_rows(b)
    from stock_research_quality_v3068 import peer_benchmarks,fmt_ratio,multiple
    refs=peer_benchmarks(a)
    own=next((r for r in a if r['Mã']==code),{})
    if refs:
        st.markdown('**Định giá so với nhóm đang xem**')
        for col,(label,ref,count) in zip(st.columns(len(refs)),refs):
            current=multiple(own.get(label,own.get(label+' (lần)')))
            with col:
                st.markdown(f'**{label}: {fmt_ratio(current)} · Trung vị {fmt_ratio(ref)}**')
                st.caption(f'{count} mã có hệ số dương (gồm mã đang xem). '+(('Chênh lệch '+format((current/ref-1)*100,'+.2f').replace('.',',')+'%.') if current is not None else 'Chưa có hệ số hiện tại.'))
    if name=='bds_fa' and len(a)>=2:
        from stock_reading_v313 import peer_readout
        insight=peer_readout(own,median_row(a,['ROE (%)','Nợ vay/VCSH (lần)','Tăng trưởng LNST (%)']))
        if insight:st.markdown('**So sánh nhanh:** '+insight+'.')
    points={r['Mã']:r for r in b};mapping=value_mapping(results,weights,labels,code,records)
    pweights={labels.get(k,k)+f' /{w:g}':w for k,w in weights.items()}
    def show(rows,cols,kind,view):
        cols=['HẠNG']+[c for c in cols if c!='HẠNG']
        table=rows+([median_row(rows,cols)] if len(rows)>=2 else [])
        df=pd.DataFrame(table).reindex(columns=cols)
        df['HẠNG']=rank_labels(df['HẠNG'])
        # Keep every metric numeric, including missing values, for numerical sorting.
        for c in cols:
            if c not in ('HẠNG','Mã'):df[c]=pd.to_numeric(df[c],errors='coerce')
        def style(row):
            symbol=row['Mã'];styles=[]
            for c in cols:
                css='background-color: rgba(39,158,133,.13);' if symbol==code else 'font-weight: 600;' if symbol=='Trung vị' else ''
                if c=='HẠNG' and symbol!='Trung vị' and R.number(row[c])==1:css+='color:#d7b675;font-weight:700;'
                if symbol!='Trung vị' and c not in ('Mã','HẠNG') and R.number(row[c]) is not None:
                    if kind=='points' and c in pweights:css+=score_color(row[c],pweights[c])
                    elif kind=='values' and c in mapping:
                        pkey,w=mapping[c];css+=score_color(points[symbol].get(pkey),w)
                styles.append(css)
            return styles
        sty=df.style.apply(style,axis=1).format(precision=2,na_rep='—',decimal=',',thousands='.')
        st.dataframe(sty,hide_index=True,use_container_width=True,column_config={'HẠNG':st.column_config.TextColumn('HẠNG',pinned=True,width='small'),'Mã':st.column_config.TextColumn('Mã',pinned=True)},key='peer_'+code+'_'+view)
    main=compact_columns(a,name);show(a,main,'values','compact')
    st.caption('HẠNG theo điểm FA giảm dần trong phạm vi đang xem; đồng điểm cùng hạng, thiếu điểm không xếp hạng. Không phải xếp hạng cơ hội mua.')
    st.caption('Trung vị theo từng chỉ tiêu. Màu xanh/đỏ: điểm tiêu chí ≥80%/≤30% mức tối đa. Nhấn tiêu đề cột để sắp xếp.')
    with st.expander('Toàn bộ chỉ tiêu FA ngành'):
        show(a,list(dict.fromkeys(k for r in a for k in r)),'values','full')
    with st.expander('Điểm từng tiêu chí FA (theo trọng số ngành)'):
        show(b,list(dict.fromkeys(k for r in b for k in r)),'points','scores')
        st.caption('Ô trống: chưa có dữ liệu. Điểm FA theo bộ tiêu chí hiện hành.')
    st.caption(f'Đang xem {len(results)}/{all_count} mã đủ cơ sở trong rổ {len(universe)} mã. Chỉ so sánh dữ liệu cùng cơ sở.')
