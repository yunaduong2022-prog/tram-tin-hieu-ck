"""PHR presentation helpers. Inputs are existing archived data; no provider/scoring changes."""
from html import escape
from research_ui_v3197 import CSS as refinement_css, compact_cash_panel, merge_broker_tables, risk_status
import re, math

CSS='''<style>
.phr-research .v3187-business-grid{align-items:stretch}
.phr-research .v3187-business-grid td:nth-child(2),.phr-research .v3187-business-grid th:nth-child(2){text-align:left}
.phr-research .v3187-donut{max-width:172px;min-width:116px}
.phr-research .v3187-donut-center{width:73%;padding:5px;box-sizing:border-box}
.phr-research .v3187-donut-center .mini{font-size:10px;line-height:1.15;max-width:90%;text-align:center}
.phr-research .v3188-profit-share{display:flex;justify-content:center;align-items:center;font-size:12px;font-weight:750;white-space:nowrap;overflow:hidden;color:#302313}
.phr-research .v3188-cfo-bars{display:grid;gap:7px;margin:12px 0}
.phr-research .v3188-cfo-row{display:grid;grid-template-columns:66px minmax(0,1fr) 80px;align-items:center;gap:8px;font-size:12px}
.phr-research .v3188-cfo-track{background:var(--phr-line);height:14px;border-radius:4px;overflow:hidden}
.phr-research .v3188-cfo-fill{height:100%;background:var(--phr-blue);border-radius:4px}
.phr-research .v3188-cfo-row:nth-child(2) .v3188-cfo-fill{background:var(--phr-red)}
.phr-research .v3188-confirm{margin-top:12px}.phr-research .v3188-confirm td{text-align:left!important;white-space:normal}
.phr-research .v3188-broker-fpts{color:var(--phr-blue)}.phr-research .v3188-broker-tcbs{color:var(--phr-green)}.phr-research .v3188-broker-bsc{color:var(--phr-gold)}
.phr-research .v3187-target-range{margin-top:12px}
.vi3175.min3179-valuation .v3188-annual-grid{margin-top:12px;align-items:stretch}
.vi3175.min3179-valuation .v3188-annual-grid .vi3175-panel{align-self:stretch}
.vi3175.min3179-valuation .v3188-annual-grid .min3180-annual{margin:0;border:0;padding:0}
@media(max-width:620px){.phr-research .v3188-cfo-row{grid-template-columns:54px minmax(0,1fr) 64px;gap:5px}.phr-research .v3187-donut{min-width:0}}
</style>'''

CSS += refinement_css

def once(s,a,b):
    if s.count(a)!=1: raise ValueError('V3188 source markup mismatch: '+a[:100])
    return s.replace(a,b,1)

def quality_html(s):
    a='<div style="width:12.04%;background:var(--blue)"></div><div style="width:87.96%;background:var(--amber)"></div>'
    # Runtime palette aliases may be rewritten later by premium HTML helper.
    if a not in s:
        a=a.replace('var(--blue)','var(--phr-blue)').replace('var(--amber)','var(--phr-gold)')
    if a not in s: return s
    b=a
    b=b.replace('></div>',' class="v3188-profit-share v3198-profit-core">12,0%</div>',1)
    # Only place labels in existing segment geometry; preserve original values/notes.
    b=re.sub(r'(<div style="width:87\.96%;[^\"]+")></div>',r'\1 class="v3188-profit-share">88,0%</div>',b)
    return once(s,a,b)

def cash_html(s):
    # Match the existing compact_cash snapshot values; do not fabricate any missing series.
    if not all(x in s for x in ('474,7 tỷ','223,2 tỷ','CFO · 9 tháng cùng kỳ')):return s
    marker='<p class="mini">Cộng 3 quý theo snapshot;'
    if s.count(marker)!=1:return s
    rows=[('9T2025',474.7),('9T2026',223.2)]
    chart='<div class="v3188-cfo-bars" role="img" aria-label="CFO 9 tháng 2025: 474,7 tỷ; 2026: 223,2 tỷ">'
    for name,v in rows:
        chart+=f'<div class="v3188-cfo-row"><span>{name}</span><div class="v3188-cfo-track"><div class="v3188-cfo-fill" style="width:{v/474.7*100:.3f}%"></div></div><b>{str(v).replace(".",",")} tỷ</b></div>'
    start=s.find('<div class="cash-mini">',s.find("CFO · 9 tháng cùng kỳ"))
    end=s.find(marker,start)
    if start<0 or end<0:return s
    original=s[start:end]
    yoy=re.search(r'(<div><span class="mini">YoY</span>.*?</div>)',original,re.S)
    if not yoy:return s
    return s[:start]+chart+'</div><div class="cash-mini">'+yoy[0]+'</div>'+s[end:]

def risk_html(s):
    # Preserve source snapshot and both original scenarios; dated commentary only.
    pairs=[('Quyền lợi tại 2 dự án đang triển khai','Bồi thường dự kiến 3.550 tỷ (FPTS; không phải phải thu đã xác minh)'),('Vay thấp, hệ số hiện hành cao','Vay và nợ thuê tài chính / tài sản 0,81%'),('Quỹ đất và KCN hiện hữu','Quỹ đất dự kiến chuyển đổi ~10.000 ha (ước tính)'),('Lịch bàn giao / thanh toán','Lợi nhuận khác / LNTT Q3: 88,0%; theo dõi lịch thanh toán'),('Biên gộp và tiền thuê đất','Biên gộp Q3: 15,31%; theo dõi tiền thuê đất'),('Hết khoản bồi thường hữu hạn','CFO 9T giảm 53,0%; theo dõi nguồn lợi nhuận sau 2027')]
    if not all(s.count(a)==1 for a,b in pairs):return s
    for a,b in pairs:s=once(s,a,escape(b))
    rows=[('VSIP III','Đối chiếu thỏa thuận, hồ sơ bàn giao và tiền thực thu'),('Bắc Tân Uyên 1','Biên bản bàn giao, lịch thanh toán và ghi nhận'),('Cao su','Sản lượng, giá bán, biên gộp và chi phí thuê đất'),('Dòng tiền','CFO, dòng tiền đầu tư, công nợ và tiền thực thu'),('Dự án mới','Quy hoạch, pháp lý và mốc triển khai được xác nhận'),('2028 trở đi','Lợi nhuận thường xuyên thay thế khoản thu hữu hạn')]
    block='<div class="sub v3188-confirm"><h3>Điều kiện xác nhận luận điểm</h3><div class="tbl"><table><thead><tr><th>Yếu tố</th><th>Cần kiểm chứng</th></tr></thead><tbody>'+''.join('<tr><td>'+escape(k)+'</td><td>'+escape(v)+'</td></tr>' for k,v in rows)+'</tbody></table></div></div><div class="sub v3188-confirm"><h3>Góc nhìn tổng hợp MIN TRADING</h3><p>Snapshot Q3/2026: lợi nhuận tăng nhưng phụ thuộc thu nhập khác; sức khỏe vốn và quỹ đất là điểm theo dõi dài hạn. Cần xác nhận dòng tiền, tiến độ chuyển đổi đất và lợi nhuận thường xuyên. Không thay thế điểm FA/TA hoặc tín hiệu hệ thống.</p><div class="mini">Nguồn: snapshot WiData 16/12/2026 và dự báo FPTS 14/12/2026; chưa xác minh tiền bồi thường thực thu.</div></div>'
    return once(s,'<div class="foot">FA:',block+'<div class="foot">FA:')

def chart_labels(fig):
    # Plotly hide mode suppresses values in half-width charts. No y/x edits.
    fig.update_layout(uniformtext_minsize=9,uniformtext_mode='show',bargap=.46,bargroupgap=.25,margin=dict(l=48,r=18,t=45,b=55))
    for t in fig.data:
        if t.type=='bar':t.update(textfont=dict(size=10),cliponaxis=False)
    return fig

def broker_detail(body,band):
    body=body.replace('>Khác</td>','>Khác – theo phân loại nguồn</td>')
    for name in ('FPTS','TCBS','BSC'):
        body=re.sub(r'(<td[^>]*>)('+name+r'(?=\s*·))',r'\1<span class="v3188-broker-'+name.lower()+r'">\2</span>',body)
    from research_intelligence_v3199 import broker, display_brand
    return display_brand(broker(merge_broker_tables(body))+band)

def missing_markers(fig,dates,net,dark):
    absent=[d for d,v in zip(dates,net) if v is None or not math.isfinite(float(v))]
    if absent:
        fig.add_scatter(x=absent,y=[0]*len(absent),mode='markers',name='Thiếu dữ liệu',marker=dict(symbol='x',size=9,color='#E5BA68' if dark else '#805700'),hovertemplate='%{x}<br>Thiếu dữ liệu đã xác minh (không phải 0)<extra></extra>',showlegend=False)
    return absent

def news_tone(category):
    # Classification, not inferred sentiment. Red only for explicitly labelled adverse news.
    return {'Phân tích doanh nghiệp':'#16846e','Ngành & triển vọng':'#3874ba','Thị trường & quy định':'#B08325','Tin rủi ro':'#CF4553','Rủi ro & bất lợi':'#CF4553'}.get(category,'#8995A3')
