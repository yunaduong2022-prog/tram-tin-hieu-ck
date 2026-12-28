"""HOSE presentation rollout: existing provider catalog and dated local archive only.
Never changes listing status, the trading universe, source collectors or FA/TA.
"""
from datetime import datetime, date, timedelta, timezone
from pathlib import Path
from decimal import Decimal
from html import escape
import re

ROOT=Path(__file__).resolve().parent
MAX_AGE_DAYS=7

def catalog(root=ROOT,asof=None):
    from hose_public_v3310 import load_catalog
    day=asof or datetime.now(timezone(timedelta(hours=7))).date()
    if not isinstance(day,date) or isinstance(day,datetime):return None
    folder=Path(root)/'data'/'hose_public_v3310'/'catalog'
    for p in sorted(folder.glob('????-??-??.json'),reverse=True):
        try:observed=date.fromisoformat(p.stem)
        except ValueError:continue
        if not 0<=(day-observed).days<=MAX_AGE_DAYS:continue
        # Only latest dated candidate; fail closed on corruption (do not resurrect old memberships).
        return load_catalog(root,p.stem)
    return None

def eligible(code,root=ROOT,asof=None):
    code=str(code).strip().upper()
    if not re.fullmatch(r'[A-Z][A-Z0-9]{2}',code):return False
    x=catalog(root,asof)
    # Official dated transfer evidence can enable research without a public SSI catalog.
    # This does not assert that a stock traded or change index membership.
    from listing_transfer_20261228 import CODES, CUTOVER
    from security_master import evidence
    day=asof or datetime.now(timezone(timedelta(hours=7))).date()
    if code in CODES and day.isoformat()>=CUTOVER:
        r=evidence(Path(root)/'data',day.isoformat()).get(code)
        return bool(r and r.get('exchange')=='HOSE' and r.get('security_type')=='stock')
    return bool(x and code in x['stocks'])

def archive_series(rows,asof):
    """Existing validated source_rows contract: separate parent/consolidated profit; VND to bn."""
    from financial_easy_read_v3318 import quarter,number
    from stock_financial_history_v3063 import period_end
    names={'revenue':'revenue_vnd','parent_profit':'parent_profit_vnd','consolidated_profit':'profit_vnd'}
    out={k:{} for k in names};seen={};bad=set();dates={}
    for r in rows:
        q=quarter(r.get('period',''))
        try:pub=date.fromisoformat(r['published'])
        except (ValueError,TypeError,KeyError):continue
        if not q or not period_end(*q)<=pub<=asof:continue
        vals=tuple(number(r.get(k)) for k in names.values())
        if all(x is None for x in vals):continue
        item=(pub,vals)
        if q in seen and seen[q]!=item:bad.add(q)
        seen[q]=item
    if not seen:return out,dates
    last=max(seen)
    from financial_premium_v3318f1b import shift
    for q,(pub,vals) in seen.items():
        if q in bad or q<shift(last,-11):continue
        dates[q]=pub.isoformat()
        for k,v in zip(names,vals):
            if v is not None:out[k][q]=v/Decimal(10**9)
    return out,dates

def render_archive(st,code,rows,asof,dark=True):
    """Premium visual fallback for published archive, not a verified full R2 report."""
    import financial_premium_v3318f1b as P
    from stock_research_presentation_v3318f3e1b import _wrap,_cards
    from plotly import graph_objects as go
    data,dates=archive_series(rows,asof)
    if not dates:return False
    st.caption('Vietcap · lịch sử lưu trữ theo mã · '+P.period_label(min(dates),'Quý')+'–'+P.period_label(max(dates),'Quý')+' · công bố gần nhất '+max(dates.values())+' · chưa đối chiếu toàn bộ BCTC gốc. Không phải bộ BCTC R2 đã xác minh.')
    mode=st.radio('Kỳ biểu đồ tài chính',P.MODES,horizontal=True,key='min_f3e2_archive_period_'+code)
    d,ends=P.aggregate(data,mode)
    if not ends:st.info('Chưa đủ kỳ cho biểu đồ.');return True
    q=ends[-1];qs=ends[-8:];pal=P.COLORS[bool(dark)]
    labels={'revenue':'Doanh thu theo nguồn','parent_profit':'LNST cổ đông mẹ','consolidated_profit':'LNST hợp nhất'}
    cards=[]
    for k in labels:
        v=d[k].get(q);chg=P.delta(d[k],q)
        cards.append((labels[k]+' · '+P.period_label(q,mode),'<b style="font-size:21px">'+P.fmt(v)+(' tỷ' if v is not None else '')+'</b><small>'+P.signed_pct(chg)+' YoY</small>'))
    st.html(_wrap(_cards(cards),dark))
    with st.container(border=True):
        st.markdown('**Doanh thu & lợi nhuận sau thuế cổ đông mẹ**')
        fig=go.Figure()
        for k,c in [('revenue','blue'),('parent_profit','green')]:
            vals=[d[k].get(q) for q in qs]
            fig.add_bar(x=[P.period_label(q,mode) for q in qs],y=[float(v) if v is not None else None for v in vals],name=labels[k],marker_color=pal[c],customdata=[P.fmt(v) for v in vals],hovertemplate='%{x}: %{customdata} tỷ<extra>%{fullData.name}</extra>')
        fig.update_layout(height=320,barmode='group',paper_bgcolor=pal['panel'],plot_bgcolor=pal['panel'],font=dict(color=pal['text']),margin=dict(l=12,r=10,t=18,b=15),legend=dict(orientation='h',y=-.22),yaxis=dict(title='Tỷ đồng',gridcolor=pal['line'],zeroline=True),xaxis=dict(type='category'))
        st.plotly_chart(fig,theme=None,use_container_width=True,key='min_f3e2_archive_chart_'+code,config={'displaylogo':False})
    st.caption('Năm/TTM chỉ cộng đủ bốn quý riêng liên tiếp; thiếu không phải 0. LNST mẹ và hợp nhất không cộng với nhau. Chưa có bộ tài sản, nguồn vốn, chi phí và LCTT R2 đủ điều kiện cho giao diện này; dữ liệu nguồn cũ vẫn được trình bày riêng bên dưới nếu có.')
    return True

RISKS={
 'kcn':(('Nhu cầu thuê đất','FDI, tỷ lệ lấp đầy, hợp đồng mới.'),('Pháp lý & quỹ đất','Phê duyệt, bàn giao đất, hạ tầng.')),
 'housing':(('Pháp lý & dự án','Tiến độ mở bán, phê duyệt và bàn giao.'),('Sức mua & dòng tiền','Doanh số, thu tiền, tín dụng mua nhà.')),
 'bank':(('Chất lượng tín dụng','Nợ xấu, dự phòng và tăng trưởng tín dụng.'),('Biên lãi & thanh khoản','NIM, CASA, nguồn vốn và thanh khoản.')),
 'broker':(('Thanh khoản thị trường','Môi giới, margin, khả năng huy động vốn.'),('Danh mục tài sản','Biến động tự doanh và chất lượng khoản cho vay.')),
 'insurance':(('Nghiệp vụ bảo hiểm','Bồi thường, dự phòng, tái bảo hiểm.'),('Danh mục đầu tư','Lãi suất, kỳ hạn và chất lượng tài sản.')),
 'retail':(('Sức mua','Doanh thu cùng cửa hàng, nhu cầu tiêu dùng.'),('Hàng tồn kho','Vòng quay, giảm giá và hiệu quả từng chuỗi.')),
 'technology':(('Nhu cầu & hợp đồng','Đơn hàng, thị trường và mức độ tập trung khách hàng.'),('Chi phí & tỷ giá','Nhân sự, biên lợi nhuận, ngoại tệ.')),
 'manufacturing':(('Giá bán & nhu cầu','Sản lượng, công suất, đơn hàng.'),('Nguyên liệu & chi phí','Giá đầu vào, năng lượng, biên lợi nhuận.')),
 'energy':(('Giá & sản lượng','Giá bán, nhu cầu, vận hành và công suất.'),('Đầu tư & điều kiện vận hành','Tiến độ dự án, nguồn đầu vào và quy định liên quan.')),
 'logistics':(('Sản lượng & cước phí','Lưu lượng hàng, giá dịch vụ, công suất.'),('Chi phí vận hành','Nhiên liệu, đầu tư và cạnh tranh.')),
}

def sector_risks(code,groups):
    from stock_research_dashboard_v3064 import sector_key
    key=sector_key(code,groups)
    labels=' '.join(k.casefold() for k,v in groups.items() if code in v)
    if not key:
        if 'bảo hiểm' in labels:key='insurance'
        elif any(t in labels for t in ('điện','dầu khí','năng lượng')):key='energy'
        elif any(t in labels for t in ('cảng','vận tải','logistics')):key='logistics'
        elif any(t in labels for t in ('hóa chất','hoá chất','thực phẩm','cao su','vật liệu')):key='manufacturing'
    specific=RISKS.get(key, (('Hoạt động kinh doanh','Nhu cầu, cạnh tranh, doanh thu và biên lợi nhuận.'),))
    return specific+(('Nguồn vốn & dòng tiền','Khả năng thanh toán, kỳ hạn nợ và dòng tiền.'),('Công bố & quản trị','Chất lượng thông tin, giao dịch liên quan và thay đổi chính sách.'))
