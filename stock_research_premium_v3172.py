"""Scoped PHR presentation and read-only research observations; no scoring mutations."""
from html import escape
import re
from decimal import Decimal
from stock_research_professional_v3171 import append_section, summary_html
from research_data_engine_v3172 import financial_series

PALETTES={True:dict(page='#101620',panel='#192330',card='#253243',line='#39495B',text='#F1F5F9',muted='#B4C2D2',accent='#65D9BB',hero='linear-gradient(115deg,#20594B 0%,#1B343B 45%,#192330 100%)',blue='#89B0FF',green='#53D6AB',red='#FF8995',gold='#E9BE74'),False:dict(page='#F3F5F5',panel='#FFFFFF',card='#F0F5F3',line='#DCE4E1',text='#101820',muted='#65717D',accent='#00875A',hero='linear-gradient(115deg,#DCEFE5 0%,#E5F2EB 60%,#F0F5F3 100%)',blue='#2859AD',green='#00804B',red='#D71920',gold='#AC7900')}

LIGHT_ONLY_CSS = '\nbody:has(#phr-snapshot-top) .phr-research .tile{background:var(--phr-panel);border:1px solid var(--phr-line);padding:12px}\nbody:has(#phr-snapshot-top) .phr-research .sectiontitle{color:var(--phr-text);font-weight:750}\nbody:has(#phr-snapshot-top) .phr-research .big,body:has(#phr-snapshot-top) .phr-research .metric{font-weight:750;font-variant-numeric:tabular-nums}\nbody:has(#phr-snapshot-top) .phr-research .green{color:var(--phr-green)}\nbody:has(#phr-snapshot-top) .phr-research .red{color:var(--phr-red)}\nbody:has(#phr-snapshot-top) .phr-research .amber{color:#805700}\nbody:has(#phr-snapshot-top) .phr-research .min322-head{border-radius:12px}\nbody:has(#phr-snapshot-top) .phr-research .min322-label{opacity:1}\nbody:has(#phr-snapshot-top) .phr-research th{color:var(--phr-text);font-weight:700}\nbody:has(#phr-snapshot-top) .phr-research td.green{color:var(--phr-green)}\nbody:has(#phr-snapshot-top) .phr-research td.red{color:var(--phr-red)}\nbody:has(#phr-snapshot-top) .phr-research td.amber{color:#805700}\nbody:has(#phr-snapshot-top) nav.min311-nav a{font-weight:600}\n@media(max-width:620px){body:has(#phr-snapshot-top) .phr-research .tile{padding:8px}}\n'

def css(dark=True):
    p=PALETTES[bool(dark)]
    tokens=';'.join('--phr-'+k+':'+v for k,v in p.items())
    scope='body:has(#phr-snapshot-top)'
    return '<style>'+scope+'{'+tokens+';}'+'''
body:has(#phr-snapshot-top) [data-testid="stMain"]{background:var(--phr-page)!important}
.phr-research{--blue:var(--phr-blue);--green:var(--phr-green);--amber:var(--phr-gold);--red:var(--phr-red);color:var(--phr-text)!important}
.phr-research section:not(.min322-head),#phr-snapshot-top{background:var(--phr-panel);border:1px solid var(--phr-line);border-radius:12px;padding:12px}
.phr-research .sub,.phr-research .tile{background:var(--phr-card);border-color:var(--phr-line);border-radius:9px}
.phr-research .sectiontitle{border-left:3px solid var(--phr-accent);padding-left:9px;margin-bottom:10px}
.phr-research .mini,.phr-research .eyebrow,.phr-research .desc,.phr-research .foot,.phr-research .period{color:var(--phr-muted);opacity:1}
.phr-research .note{background:color-mix(in srgb,var(--phr-card) 90%,var(--phr-gold));border-color:var(--phr-gold)}
.phr-research th{background:var(--phr-card)}.phr-research td,.phr-research th{border-color:var(--phr-line)}
.phr-research .min322-head{background:var(--phr-hero)!important;border:1px solid var(--phr-line)!important;margin-bottom:10px;padding:12px!important;color:var(--phr-text)}
.phr-research .min322-metrics{display:flex;flex-wrap:wrap;gap:10px}.phr-research .min322-metric{min-width:95px}.phr-research .min322-label{color:var(--phr-muted)}
.phr-research .min322-ma{border-color:var(--phr-line)}
body:has(#phr-snapshot-top) .min311-view,body:has(#phr-snapshot-top) .mvs-side{background:var(--phr-card)!important;border-color:var(--phr-line)!important}
body:has(#phr-snapshot-top) nav.min311-nav{background:var(--phr-panel)!important;border:1px solid var(--phr-line);border-radius:9px;gap:4px;padding:6px!important}
body:has(#phr-snapshot-top) [data-testid="stElementContainer"]:has(nav.min311-nav){background:var(--phr-page)!important;z-index:20}
body:has(#phr-snapshot-top) nav.min311-nav a{padding:5px 9px;border:0;border-radius:5px;color:var(--phr-text)!important}
body:has(#phr-snapshot-top):not(:has(:target)) nav.min311-nav a[href="#min311-chart"]{background:var(--phr-card);color:var(--phr-accent)!important;box-shadow:inset 0 -2px var(--phr-accent)}
body:has(#phr-snapshot-top) nav.min311-nav a:hover,body:has(#phr-snapshot-top) nav.min311-nav a:focus-visible{background:var(--phr-card);outline:1px solid var(--phr-accent);color:var(--phr-accent)!important}
.phr-research .tile:hover,.phr-research .tile:focus-visible{border-color:var(--phr-accent);outline:1px solid var(--phr-accent)}
.phr-research .cash-mini{display:flex;gap:12px;flex-wrap:wrap}.phr-research .cash-mini>div{flex:1;min-width:100px}
@media(max-width:620px){.phr-research section:not(.min322-head),#phr-snapshot-top{padding:8px}.phr-research .tile,.phr-research .sub{padding:8px}.phr-research .big{font-size:17px}.phr-research .min322-head{padding:8px!important}}
'''+''.join(f'{scope}:has(#min311-{k}:target) nav.min311-nav a[href="#min311-{k}"]{{background:var(--phr-card);color:var(--phr-accent)!important;box-shadow:inset 0 -2px var(--phr-accent)}}' for k in ('chart','technical','overview','finance','valuation','flow','broker','events','thesis'))+(LIGHT_ONLY_CSS + '\nbody:has(#phr-snapshot-top) .phr-research :is(.mini,.eyebrow,.desc,.foot,.period,.source){color:#65717D!important;opacity:1!important}\nbody:has(#phr-snapshot-top) .phr-research .num{color:#00875A!important}\nbody:has(#phr-snapshot-top) .phr-research table{font-variant-numeric:tabular-nums}\nbody:has(#phr-snapshot-top) .phr-research a:not(.tile){color:#006C49!important}\nbody:has(#phr-snapshot-top) .phr-research .min3174-positive{color:#00804B!important;border-left:3px solid #00804B;padding-left:7px}\nbody:has(#phr-snapshot-top) .phr-research .min3174-risk{color:#D71920!important;border-left:3px solid #D71920;padding-left:7px}\nbody:has(#phr-snapshot-top) .phr-research .min3174-riskbox{border-color:#DCE4E1}\n' if not dark else '')+'</style>'

def premium_summary(summary,header='',dark=True):
    s=summary_html(summary).replace('V3.1.7.1','V3.1.7.2' if dark else 'V3.1.7.4')
    marker='<div class="phr-research" id="phr-snapshot-top">'
    if s.count(marker)!=1:raise ValueError('Unexpected summary marker')
    # Chart header uses live app values (never frozen research price). Styles are trusted app HTML.
    s=s.replace(marker,marker+header,1)
    return s+css(dark)

def financial_rows(earnings,mode):
    """Dated, contiguous quarterly observations. Missing data is never filled with zero."""
    return financial_series(earnings,mode)

def figure(rows, labels, dark=True, title='', unit='Tỷ đồng'):
    import plotly.graph_objects as go
    from research_design_v3180 import number_label, style_bars
    p=PALETTES[bool(dark)]
    fig=go.Figure()
    for i,label in enumerate(labels):
        y=[float(r[i+1]) if r[i+1] is not None else None for r in rows]
        fig.add_bar(name=label,x=[r[0] for r in rows],y=y,marker_color=[p['blue'],p['green'],p['gold']][i%3],text=[number_label(v,unit) for v in y],textposition='outside',cliponaxis=False,hovertemplate='%{x}<br>%{fullData.name}: %{y:,.2f} '+unit+'<extra></extra>')
    fig.update_layout(title=dict(text=title,font=dict(size=15)),barmode='group',height=335,margin=dict(l=55,r=22,t=48,b=78),paper_bgcolor=p['panel'],plot_bgcolor=p['card'] if dark else p['panel'],font=dict(color=p['text'],size=12),legend=dict(orientation='h',y=-0.22,x=0),separators=',.',uniformtext_minsize=10,uniformtext_mode='hide',yaxis=dict(title=unit,gridcolor=p['line'],rangemode='tozero'),xaxis=dict(type='category',tickangle=0),showlegend=True)
    return style_bars(fig,rows,labels,p)

def earnings_without_chart(html):
    # Keep KPI, progress, table and thesis. Remove only original static chart subpanel.
    pattern=r'<div class="sub"><h3>Doanh thu &amp; LNST mẹ · 8 quý</h3><div class="phr-bars">.*?(?=<div class="sub"><h3>9 tháng)'
    out,n=re.subn(pattern,'',html,count=1,flags=re.S)
    if n!=1:raise ValueError('Unexpected earnings chart markup')
    return out.replace('<div class="grid g2" style="margin-top:12px">','<div class="grid" style="margin-top:8px">',1)

def compact_cash(html):
    yoy=(Decimal('223.2')/Decimal('474.7')-1)*100
    return append_section(html,'''<div class="sub" style="margin-top:10px"><h3>CFO · 9 tháng cùng kỳ</h3><div class="cash-mini"><div><span class="mini">9T2025</span><b class="metric">474,7 tỷ</b></div><div><span class="mini">9T2026</span><b class="metric">223,2 tỷ</b></div><div><span class="mini">YoY</span><b class="metric red">'''+f'{yoy:.1f}'.replace('.',',')+'''%</b></div></div><p class="mini">Cộng 3 quý theo snapshot; không suy ra tiền bồi thường thực thu. Chưa có chuỗi tiền/nợ vay từng quý đã xác minh.</p></div>''')

FORECAST_ROWS=[('2026F',1598,1397,1589),('2027F',1947,499,1852),('2028F',481,559,None)]
