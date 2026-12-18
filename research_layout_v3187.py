"""Read-only PHR layout helpers. No data-provider or scoring changes."""
from datetime import date
from html import escape
import math
import re

CSS = '''<style>
.phr-research .v3187-business-grid{display:grid;grid-template-columns:minmax(0,35fr) minmax(0,65fr);gap:14px;align-items:start;margin:14px 0}
.phr-research .v3187-business-grid .tbl{margin-top:0!important}
.phr-research .v3187-business-grid td:last-child,.phr-research .v3187-business-grid th:last-child{text-align:left}
.phr-research .v3187-land{display:grid;grid-template-columns: minmax(100px,1fr) minmax(0,1.1fr);gap:10px;align-items:center}
.phr-research .v3187-donut{width:100%;max-width:150px;aspect-ratio:1;border-radius:50%;display:grid;place-items:center;margin:auto;background:conic-gradient(var(--phr-green) 0 33.3333%,var(--phr-blue) 33.3333% 100%)}
.phr-research .v3187-donut-center{width:68%;aspect-ratio:1;border-radius:50%;background:var(--phr-panel);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.phr-research .v3187-land-legend .mini{display:block}.phr-research .v3187-land-legend b{display:block;margin:2px 0 8px}
.phr-research .v3187-detail{background:var(--phr-panel);border:1px solid var(--phr-line);border-radius:9px;padding:10px;min-width:0}
.phr-research .v3187-detail .tbl{margin:0 0 8px!important;overflow-x:auto}.phr-research .v3187-detail table{min-width:440px}
.phr-research .v3187-detail td,.phr-research .v3187-detail th{white-space:normal;overflow-wrap:normal}
.phr-research .v3187-target-range{margin-top:12px}.phr-research .v3187-range-track{height:8px;position:relative;border-radius:8px;background:var(--phr-line);margin:12px 0}.phr-research .v3187-range-band{position:absolute;height:100%;border-radius:8px;background:var(--phr-blue);opacity:.75}.phr-research .v3187-range-point{position:absolute;top:-5px;height:18px;width:2px;background:var(--phr-text)}
.phr-research .v3187-range-labels{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}
:is(.st-key-min3187_financial_grid,.st-key-min3187_broker_grid) [data-testid="stHorizontalBlock"]{gap:14px;align-items:stretch}
:is(.st-key-min3187_financial_grid,.st-key-min3187_broker_grid) [data-testid="stColumn"]{min-width:0}
@media(max-width:1000px){.phr-research .v3187-business-grid{grid-template-columns:1fr}:is(.st-key-min3187_financial_grid,.st-key-min3187_broker_grid) [data-testid="stHorizontalBlock"]{flex-direction:column!important}:is(.st-key-min3187_financial_grid,.st-key-min3187_broker_grid) [data-testid="stColumn"]{width:100%!important;flex:1 1 auto!important}}
@media(max-width:620px){.phr-research .v3187-land{grid-template-columns:1fr}.phr-research .v3187-land-legend{text-align:center}}
</style>'''
NEWS_CSS='''<style>.min3187-news-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:stretch}.min3187-news-grid .min3186-news-card{margin:0!important;min-width:0;overflow-wrap:anywhere;box-sizing:border-box;height:100%}.min3187-news-grid a:focus-visible{outline:2px solid #16846e;outline-offset:2px}@media(max-width:800px){.min3187-news-grid{grid-template-columns:1fr}}</style>'''


def news_grid(cards):
    return NEWS_CSS+'<div class="min3187-news-grid">'+''.join(cards)+'</div>'


def business_layout(s):
    # Snapshot ratios are only used if the three existing source values match.
    if not all(v in s for v in ('~15.000 ha','~5.000 ha','~10.000 ha','Duy trì ~33,3%','Dự kiến chuyển đổi ~66,7%')):return s
    pattern=r'(<div class="tbl" style="margin-top:12px"><table>.*?</table></div>)(<div class="sub" style="margin-top:10px"><h3>Quỹ đất &amp; tiến độ.*?</h3>)(.*?)(<div class="tbl"><table>.*?</table></div>)(<p class="mini">Nguồn diện tích/quyền lợi:.*?</p>)</div></section>'
    m=re.search(pattern,s,re.S)
    if not m:return s
    # Preserve project table, full rights table, citations and all qualifications.
    provenance=re.search(r'<p class="mini">Kế hoạch nhiều mục đích.*?</p>',m[3],re.S)
    if not provenance:return s
    land='''<div class="sub"><h3>Cơ cấu quỹ đất · ước tính</h3><div class="v3187-land"><div class="v3187-donut" role="img" aria-label="Khoảng 33,3% duy trì, 66,7% dự kiến chuyển đổi"><div class="v3187-donut-center"><b class="metric">~15.000</b><span class="mini">ha cao su tại Việt Nam</span></div></div><div class="v3187-land-legend"><span class="mini">Dự kiến duy trì · 33,3%</span><b class="biz-positive">~5.000 ha</b><span class="mini">Dự kiến chuyển đổi (tự tính) · 66,7%</span><b class="biz-blue">~10.000 ha</b></div></div>'''+provenance[0]+'</div>'
    return s[:m.start()]+'<div class="v3187-business-grid">'+land+'<div class="sub"><h3>Tiến độ &amp; động lực tăng trưởng</h3>'+m[1]+'</div></div>'+m[2]+m[4]+m[5]+'</div></section>'+s[m.end():]


def split_section(s):
    """Keep unique original anchor and heading above side-by-side content."""
    m=re.search(r'<div class="tbl"[^>]*><table>',s)
    if not m or not s.endswith('</section>'):raise ValueError('Unexpected research table layout')
    return s[:m.start()]+'</section>',s[m.start():-len('</section>')]


def detail_html(body):
    return '<div class="v3187-detail">'+body+'</div>'


def _number(v):
    return f'{v:,.0f}'.replace(',','.')


def broker_layout(s,price,day):
    """Only use reported targets; keep original forecast and missing cells."""
    head,body=split_section(s)
    table=re.search(r'<table>.*?</table>',body,re.S)
    if table is None:raise ValueError('Missing broker table')
    rows=re.findall(r'<tr>(.*?)</tr>',table[0],re.S)
    cells=[re.findall(r'<t[dh](?:\s[^>]*)?>.*?</t[dh]>',r,re.S) for r in rows]
    if not cells or any(len(r)!=7 for r in cells):raise ValueError('Unexpected broker table columns')
    plain=lambda cell:re.sub(r'<[^>]+>','',cell).strip()
    targets=[]; buys=0
    for r in cells[1:]:
        t=plain(r[2]).replace('.','');buys+=plain(r[1])=='MUA'
        if t.isdigit() and int(t)>0:targets.append(int(t))
    try:
        price=float(price)
        if not math.isfinite(price) or price<=0 or date.fromisoformat(str(day)[:10])<date(2026,12,16):raise ValueError()
    except (ValueError,TypeError,OverflowError):price=None
    mean=sum(targets)/len(targets) if targets else None
    gap=f'{(mean/price-1)*100:+.1f}%'.replace('.',',') if mean is not None and price is not None else '—'
    items=[('Giá EOD (đ/cp)',_number(price) if price is not None else '—',str(day)[:10] if price is not None else 'Chưa có giá phù hợp'),('Giá mục tiêu TB (đ/cp)',_number(mean) if mean is not None else '—',f'{len(targets)} báo cáo có giá mục tiêu'),('Chênh lệch giá TB',gap,'Không phải lợi nhuận cam kết'),('Khuyến nghị MUA',f'{buys}/{len(cells)-1}','Nhãn nguồn WiData')]
    kpis='<div class="grid g4">'+''.join('<div class="sub"><div class="mini">'+escape(k)+'</div><div class="metric">'+escape(v)+'</div><div class="mini">'+escape(n)+'</div></div>' for k,v,n in items)+'</div>'
    head=head[:-len('</section>')]+kpis+'</section>'
    def make(indices):
        return '<table><thead><tr>'+''.join(cells[0][i] for i in indices)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(r[i] for i in indices)+'</tr>' for r in cells[1:])+'</tbody></table>'
    # Keep both complete sets of columns, including report date, original recommendation and missing forecast cells.
    body=body[:table.start()]+make((0,1,2,3))+'</div><h3>LNST dự phóng · tỷ đồng</h3><div class="tbl">'+make((0,4,5,6))+body[table.end():]
    band=''
    if targets:
        low,high=min(targets),max(targets); vals=targets+([price] if price is not None else [])
        a,b=min(vals),max(vals); pad=max((b-a)*.08,1);a-=pad;b+=pad
        pos=lambda v:100*(v-a)/(b-a)
        band=f'<div class="v3187-target-range"><h3>Vùng giá mục tiêu CTCK</h3><div class="v3187-range-track" role="img" aria-label="Vùng giá mục tiêu {_number(low)} đến {_number(high)} đồng"><span class="v3187-range-band" style="left:{pos(low):.3f}%;width:{pos(high)-pos(low):.3f}%"></span>'
        if price is not None:band+=f'<span class="v3187-range-point" style="left:{pos(price):.3f}%"></span>'
        band+=f'<span class="v3187-range-point" style="left:{pos(mean):.3f}%;background:var(--phr-green)" title="Trung bình"></span>'
        band+=f'</div><div class="v3187-range-labels mini"><span>Giá EOD: {_number(price) if price is not None else "—"}</span><span>Mục tiêu: {_number(low)}–{_number(high)} đ</span><span>TB: {_number(mean)} đ</span></div><p class="mini">Chỉ tính báo cáo có giá mục tiêu; không phải định giá riêng của MIN Trading.</p></div>'
    return head,body,band


def flow_kpis(assessment,dark):
    bg,border,fg,muted,green,red=('#253243','#39495B','#F1F5F9','#B4C2D2','#53D6AB','#FF8995') if dark else ('#FFFFFF','#DCE4E1','#14243D','#526479','#00804B','#C92332')
    cards=[]
    for label,v in zip(('Phiên gần nhất có dữ liệu','10 phiên liền kề','20 phiên liền kề'),assessment['values']):
        txt='—' if v is None else f'{v/1e9:+,.2f}'.translate(str.maketrans(',.','.,'))+' tỷ' if v else '0,00 tỷ'
        status='Chưa đủ dữ liệu' if v is None else 'Mua ròng' if v>0 else 'Bán ròng' if v<0 else 'Cân bằng'
        tone=muted if v is None or v==0 else green if v>0 else red
        cards.append(f'<div style="background:{bg};border:1px solid {border};border-radius:8px;padding:10px;min-width:0"><div style="font-size:12px;color:{muted}">{label}</div><b style="font-size:20px;color:{tone}">{txt}</b><div style="font-size:12px;color:{fg}">{status}</div></div>')
    return '<style>.min3187-flow-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:6px 0 10px}@media(max-width:620px){.min3187-flow-grid{grid-template-columns:1fr}}</style><div class="min3187-flow-grid">'+''.join(cards)+'</div>'
