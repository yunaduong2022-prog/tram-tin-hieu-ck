"""Read-only research presentation. No alternative FA formula or inferred cash flow."""
from statistics import median
import research_data_v301 as R


def multiple(v):
    x=R.number(v)
    return x if x is not None and x>0 else None


def displayed_multiple(v):
    # The existing EOD presentation passes decimal commas (e.g. '8,34').
    import re
    if isinstance(v,str) and re.fullmatch(r'\d+,\d+',v.strip()):v=v.strip().replace(',','.')
    return multiple(v)


def fmt_ratio(v):
    return '—' if v is None else f'{v:.2f}'.replace('.',',')+'x'


def history_benchmarks(rows,asof):
    from stock_financial_history_v3063 import window
    out=[]
    for ratio in ('pe','pb'):
        for src in ('vietcap','ssi'):
            for years in (3,5):
                periods=set(window(asof,years*4))
                vals=[v for r in rows if r['period'] in periods and (v:=multiple(r.get(ratio+'_'+src))) is not None]
                if vals:out.append(dict(ratio=ratio,source=src.upper(),years=years,count=len(vals),value=median(vals) if len(vals)>=4 else None))
    return out


def comparison_rows(meta,rows,asof):
    out=[]
    for r in history_benchmarks(rows,asof):
        label='P/E' if r['ratio']=='pe' else 'P/B'; current=displayed_multiple(meta.get(label)); ref=r['value']
        # No premium/discount for a short, incomplete history or nonpositive multiple.
        gap=(current/ref-1)*100 if current is not None and ref is not None and r['count']==r['years']*4 else None
        out.append({'Chỉ tiêu':label,'Nguồn':r['source'],'Khoảng':f"{r['years']} năm",'Hiện tại':fmt_ratio(current),'Trung vị':fmt_ratio(ref),'Số kỳ':f"{r['count']}/{r['years']*4}",'Chênh lệch': '—' if gap is None else f'{gap:+.2f}%'.replace('.',',')})
    return out


def valuation_detail(rows):
    mapping={'pe_vietcap':'P/E Vietcap','pe_ssi':'P/E SSI','pb_vietcap':'P/B Vietcap','pb_ssi':'P/B SSI'}
    active=[k for k in mapping if any(multiple(r.get(k)) is not None for r in rows)]
    return [{'Kỳ báo cáo':r['period'],**({'Ngày cuối kỳ':r.get('source_date') or '—'} if any(x.get('source_date') for x in rows) else {}),**{mapping[k]:fmt_ratio(multiple(r.get(k))) for k in active}} for r in rows]


def peer_benchmarks(rows):
    # Same filtered cohort as displayed FA table; includes selected symbol.
    out=[]
    for label,aliases in [('P/E',('P/E','P/E (lần)')),('P/B',('P/B','P/B (lần)'))]:
        vals=[]
        for r in rows:
            val=next((v for k in aliases if (v:=multiple(r.get(k))) is not None),None)
            if val is not None:vals.append(val)
        if len(vals)>=2:out.append((label,median(vals),len(vals)))
    return out


def render_comparison(st,meta,rows,asof):
    import plotly.graph_objects as go
    data=comparison_rows(meta,rows,asof)
    if not data:return
    st.markdown('**So sánh với lịch sử định giá**')
    for col,(ratio,label) in zip(st.columns(2),(('pe','P/E'),('pb','P/B'))):
        with col:
            current=displayed_multiple(meta.get(label)); refs=[r for r in history_benchmarks(rows,asof) if r['ratio']==ratio and r['value'] is not None]
            labels=([label+' hiện tại'] if current is not None else [])+[f"{r['source']} · {r['years']} năm ({r['count']} kỳ)" for r in refs]
            vals=([current] if current is not None else [])+[r['value'] for r in refs]
            if vals:
                fig=go.Figure(go.Bar(x=vals,y=labels,orientation='h',marker_color=(['#d7b675'] if current is not None else [])+['#7396c2']*len(refs),text=[fmt_ratio(v) for v in vals],textposition='auto',hovertemplate='%{y}: %{x:.2f}x<extra></extra>'))
                fig.update_layout(height=max(150,40*len(vals)+45),margin=dict(l=5,r=5,t=10,b=5),yaxis=dict(autorange='reversed'),xaxis=dict(rangemode='tozero'),showlegend=False)
                st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False},key='valuation_compare_'+label)
    summary=[r for r in data if str(r['Nguồn']).upper()=='VIETCAP' and r['Khoảng']=='3 năm' and r['Chênh lệch']!='—']
    if summary:
        st.markdown('**So với trung vị Vietcap 3 năm:** '+ ' · '.join(r['Chỉ tiêu']+' '+r['Chênh lệch'] for r in summary)+'. Hệ số thấp hơn không tự chứng minh định giá hấp dẫn.')
    with st.expander('Chi tiết trung vị 3/5 năm theo nguồn'):
        st.dataframe(data,hide_index=True,use_container_width=True)
        st.caption('Trung vị các kỳ có hệ số dương, riêng từng nguồn. Chênh lệch chỉ tính khi đủ số kỳ; phương pháp EOD và báo cáo có thể khác nhau. Hệ số thấp hơn không đồng nghĩa định giá rẻ.')


def cashflow_rows(quarters):
    return [{'Quý':r['period'],'CFO (tỷ đồng)':r['cfo_vnd']/1e9 if r.get('cfo_vnd') is not None else None,'Nguồn':r['source'],'Công bố':r['published']} for r in quarters]


def render_cashflow_history(st,quarters,code):
    rows=cashflow_rows(quarters)
    if not any(r['CFO (tỷ đồng)'] is not None for r in rows):return
    import pandas as pd
    import plotly.graph_objects as go
    with st.expander('Dòng tiền kinh doanh theo quý'):
        fig=go.Figure(go.Bar(x=[r['Quý'] for r in rows],y=[r['CFO (tỷ đồng)'] for r in rows],marker_color='#7396c2'))
        fig.update_layout(height=200,margin=dict(l=5,r=5,t=5,b=5),xaxis=dict(type='category'),showlegend=False)
        st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False},key='cfo_history_'+code)
        st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
        st.caption('BCTC hợp nhất đã đối chiếu, quý riêng. Chưa có CAPEX cùng cơ sở để tính FCF.')
