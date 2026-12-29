"""Display-only compact stock workspace. No market data reads or persistent cache."""
from html import escape
from math import isfinite, isinf


def num(value):
    try:
        n=float(value)
        return n if isfinite(n) else None
    except (ValueError,TypeError,OverflowError):
        return None


def fmt(value,d=1):
    n=num(value)
    return '—' if n is None else f'{n:,.{d}f}'.translate(str.maketrans(',.','.,'))


def direction(a):
    if not a.get('enough'): return 'Chưa đủ nến','gray'
    d=a.get('dir')
    return ('Tăng','green') if d==1 else ('Giảm','red') if d==-1 else ('Ngang','amber') if d==0 else ('Chưa rõ','gray')


def near_zones(zones,price):
    """Select nearest valid existing zones by distance to interval, never generate levels."""
    p=num(price); out={}
    if p is None: return out
    for z in zones or ():
        k=z.get('kind'); lo,hi=num(z.get('lo')),num(z.get('hi'))
        if k not in ('Hỗ trợ','Kháng cự') or lo is None or hi is None or lo>hi: continue
        if k=='Hỗ trợ' and lo>p or k=='Kháng cự' and hi<p: continue
        dist=max(lo-p,p-hi,0)
        if k not in out or dist<out[k][0]: out[k]=(dist,lo,hi)
    return {k:(v[1],v[2]) for k,v in out.items()}


def _text(s): return escape(str(s))


def tiles(items, min_width=118, *, two=False):
    """Escaped, responsive theme-aware tiles; inputs are display tuples."""
    columns = "repeat(2,minmax(0,1fr))" if two else f"repeat(auto-fit,minmax(min(100%,{int(min_width)}px),1fr))"
    return (f'<div class="min321-grid" style="grid-template-columns:{columns}">'+
            ''.join(f'<div class="min321-tile"><div class="muted">{_text(k)}</div><div class="min321-value c-{c if c in ("green","red","amber","gray") else "neutral"}">{_text(v)}</div></div>' for k,v,c in items)+'</div>')

CSS='''<style>
.min321-grid{display:grid;gap:7px;margin:6px 0 10px}
.min321-tile{background:var(--bg2);border:1px solid var(--line);border-radius:8px;padding:8px 10px;min-width:0;overflow-wrap:anywhere}
.min321-value{font-weight:750;font-size:16px;line-height:1.25;margin-top:3px;font-variant-numeric:tabular-nums}
.min321-card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px;margin-bottom:7px}
.min321-card .min321-grid{margin-bottom:4px}
.min321-card .min321-value{font-size:14px}
.min321-card .row{align-items:baseline;gap:8px}
.min321-card .row b{text-align:right}
.min321-method{margin-top:9px;border-top:1px solid var(--line);padding-top:8px}
.min321-method summary{cursor:pointer;font-size:12px;font-weight:650;color:var(--txt)}
</style>'''


def method(label,content):
    return f'<details class="min321-method"><summary>{_text(label)}</summary>{content}</details>'

def box(title,content): return f'<div class="min321-card"><div class="ct">{_text(title)}</div>{content}</div>'


def mtf_summary(conc,A,ma_states=()):
    if conc is None: head='<div class="muted">Chưa đủ dữ liệu đa khung.</div>'
    else:
        k=conc.get('kind') if conc.get('kind') in ('green','red','amber','gray') else 'gray'
        head=f'<div class="big c-{k}" style="font-size:21px">{_text(conc["verdict"])}</div><div class="muted">Điểm đa khung: {fmt(conc["score"],0)} / 100 (−100 đến +100)</div><div class="muted">{_text(conc["text"])}</div>'
    items=[]
    for t,name in [('M','Tháng'),('W','Tuần'),('D','Ngày')]:
        a=A.get(t,{}) or {}; label,k=direction(a)
        suffix=''
        if a.get('enough'):
            bias=num(a.get('bias'))
            if bias is not None: suffix=f' · {abs(bias):.0f}/100'+(' ⚠' if a.get('partial') else '')
        items.append((name,label+suffix,k))
    return box('Kết luận kỹ thuật · D/W/M',head+tiles(items,95)+ (tiles(ma_states,95) if ma_states else '')).replace('<div class="min321-card">','<div class="min321-card" id="mtf-conclusion">',1)


def forecast_zones(a,price,tf):
    label,k=direction(a); bias=num(a.get('bias'))
    text='Chưa đủ nến' if not a.get('enough') else ('Đi ngang / chưa rõ' if label=='Ngang' else 'Nghiêng '+label.lower() if label in ('Tăng','Giảm') else label)
    head=f'<div class="min321-value c-{k}">{_text(text)}</div>'
    if a.get('enough') and bias is not None: head+=f'<div class="muted">{abs(bias):.0f}/100 độ nghiêng chỉ báo (không phải xác suất)</div>'
    items=[]
    fc=a.get('fc') if a.get('enough') else None
    if fc:
        lo,hi=num(fc.get('lo')),num(fc.get('hi'))
        band=' – '.join(fmt(v) for v in sorted((lo,hi))) if lo is not None and hi is not None else '—'
        items.extend([('Mục tiêu kịch bản 1',fmt(fc.get('t1')), 'neutral'),('Mục tiêu kịch bản 2',fmt(fc.get('t2')), 'neutral'),('Vùng giá dự kiến',band,'neutral'),('Mức vô hiệu',fmt(fc.get('sl')), 'neutral')])
    zones=near_zones(a.get('zones'),price) if a.get('enough') else {}
    for key,color in [('Hỗ trợ','green'),('Kháng cự','red')]:
        z=zones.get(key);items.append((key, ' – '.join(fmt(v) for v in z) if z else '—', color if z else 'gray'))
    return box('Dự báo & vùng giá · '+tf,head+tiles(items,105,two=True))


def pf_text(value):
    try:
        if isinf(float(value)) and float(value)>0: return '∞'
    except (ValueError,TypeError,OverflowError): pass
    return fmt(value,2)


def backtest_tiles(s):
    if not s: return ''
    rec=fmt(s.get('rec_exp'),2)+'R' if s.get('rec_n') and num(s.get('rec_exp')) is not None else '—'
    exp=num(s.get('exp'))
    return tiles([('Số lệnh',str(s['n']),'neutral'),('Tỷ lệ thắng',fmt(s['win'],0)+'%','neutral'),('Profit factor',pf_text(s['pf']),'neutral'),('Kỳ vọng/lệnh',fmt(exp,2)+'R' if exp is not None else '—','green' if exp is not None and exp>0 else 'red' if exp is not None and exp<0 else 'neutral'),('Sụt giảm tối đa',fmt(s['mdd'])+'R','neutral'),('30% dữ liệu mới',rec,'neutral')],155)


def overview(a,s,wy_label,ma_label,rsi,tf):
    direction_label,k=direction(a)
    w=a.get('wy') if a.get('enough') else None
    signal=a.get('pv_prev') or a.get('pv_now')
    stamp=signal.get('date') if signal else None
    sig=('Mua' if signal.get('side',0)>0 else 'Bán')+' · '+stamp.strftime('%d/%m/%Y') if stamp is not None and hasattr(stamp,'strftime') else '—'
    return box('Tổng quan nhanh · '+tf,tiles([('Wyckoff',wy_label(w) if w else 'Chưa xác định','neutral'),('RSI(14)',fmt(rsi),'neutral'),('Backtest · PF',pf_text(s['pf']) if s else '—','neutral'),('MA · ngắn hạn D',ma_label,'neutral'),('Hướng chỉ báo',direction_label,k),('Cảnh báo gần nhất',sig,'neutral')],145,two=True))


# Responsive header outside the Plotly canvas; inputs are existing chart metrics.
HEADER_CSS = """<style>
.min322-head{min-width:0;overflow-wrap:anywhere;color:var(--txt,#e6edf3);padding:8px 10px;background:var(--card,#181d28);border:1px solid var(--line,#394252);border-radius:10px;box-sizing:border-box}
.min322-brand{font-size:13px;font-weight:700;margin-bottom:4px}
.min322-id{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px}
.min322-code{font-weight:800;font-size:30px;line-height:1.1}
.min322-price{font-size:24px;font-weight:750}.min322-name{font-size:18px;font-weight:600;min-width:0}
.min322-note{font-size:11px;line-height:1.4;white-space:normal}
.min322-metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,105px),1fr));gap:5px 9px;margin:6px 0}
.min322-metric{min-width:0}.min322-metric b{font-size:15px}.min322-label{font-size:11px;color:var(--muted,#a6b3c4)}
.min322-ma{display:flex;flex-wrap:wrap;gap:3px 9px;font-size:11px;border-top:1px solid var(--line,#394252);padding-top:5px}
.min322-ma>span{white-space:nowrap}
/* Shared stock overview; retain the established PHR-specific snapshot layout. */
.min322-head{background:linear-gradient(105deg,#20594E 0%,#19383D 55%,#1A242F 100%);color:#EAF5F4;--txt:#EAF5F4;--muted:#B4C2D2}
.min322-head .min322-label{color:#B4C2D2}
@media(min-width:1000px){
.min322-head:not(#phr-snapshot-top .min322-head){display:grid;grid-template-columns:minmax(0,1fr) minmax(290px,36%);gap:3px 14px;align-items:center}
.min322-head:not(#phr-snapshot-top .min322-head)>:is(.min322-brand,.min322-id,.min322-note){grid-column:1}
.min322-head:not(#phr-snapshot-top .min322-head)>.min322-metrics{grid-column:2;grid-row:1/span 4;align-self:center;grid-template-columns:repeat(auto-fit,minmax(82px,1fr))}
.min322-head:not(#phr-snapshot-top .min322-head)>.min322-ma{grid-column:1/-1}
}
</style>"""

def chart_header(code,name,metrics,brand_html,ohlc_html,ma_html):
    # brand/OHLC/MA are trusted HTML generated by the app; metadata is escaped.
    p=next((m for m in metrics if m['label']=='Giá'),{})
    color=p.get('px_color','var(--txt,#e6edf3)')
    head=f'<div class="min322-brand">{brand_html}</div><div class="min322-id"><span class="min322-code">{_text(code)}</span><span class="min322-price" style="color:{_text(color)}" title="{_text(p.get("tip") or "")}">{_text(p.get("value","—"))}</span><span class="min322-note" style="color:{_text(color)}">{_text(p.get("px_chg",""))}</span><span class="min322-name">{_text(name)}</span></div><div class="min322-note">{ohlc_html}</div>'
    if p.get('sub'): head+=f'<div class="min322-note" style="color:{_text(p.get("color","var(--muted)"))}">{_text(p["sub"])}</div>'
    cells=[]
    for m in metrics:
        if m is p:continue
        sub=f'<div class="min322-note" style="color:{_text(m.get("color","var(--muted)"))}">{_text(m["sub"]).replace(chr(10),"<br>")}</div>' if m.get('sub') else ''
        cells.append(f'<div class="min322-metric" title="{_text(m.get("tip") or "")}"><div class="min322-label">{_text(m["label"])}</div><b>{_text(m["value"])}</b>{sub}</div>')
    ma='<div class="min322-ma">'+''.join(f'<span>{x}</span>' for x in ma_html.replace('<br>',' &nbsp; ').split(' &nbsp; '))+'</div>' if ma_html else ''
    return HEADER_CSS+'<section class="min322-head">'+head+'<div class="min322-metrics">'+''.join(cells)+'</div>'+ma+'</section>'


def responsive_figure(fig,brand_html):
    """Only margins and legend placement; preserve all traces, axes and data annotations.
    Reserve legend space below date ticks; top margin free for Plotly toolbar.
    The original plot-area height is retained for price tag offset calculations.
    """
    layout=fig.layout
    height=int(layout.height); top=int(layout.margin.t or 0); bottom=int(layout.margin.b or 0)
    plot_height=height-top-bottom
    legend_count=sum(t.showlegend is not False for t in fig.data)
    # At narrow widths Plotly wraps entries; provide extra room and allow autoexpand.
    reserve=max(65, min(100, 35+9*((legend_count+1)//2)))
    fig.layout.annotations=tuple(x for x in layout.annotations if not (x.xref=='paper' and x.yref=='paper' and x.text==brand_html))
    fig.update_layout(height=plot_height+35+reserve,margin=dict(t=35,b=reserve,autoexpand=True),
                      legend=dict(orientation='h',x=0,xanchor='left',y=-max(0.045,40/max(1,plot_height)),yanchor='top',font=dict(size=10)))
    return fig
