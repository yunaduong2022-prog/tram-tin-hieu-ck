"""PHR presentation helpers. Financial snapshot is dated; no FA inputs are changed."""
from html import escape
from datetime import date
from decimal import Decimal
import re

SHARES = 243_897_799
TRADE_DAY = '2026-11-02'
CONFIRMED_DAY = '2026-12-17'
HOSE = 'https://staticfile.hsx.vn/Uploads/UploadDocuments/2508345/20261026%20-%20PHR%20-%20TB%20vv%20giao%20dich%20cp%20thay%20doi%20niem%20yet.pdf'
VSDC = 'https://vsdc.vn/vi/s-detail/781'
COLORS = ('#82aaff','#4bd4a4','#e9bb70')
CSS = '''<style>
.phr-research .tile{padding:9px 12px}.phr-research .big{font-size:20px}
.phr-research .vchart{display:flex;align-items:stretch;gap:8px;overflow-x:auto;padding:12px 0 5px}
.phr-research .vgroup{min-width:50px;flex:1;text-align:center;font-size:11px}
.phr-research .vbars{height:150px;display:flex;align-items:flex-end;justify-content:center;gap:4px;border-bottom:1px solid #8994a055;background:repeating-linear-gradient(to top,transparent 0,transparent 36px,#8994a025 37px,transparent 38px)}
.phr-research .vbar{width:27%;max-width:32px;min-width:9px;border-radius:3px 3px 0 0;position:relative}
.phr-research .vlabel{font-size:10px;display:block;text-align:center;margin-top:5px;overflow-wrap:anywhere}
.phr-research .vlegend{display:flex;flex-wrap:wrap;gap:12px;font-size:11px}
.phr-research .project-status{color:var(--amber);font-size:11px}
/* Scope sticky nav to PHR only. The Streamlit wrapper is the scroll item. */
body:has(#phr-snapshot-top) [data-testid="stElementContainer"]:has(nav.min311-nav){position:sticky;top:3.75rem;z-index:10;background:var(--background-color,#141922);padding:4px 0}
body:has(#phr-snapshot-top) nav.min311-nav{background:var(--background-color,#141922);padding:8px 6px;border-bottom:1px solid #8994a044}
body:has(#phr-snapshot-top) [id^="min311-"],body:has(#phr-snapshot-top) [id^="phr-snapshot-"]{scroll-margin-top:125px!important}
</style>'''

def official_cap(price_vnd, day):
    """Official quantity verified through 17 Dec; do not apply to pre-listing dates."""
    try:
        d=date.fromisoformat(str(day)[:10]).isoformat(); p=Decimal(str(price_vnd))
        if not p.is_finite() or p<=0 or not TRADE_DAY<=d<=CONFIRMED_DAY:return None
        return float(p*SHARES/Decimal(10**9))
    except (ValueError,TypeError,ArithmeticError):return None

def vn(n):
    if n is None:return '—'
    return f'{n:,.1f}'.replace(',','_').replace('.',',').replace('_','.')

def quarter_rows(html):
    pattern=r'<div class="phr-bar-row"><b>(Q[1-4]/\d{2})</b><div><div class="phr-track"><i[^>]*></i><span>([\d,]+)</span></div><div class="phr-track"><i[^>]*></i><span>([\d,]+)</span></div></div></div>'
    rows=[(q,Decimal(a.replace(',','.')),Decimal(b.replace(',','.'))) for q,a,b in re.findall(pattern,html)]
    if len(rows)!=8 or len({r[0] for r in rows})!=8:raise ValueError('Unexpected snapshot quarter data')
    ordinal=lambda q: int(q[3:])*4+int(q[1])-1
    if any(ordinal(b[0])-ordinal(a[0])!=1 for a,b in zip(rows,rows[1:])):raise ValueError('Non-contiguous quarters')
    return rows

def periods(rows, mode):
    if mode=='Quý':return rows
    if mode=='Năm':
        years=sorted({q[3:] for q,*_ in rows}); result=[]
        for y in years:
            a=[r for r in rows if r[0][3:]==y]
            if len(a)==4:result.append(('20'+y,sum(r[1] for r in a),sum(r[2] for r in a)))
        return result
    if mode=='TTM':return [(r[0],sum(v[1] for v in rows[i-3:i+1]),sum(v[2] for v in rows[i-3:i+1])) for i,r in enumerate(rows) if i>=3]
    raise ValueError('Unsupported period')

def columns(rows, labels):
    maximum=max((float(x) for r in rows for x in r[1:] if x is not None),default=1) or 1
    groups=[]
    for name,*vals in rows:
        bars=[]
        for i,x in enumerate(vals):
            if x is None:bars.append('<span class="vbar" title="Chưa có dữ liệu">—</span>');continue
            h=max(0,float(x)/maximum*100)
            bars.append(f'<span class="vbar" role="img" aria-label="{escape(labels[i])}: {vn(x)}" title="{escape(labels[i])}: {vn(x)}" style="height:{h:.3f}%;background:{COLORS[i]}"></span>')
        groups.append(f'<div class="vgroup"><div class="vbars">{"".join(bars)}</div><b>{escape(name)}</b><span class="vlabel">{" / ".join(vn(x) for x in vals)}</span></div>')
    legend=''.join(f'<span><b style="color:{COLORS[i]}">■</b> {escape(x)}</span>' for i,x in enumerate(labels))
    return '<div class="vchart">'+''.join(groups)+'</div><div class="vlegend">'+legend+'</div>'

def earnings_chart(html, mode):
    data=periods(quarter_rows(html),mode)
    chart=columns(data,('Doanh thu','LNST mẹ'))
    sub='Tỷ đồng · '+('Chỉ năm đủ 4 quý (2025)' if mode=='Năm' else 'Tổng 4 quý liên tiếp, cuối kỳ ghi trên trục' if mode=='TTM' else '8 quý liên tiếp')
    old=re.search(r'<h3>Doanh thu &amp; LNST mẹ · 8 quý</h3><div class="phr-bars">.*?(?=</div><div class="sub"><h3>9 tháng)',html,re.S)
    if old is None:raise ValueError('Unexpected earnings chart markup')
    return html[:old.start()]+'<h3>Doanh thu &amp; LNST mẹ · '+escape(mode)+'</h3>'+chart+'<div class="mini">'+sub+'</div>'+html[old.end():]

def append_section(html, content):
    if not html.endswith('</section>'):raise ValueError('Unexpected section')
    return html[:-10]+content+'</section>'

def project_tracker(html):
    # Only existing snapshot evidence. Unknown quantitative items are not zeros.
    return append_section(html,'''<div class="sub" style="margin-top:10px"><h3>Quỹ đất &amp; tiến độ · theo công bố tại ĐHCĐ 28/05/2026 và CTCK</h3><div class="grid g3"><div class="sub"><span class="mini">Đất cao su tại Việt Nam</span><b class="metric">~15.000 ha</b></div><div class="sub"><span class="mini">Dự kiến duy trì dài hạn</span><b class="metric">~5.000 ha</b></div><div class="sub"><span class="mini">Dự kiến chuyển đổi (tự tính)</span><b class="metric">~10.000 ha</b></div></div><p class="mini">Kế hoạch nhiều mục đích, không phải toàn bộ đất KCN đã phê duyệt. Nguồn: <a href="https://www.vietcap.com.vn/trung-tam-phan-tich/phr-ky-vong-thu-nhap-den-bu-lon-tu-bac-tan-uyen-1-va-vsip-iii-trong-giai-doan-2026-27-bao-cao-dhcd" target="_blank" rel="noopener">Vietcap 28/05/2026</a>.</p><div class="tbl"><table><thead><tr><th>Dự án</th><th>Diện tích dự án (ha)</th><th>Tỷ lệ sở hữu / quyền lợi</th><th>Bồi thường dự kiến (tỷ)</th><th>Đã ghi nhận (tỷ)</th><th>Đã thu (tỷ)</th><th>Còn phải thu (tỷ)</th></tr></thead><tbody><tr><td>VSIP III</td><td>—</td><td>20% LN gộp (VDSC)</td><td>2.100 (kế hoạch 2026–27, tháng 5)</td><td>—</td><td>—</td><td>—</td></tr><tr><td>Bắc Tân Uyên 1</td><td>~786 (VDSC)</td><td>—</td><td>&gt;1.400 (kế hoạch tháng 5)</td><td>—</td><td>—</td><td>—</td></tr><tr><td>Nam Tân Uyên</td><td>—</td><td>32,85%</td><td>—</td><td>—</td><td>—</td><td>—</td></tr><tr><td>Tân Lập 1</td><td>200 (Vietcap)</td><td>—</td><td>—</td><td>—</td><td>—</td><td>—</td></tr></tbody></table></div><p class="mini">Nguồn diện tích/quyền lợi: <a href="https://www.vdsc.com.vn/data/api/app/file-storage/e497072f-010e-48f2-0258-08de6249bd9a/BCCL%202026_KCN_Final.pdf?downloadFrom=ManagementReport-10147#page=24" target="_blank" rel="noopener">VDSC chiến lược 2026, tr.24</a>; kế hoạch thu nhập theo Vietcap 28/05/2026, không cập nhật thành số dư hiện tại. —: chưa xác minh. 3.550 tỷ là dự báo tổng hai dự án của FPTS, không phải số phải thu. Không quy đổi trạng thái pháp lý thành % tiến độ.</p></div>''')

def broker_chart(html):
    return append_section(html,'<div class="sub" style="margin-top:10px"><h3>LNST dự phóng · theo từng CTCK</h3>'+columns([('2026F',1598,1397,1589),('2027F',1947,499,1852),('2028F',481,559,None)],('FPTS','TCBS','BSC'))+'<div class="mini">Tỷ đồng · nguồn WiData 16/12; chưa đối chiếu phạm vi LNST từng báo cáo gốc. BSC 2028 chưa có dữ liệu.</div></div>')

def cash_history(html):
    return append_section(html,'<div class="sub" style="margin-top:10px"><h3>Dòng tiền kinh doanh · 9 tháng cùng kỳ</h3>'+columns([('9T2025',474.7),('9T2026',223.2)],('CFO',))+'<div class="mini">Tỷ đồng · cộng 3 quý theo snapshot. Chưa có chuỗi tiền mặt/nợ vay từng quý đã xác minh; không nội suy.</div></div>')

def peer_rows(peers, allowed):
    from research_data_v301 import clean
    subset=[x for x in peers if x.get('Mã') in set(allowed)|{'PHR'}]
    subset.sort(key=lambda x:(x['Mã']!='PHR',x['Mã']))
    keys=['Mã','P/E','P/B','Điểm FA']
    if any(clean(x.get('ROE')) for x in subset):keys.insert(1,'ROE')
    return [{k:x.get(k) for k in keys} for x in subset]

def summary_html(summary,day=None,price=None):
    summary=summary.replace('PHR · Tổng quan nghiên cứu','PHR · Tổng quan nghiên cứu V3.1.7.1')
    summary=summary.replace('Định giá tham khảo, chưa đối chiếu đầy đủ với nguồn FA.','P/E, P/B, ROE: tham khảo WiData; vốn hóa ngày 16/12 đã đối chiếu HOSE/VSDC.')
    summary=summary.replace('LNST mẹ Q3 · +64,4% YoY','LNST mẹ Q3 · +64,4% YoY').replace('Lợi nhuận khác / LNTT Q3','LN khác / LNTT Q3 · Biên gộp 15,31%')
    summary=summary.replace('Vốn hóa · ROE TTM 24,15%','Vốn hóa EOD 16/12 · HOSE/VSDC · ROE TTM 24,15% (WiData)')
    return CSS+summary
