"""Presentation helpers for PHR. No scoring, provider, signal or backtest changes."""
from html import escape
import research_ui_v3198 as ui3198
import research_intelligence_v3199 as ui3199
import re

CSS = '''<style>
#phr-snapshot-top .tile{padding:8px 11px!important;min-height:0!important}
#phr-snapshot-top .min322-head{padding:10px 12px!important;margin-bottom:6px!important}
#phr-snapshot-top .min3180-header-metrics{gap:4px 10px}
.phr-research section:not(.min322-head){padding:10px!important;margin-bottom:12px!important}
.phr-research .sectiontitle{margin-bottom:8px!important;padding:8px 12px!important}
.phr-research .sub,.phr-research .v3187-detail{padding:9px!important;min-width:0}
.phr-research .grid,.phr-research .v3187-business-grid{gap:9px!important}
.phr-research .v3187-business-grid{margin:8px 0;align-items:start!important}
.phr-research .tbl{margin:6px 0!important}
.phr-research th,.phr-research td{padding:5px 6px!important}
.phr-research .fact{padding:5px 0!important}
.phr-research .mini,.phr-research .foot{line-height:1.4}
.phr-research .v3197-cash-compare{margin:8px 0 0!important;border-top:1px solid var(--phr-line);padding-top:8px!important}
.phr-research .v3188-confirm th:nth-child(2),.phr-research .v3188-confirm td:nth-child(2){text-align:left!important}
.phr-research .v3197-broker th,.phr-research .v3197-broker td{white-space:nowrap!important}
.phr-research .v3197-broker{font-size:12px}
.phr-research .v3197-risk-status{font-weight:650;color:var(--phr-gold)}
.st-key-min3178_technical [data-testid="stVerticalBlock"]{gap:6px!important}
.st-key-min3178_technical .min311-view{padding:6px 8px!important}
@media(max-width:620px){.phr-research .sub,.phr-research .v3187-detail{padding:7px!important}}
</style>'''
VALUATION_CSS='''<style>
.vi3175.min3179-valuation .vi3175-kpi{padding:9px 11px!important}
.vi3175.min3179-valuation .vi3175-panel{padding:10px!important}
.vi3175.min3179-valuation .vi3175-band{padding:8px!important;margin:6px 0!important}
.vi3175.min3179-valuation .vi3175-grid{gap:9px!important;align-items:start!important}
.vi3175.min3179-valuation .v3188-annual-grid .vi3175-panel{align-self:start!important}
.vi3175.min3179-valuation th,.vi3175.min3179-valuation td{padding:5px 6px!important}
.vi3175.min3179-valuation .v3197-percentile summary{cursor:pointer;font-size:12px;font-weight:600;margin:6px 0;color:var(--v-txt)}
</style>'''
SECTOR_CSS='''<style>.v3189 .vk{padding:7px 10px!important}.v3189 .vkpis{gap:7px;margin:7px 0!important}.v3189 .vtitle{padding:9px 12px!important}.v3189 .vp{padding:9px!important}.v3189 th,.v3189 td{padding:5px!important}.v3189 .vnote{margin-top:5px!important}.v3189 .vbar{margin:7px 0!important}</style>'''
FLOW_CSS='''<style>
[class*='st-key-min3192_foreign_'] [data-testid='stVerticalBlock']{gap:4px!important}
[class*='st-key-min3192_foreign_'] .min3180-coverage{margin:4px 0!important}
[class*='st-key-min3192_foreign_'] .min3187-flow-grid>div{padding:4px 8px!important}
[class*='st-key-min3192_foreign_'] [data-testid='stMarkdownContainer'] td b{font-size:13px!important}
[class*='st-key-min3192_foreign_'] [data-testid='stMarkdownContainer'] td,[class*='st-key-min3192_foreign_'] [data-testid='stMarkdownContainer'] th{padding:3px 4px!important}
</style>'''

CSS += ui3198.CSS + ui3199.CSS
SECTOR_CSS += ui3198.SECTOR_CSS
FLOW_CSS += ui3198.FLOW_CSS + ui3199.FLOW_CSS
VALUATION_CSS += ui3198.VALUATION_CSS + ui3199.VALUATION_CSS

def merge_broker_tables(body):
    """Merge only matching report identities; retain every cell, notes and missing values."""
    tables=list(re.finditer(r'<table(?:\s[^>]*)?>.*?</table>',body,re.S))
    if len(tables)!=2:return body
    a,b=tables
    rows=lambda t:[re.findall(r'<t[dh](?:\s[^>]*)?>.*?</t[dh]>',r,re.S) for r in re.findall(r'<tr(?:\s[^>]*)?>(.*?)</tr>',t,re.S)]
    ra,rb=rows(a[0]),rows(b[0]);plain=lambda s:re.sub(r'<[^>]+>','',s).strip()
    if not ra or len(ra)!=len(rb) or any(len(r)!=4 for r in ra+rb):return body
    if any(plain(x[0])!=plain(y[0]) for x,y in zip(ra[1:],rb[1:])):return body
    between=body[a.end():b.start()]
    if not re.fullmatch(r'\s*</div>\s*<h3>LNST dự phóng · tỷ đồng</h3>\s*<div class="tbl">\s*',between):return body
    merged='<table class="v3197-broker"><thead><tr>'+''.join(ra[0]+rb[0][1:])+'</tr></thead><tbody>'+''.join('<tr>'+''.join(x+y[1:])+'</tr>' for x,y in zip(ra[1:],rb[1:]))+'</tbody></table>'
    return body[:a.start()]+'<div class="mini">LNST dự phóng: tỷ đồng</div>'+merged+body[b.end():]


def div_bounds(s,start):
    depth=0
    for m in re.finditer(r'<div\b[^>]*>|</div\s*>',s[start:],re.I):
        if m[0].startswith('</'):depth-=1
        else:depth+=1
        if depth==0:return start,start+m.end()
    return None


def compact_cash_panel(s):
    """Move existing CFO comparison into existing right panel. No value reconstruction."""
    marker='<h3>CFO · 9 tháng cùng kỳ</h3>'; right='<h3>LNST hợp nhất so với CFO · Q3</h3>'
    if s.count(marker)!=1 or s.count(right)!=1 or 'v3197-cash-compare' in s:return s
    start=s.rfind('<div class="sub"',0,s.index(marker)); target=s.rfind('<div class="sub"',0,s.index(right))
    if min(start,target)<0:return s
    a=div_bounds(s,start);b=div_bounds(s,target)
    if not a or not b or b[1]>a[0]:return s
    panel=s[a[0]:a[1]]
    if 'v3188-cfo-bars' not in panel:return s
    panel=panel.replace('class="sub"','class="v3197-cash-compare"',1)
    return s[:b[1]-6]+panel+s[b[1]-6:a[0]]+s[a[1]:]


def risk_status(s):
    """All items remain explicitly unconfirmed; no inference of project completion."""
    marker='<div class="sub v3188-confirm"><h3>Điều kiện xác nhận luận điểm</h3>'
    if s.count(marker)!=1:return s
    start=s.index(marker);end=s.find('</table>',start)
    if end<0:return s
    t=s[start:end];t=t.replace('<th>Yếu tố</th><th>Cần kiểm chứng</th>','<th>Yếu tố</th><th>Trạng thái kiểm chứng</th><th>Cần kiểm chứng</th>',1)
    if '<th>Yếu tố</th><th>Cần kiểm chứng</th>' not in s[start:end]:return s
    t=re.sub(r'<tr><td>(.*?)</td><td>',r'<tr><td>\1</td><td class="v3197-risk-status">Cần xác nhận</td><td>',t)
    return ui3198.risk_refinement(s[:start]+t+s[end:])


def valuation_details(markup):
    return '<details class="v3197-percentile"><summary>Chi tiết phân vị định giá</summary>'+markup+'</details>'
