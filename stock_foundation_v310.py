"""Research presentation helpers; no scoring or signal rules are changed."""
from math import isfinite
from html import escape


def number(value):
    try:
        if isinstance(value,bool):return None
        v=float(value)
        return v if isfinite(v) else None
    except (TypeError,ValueError,OverflowError):return None


def fmt_vn(value,decimals=2,signed=False):
    v=number(value)
    if v is None:return '—'
    if v==0:v=0.0
    return format(v,('+' if signed else '')+f',.{decimals}f').translate(str.maketrans(',.','.,'))


def rs_description(rs,ma):
    rs,ma=number(rs),number(ma)
    if rs is None:return 'Chưa đủ RS'
    level='Mạnh hơn từ đầu vùng xem' if rs>100 else 'Yếu hơn từ đầu vùng xem' if rs<100 else 'Ngang từ đầu vùng xem'
    trend='' if ma is None else (' · RS trên MA20' if rs>ma else ' · RS dưới MA20' if rs<ma else ' · RS bằng MA20')
    return level+trend


def scenario(a):
    if not a.get('enough') or not a.get('fc'):return []
    fc=a['fc'];lo,hi=number(fc.get('lo')),number(fc.get('hi'))
    if lo is None or hi is None:return []
    return [('Vùng giá dự kiến',fmt_vn(min(lo,hi),1)+'–'+fmt_vn(max(lo,hi),1)),('Mức vô hiệu',fmt_vn(fc.get('sl'),1)),('Mục tiêu 1',fmt_vn(fc.get('t1'),1)),('Mục tiêu 2',fmt_vn(fc.get('t2'),1))]


def summary(st,conc,a,frames,tf):
    """Existing multi-frame verdict and existing forecast, clearly distinct."""
    st.caption('Kết luận kỹ thuật · D/W/M')
    if conc:
        color={'green':'#24a66e','red':'#df6376','amber':'#d6a341','gray':'#8995a5'}.get(conc.get('kind'),'#8995a5')
        st.markdown(f'<div style="font-size:1.45rem;font-weight:800;color:{color}">{escape(str(conc["verdict"]))}</div>',unsafe_allow_html=True)
        st.caption(str(conc.get('text','')))
        st.caption('Điểm đa khung: '+fmt_vn(conc.get('score'),0)+' / 100 (−100 đến +100)')
        dirs=[frames[t].get('dir') for t in ('D','W','M') if frames.get(t,{}).get('enough')]
        if len(set(dirs))>1:st.caption('Các khung thời gian chưa đồng thuận.')
    else:st.caption('Chưa đủ dữ liệu đa khung.')
    items=scenario(a)
    if items:
        from stock_profile_ui_v3062 import facts_html
        st.caption('Kịch bản dự báo · '+str(tf)+' · chưa phải tín hiệu vào lệnh; R:R theo mô hình 1:2 / 1:3')
        st.html(facts_html(items))


def annual_cfo(row):
    if 'tỷ đồng' not in str(row.get('Đơn vị CFO','')).lower() or not str(row.get('Nguồn CFO 2023–2025','')).strip():return []
    return [(str(y),v) for y in (2023,2024,2025) if (v:=number(row.get(f'CFO {y}'))) is not None]


def render_annual_cfo(st,row,quality,code):
    rows=annual_cfo(row)
    if not rows:return
    import plotly.graph_objects as go
    # Annual observations and trailing period are labelled separately; no 2026 FY inference.
    if quality and number(quality.get('cfo')) is not None:
        rows.append(('TTM · '+str(quality['period']),quality['cfo']))
    fig=go.Figure(go.Bar(x=[k for k,v in rows],y=[v for k,v in rows],text=[fmt_vn(v,1) for k,v in rows],textposition='outside',cliponaxis=False,marker_color=['#e36376' if v<0 else '#d7b675' if k.startswith('TTM ·') else '#299e85' for k,v in rows],marker_pattern_shape=['/' if k.startswith('TTM ·') else '' for k,v in rows],hovertemplate='%{x}: %{text} tỷ đồng<extra></extra>'))
    fig.update_layout(height=255,margin=dict(l=5,r=5,t=32,b=22),showlegend=False,separators=',.',xaxis=dict(type='category'),yaxis=dict(title='Tỷ đồng',range=[min(0,min(v for _,v in rows))-max(1,max(abs(v) for _,v in rows))*.18,max(0,max(v for _,v in rows))+max(1,max(abs(v) for _,v in rows))*.18]))
    st.markdown('**Dòng tiền kinh doanh theo năm**')
    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False},key='min310_cfo_'+code)
    st.caption('Nguồn: '+str(row['Nguồn CFO 2023–2025'])+' · Cột gạch chéo: TTM (4 quý gần nhất), không phải cả năm; đỏ: CFO âm. Chưa đối chiếu BCTC gốc.')


def cashflow_warning(q):
    if not q:return None
    c,p=number(q.get('cfo')),number(q.get('profit'))
    if c is not None and p is not None and c<0<p:
        return 'LNST hợp nhất dương nhưng CFO âm. Cần đối chiếu biến động vốn lưu động, khoản phải thu và tồn kho; riêng doanh nghiệp phát triển dự án cần xem thêm chi phí đầu tư và tiến độ thu tiền. Không kết luận khả năng thanh toán chỉ từ tỷ lệ này.'
    return None
