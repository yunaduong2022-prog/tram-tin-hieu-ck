"""Display-only presentation helpers for EOD stock research."""
from html import escape
import re
from stock_foundation_v310 import number,fmt_vn

MA_HEADER_CSS="""<style>
.min322-head .min322-ma{display:flex;flex-wrap:wrap;align-items:center;gap:5px 15px;font-size:13px;padding-top:8px;font-variant-numeric:tabular-nums}
.min322-head .min322-ma>span{white-space:nowrap;flex:0 0 auto}
@media(max-width:650px){.min322-head .min322-ma{gap:4px 10px;font-size:12px}}
</style>"""

def rank_rows(rows):
    """Competition ranking (1,2,2,4); missing score stays unranked. No mutation."""
    out=sorted((dict(r) for r in rows),key=lambda r:(number(r.get('Điểm FA')) is None,-(number(r.get('Điểm FA')) or 0),str(r.get('Mã',''))))
    prev=None;rank=None
    for i,r in enumerate(out,1):
        s=number(r.get('Điểm FA'))
        if s is None:r['HẠNG']=None;continue
        if s!=prev:rank=i
        r['HẠNG']=rank;prev=s
    return out

DETAIL_CSS="""<style>
.min314-details{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:8px;align-items:start}
.min314-details .min321-card{padding:8px;margin:0;min-width:0}
.min314-details .min321-card .big{font-size:16px!important}
.min314-details .min321-grid{gap:3px;margin:4px 0;grid-template-columns:repeat(auto-fit,minmax(min(100%,104px),1fr))!important}
.min314-details .min321-tile{background:transparent;border:0;border-bottom:1px solid var(--line,#354050);border-radius:0;padding:3px 2px}.min314-details .min321-tile .muted{font-size:12px}.min314-details .min321-tile .min321-value{line-height:1.2}
.min314-details .min321-value{font-size:13px;margin-top:1px}
.min314-details .muted{font-size:12px;line-height:1.35}
</style>"""

def detail_html(*cards):
    return DETAIL_CSS+'<div class="min314-details">'+''.join(cards)+'</div>'


def highlight_detail(value):
    """Escape content, then emphasize only explicitly written quantities, not claims."""
    pattern=r'(?<![\w/])(?:[+−-]?\d[\d.,]*(?:\s?%|\s+(?:tỷ(?: đồng)?|ha|khu công nghiệp|năm)))(?![\w/])'
    result=[];pos=0;value=str(value)
    for match in re.finditer(pattern,value):
        result.append(escape(value[pos:match.start()]));result.append('<span class="min314-number">'+escape(match.group())+'</span>');pos=match.end()
    result.append(escape(value[pos:]))
    return ''.join(result)


def research_html(facts,watch):
    """Full-width numbered facts, then distinct risk cards. Escape all source fields."""
    esc=lambda x:escape(str(x))
    css="""<style>
.min314-research{color:var(--txt,#e6edf5);font-size:16px;line-height:1.6}
.min314-research h4{font-size:18px;margin:0 0 8px;color:var(--gold,#d7b675)}
.min314-facts{border:1px solid var(--line,#354050);border-radius:10px;background:var(--card,#1d2432);padding:6px 16px;margin:0 0 14px}
.min314-fact{display:flex;gap:12px;padding:12px 0;border-bottom:1px solid var(--line,#354050)}
.min314-fact:last-child{border-bottom:0}
.min314-n{flex:0 0 29px;height:29px;text-align:center;border-radius:50%;background:var(--tag-amber-bg,#3a2e12);color:var(--amber,#d7b675);font-weight:800;line-height:29px}
.min314-copy{min-width:0;flex:1;overflow-wrap:anywhere}.min314-copy strong,.min314-risk strong{font-size:17px;color:var(--txt2,#f3f6fa)}
.min314-fact .min314-copy strong{color:var(--gold,#d7b675)}
.min314-number{font-weight:750;color:var(--txt2,#f3f6fa)}
.min314-src{font-size:13px;line-height:1.45;color:var(--muted,#a7b5c9);margin-top:5px}
.min314-risks{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,285px),1fr));gap:10px}
.min314-risk{padding:13px 15px;border-radius:9px;background:rgba(111,151,209,.10);border-left:3px solid #7396c2;overflow-wrap:anywhere}
.min314-risk strong{color:var(--txt,#dbe5ef)}
.min314-risk.risk-negative{background:rgba(211,86,109,.12);border-left-color:var(--red,#e27d86)}
.min314-risk.risk-negative strong{color:var(--red,#e27d86)}
.min314-risk.risk-watch{background:rgba(215,182,117,.10);border-left-color:var(--amber,#d7b675)}
.min314-risk.risk-watch strong{color:var(--amber,#d7b675)}
.min314-kind{font-size:12px;font-weight:650;opacity:.86;margin-bottom:4px}
</style>"""
    body=[]
    if facts:
        body.append('<h4>Động lực & dữ kiện doanh nghiệp</h4><div class="min314-facts">')
        for i,(title,detail,src) in enumerate(facts,1):
            body.append(f'<div class="min314-fact"><span class="min314-n">{i}</span><div class="min314-copy"><strong>{esc(title)}</strong><div>{highlight_detail(detail)}</div><div class="min314-src">{esc(src)}</div></div></div>')
        body.append('</div>')
    if watch:
        body.append('<h4>Rủi ro & điều cần theo dõi</h4><div class="min314-risks">')
        for item in watch:
            title,detail,src=item[:3]
            kind=item[3] if len(item)>3 and item[3] in ('negative','watch','context') else 'context'
            label={'negative':'Dữ kiện tiêu cực','watch':'Cần chú ý','context':'Yếu tố theo dõi'}[kind]
            body.append(f'<div class="min314-risk risk-{kind}"><div class="min314-kind">{label}</div><strong>{esc(title)}</strong><div>{highlight_detail(detail)}</div><div class="min314-src">{esc(src)}</div></div>')
        body.append('</div>')
    return css+'<section class="min314-research">'+''.join(body)+'</section>' if body else ''


def chart_bar_colors(values,base):
    """Distinguish newest actual observation without painting positive earnings as growth."""
    last=max((i for i,v in enumerate(values) if number(v) is not None),default=-1)
    return [('#c36c70' if number(v) is not None and number(v)<0 else '#d7b675' if i==last else base) for i,v in enumerate(values)]


def mix_html(label,share):
    """Two known buckets; remaining share is explicitly a residual, not a sector estimate."""
    v=number(share)
    if v is None or not 0<=v<=100:return ''
    label=escape(str(label));a=fmt_vn(v,0);b=fmt_vn(100-v,0)
    return (f'<div role="img" aria-label="{label}: {a}%; Doanh thu còn lại: {b}%" style="display:flex;height:15px;border-radius:6px;overflow:hidden;margin:8px 0">'
            f'<div style="width:{v}%;background:#299e85"></div><div style="width:{100-v}%;background:#7396c2"></div></div>'
            f'<div style="display:flex;gap:8px 18px;flex-wrap:wrap;font-size:14px;line-height:1.5">'
            f'<span><span style="color:#299e85">■</span> {label} <b>{a}%</b></span>'
            f'<span><span style="color:#7396c2">■</span> Doanh thu còn lại <b>{b}%</b></span></div>')


def rank_labels(values):
    """Rank is display text, zero padded only if needed for numeric-equivalent text sorting."""
    nums=[number(v) for v in values];width=len(str(max((int(n) for n in nums if n is not None),default=1)))
    return [str(int(n)).zfill(width) if n is not None else '—' for n in nums]
