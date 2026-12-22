"""V3198 presentation only. No price, scoring, ranking or provider logic."""
import re
from html import escape

CSS='''<style>
#phr-snapshot-minrisk .v3198-fact{display:grid;grid-template-columns:minmax(100px,1fr) minmax(0,2fr);align-items:center;gap:4px 12px;padding:7px 0;border-bottom:1px solid var(--phr-line)}
#phr-snapshot-minrisk .v3198-fact:last-child{border-bottom:0}
#phr-snapshot-minrisk .v3198-number{display:block;font-size:22px;font-weight:750;line-height:1.15;color:var(--phr-green)}
#phr-snapshot-minrisk .v3198-warning .v3198-number{color:var(--phr-gold)}
#phr-snapshot-minrisk .v3198-negative .v3198-number{color:var(--phr-red)}
#phr-snapshot-minrisk .v3198-description{display:block;font-size:12px;line-height:1.35}
#phr-snapshot-minrisk .v3198-scenario{margin:4px 0;padding-left:18px;font-size:13px;line-height:1.5}
#phr-snapshot-minrisk .v3198-high{color:var(--phr-red);font-weight:650}
#phr-snapshot-minrisk .v3198-medium{color:var(--phr-gold);font-weight:650}
#phr-snapshot-minrisk .v3198-summary{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;margin:8px 0}
#phr-snapshot-minrisk .v3198-summary>div{border:1px solid var(--phr-line);padding:7px 9px;border-radius:7px;min-width:0}
#phr-snapshot-minrisk .v3198-summary b{display:block;margin-top:3px;font-size:13px}
#phr-snapshot-minrisk .v3198-summary a{color:var(--phr-blue);text-decoration:underline}
#phr-snapshot-minprofit .v3198-profit-core{color:#152844;font-size:11px}
#phr-snapshot-top .min322-head .min3180-header-metrics{grid-template-columns:repeat(3,minmax(0,1fr));gap:4px 10px}
#phr-snapshot-minbroker .metric{font-size:25px!important;line-height:1.2}
#phr-snapshot-top .tile .metric{font-size:22px!important}
.phr-research .v3187-range-labels{font-variant-numeric:tabular-nums}
@media(max-width:700px){#phr-snapshot-minrisk .v3198-summary{grid-template-columns:repeat(2,minmax(0,1fr))}#phr-snapshot-minrisk .v3198-fact{grid-template-columns:1fr}}
</style>'''
VALUATION_CSS='''<style>
.vi3175.min3179-valuation .vi3175-kpi:nth-child(n+5){padding:6px 9px!important;border-radius:4px;margin:0!important}
.vi3175.min3179-valuation .vi3175-kpi:nth-child(n+5) b{font-size:18px;margin:1px 0!important}
.vi3175.min3179-valuation .vi3175-assess{gap:6px;margin:6px 0}
.vi3175.min3179-valuation .vi3175-assess>div{padding:7px 9px}
.vi3175.min3179-valuation .vi3175-band .vi3175-meta{font-weight:600}
</style>'''
NEWS_CSS='''<style>
.st-key-min3185_news_PHR [data-testid="stVerticalBlock"]{gap:.35rem!important}
.st-key-min3185_news_PHR .min3187-news-grid{gap:8px!important}
html body .stApp .st-key-min3185_news_PHR .min3186-news-card{border-left-color:var(--v3198-news-tone,#8995a3)!important;padding:8px 11px!important}
.st-key-min3185_news_PHR .min3186-news-card a{font-size:15px;line-height:1.4}
.st-key-min3185_news_PHR .min3186-news-card a:hover{text-decoration:underline!important}
</style>'''
SECTOR_CSS='''<style>.v3189 .vk{padding:5px 9px!important}.v3189 .vk small{line-height:1.2}.v3189 .vk strong{font-size:20px;line-height:1.25}.v3189 td:nth-child(2),.v3189 .vprice{font-size:13.5px;font-weight:650}.st-key-min3189_strength [data-testid="stVerticalBlock"]{gap:.4rem!important}</style>'''
FLOW_CSS='''<style>[class*="st-key-min3192_foreign_"]:has(.min3187-flow-grid) .min3187-flow-grid b{font-size:22px!important;line-height:1.25!important}</style>'''

# Values extracted from existing PHR risk markup, not a new data source.
FACTS=(('Chuyển đổi đất','3.550 tỷ',''),('Thanh khoản tài chính','0,81%',''),('Giá trị dài hạn','~10.000 ha',''),('Chuyển kỳ lợi nhuận','88,0%','warning'),('Lợi nhuận cao su','15,31%','negative'),('Định giá 2028+','53,0%','negative'))
PRIORITIES={'VSIP III':'Cao','Bắc Tân Uyên 1':'Cao','Cao su':'Trung bình','Dòng tiền':'Cao','Dự án mới':'Trung bình','2028 trở đi':'Cao'}

def risk_refinement(s):
    if 'id="phr-snapshot-minrisk"' not in s or 'v3198-summary' in s:return s
    out=s
    for label,num,tone in FACTS:
        pattern=r'<div class="fact"><span>'+re.escape(label)+r'</span><b>([^<]+)</b></div>'
        matches=list(re.finditer(pattern,out))
        if len(matches)!=1 or num not in matches[0][1]:return s
        m=matches[0];desc=m[1];number='-53,0%' if label=='Định giá 2028+' else num
        cls='v3198-fact'+(' v3198-'+tone if tone else '')
        new=f'<div class="{cls}"><span>{escape(label)}</span><div><b class="v3198-number">{escape(number)}</b><span class="v3198-description">{desc}</span></div></div>'
        out=out[:m.start()]+new+out[m.end():]
    header='<th>Yếu tố</th><th>Trạng thái kiểm chứng</th><th>Cần kiểm chứng</th>'
    if out.count(header)!=1:return s
    out=out.replace(header,'<th>Yếu tố</th><th>Trạng thái kiểm chứng</th><th>Ưu tiên theo dõi</th><th>Cần kiểm chứng</th>',1)
    for label,priority in PRIORITIES.items():
        pattern=r'(<tr><td>'+re.escape(label)+r'</td><td class="v3197-risk-status">[^<]+</td>)(<td>)'
        out,n=re.subn(pattern,lambda m:m[1]+f'<td class="v3198-{"high" if priority=="Cao" else "medium"}">{priority}</td>'+m[2],out,count=1)
        if n!=1:return s
    for label in ('Kịch bản cơ bản thuận lợi','Kịch bản cơ bản bất lợi'):
        pattern=r'(<h3(?: [^>]*)?>'+label+r'</h3>)<p>([^<]+)</p>'
        def scenario(m):
            parts=[p.strip() for p in re.split(r';\s*',m[2]) if p.strip()]
            return m[1]+'<ul class="v3198-scenario">'+''.join('<li>'+p+'</li>' for p in parts)+'</ul>'
        out,n=re.subn(pattern,scenario,out,count=1)
        if n!=1:return s
    marker='<h3>Góc nhìn tổng hợp MIN TRADING</h3>'
    if out.count(marker)!=1:return s
    # Snapshot observations only. Technical and foreign flow remain live in their own sections.
    items=(('Nền tảng tài chính','Vay tài chính thấp'),('Chất lượng lợi nhuận','Cần thận trọng'),('Định giá','Cần chuẩn hóa EPS'),('Triển vọng kinh doanh','Cần xác nhận tiến độ'),('Xu hướng kỹ thuật','<a href="#min311-technical">Xem đánh giá EOD →</a>'),('Dòng tiền khối ngoại','<a href="#min311-flow">Xem kỳ có dữ liệu →</a>'))
    grid='<div class="v3198-summary">'+''.join('<div><span class="mini">'+escape(k)+'</span><b>'+v+'</b></div>' for k,v in items)+'</div><p class="mini">Góc nhìn cơ bản theo snapshot; kỹ thuật và khối ngoại xem theo ngày dữ liệu thực tế. Ưu tiên theo dõi là đánh giá nghiên cứu, không phải mức độ đã xác minh.</p>'
    return out.replace(marker,marker+grid,1)
