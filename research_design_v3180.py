"""PHR research presentation only. No market data or scoring changes."""
from html import escape
import math

CSS = '''<style>
#phr-snapshot-top .min322-head .min3180-header-metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px 12px;flex:1;min-width:0}
#phr-snapshot-top .min3180-header-metrics small{color:var(--e79-muted);font-size:10px;display:block;line-height:1.35}
#phr-snapshot-top .min3180-header-metrics b{color:var(--e79-text);font-size:15px;font-variant-numeric:tabular-nums}
#phr-snapshot-top .min3180-header-metrics .min3180-date{grid-column:1/-1}
#phr-snapshot-minbusiness .min3180-land-labels{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;font-size:12px;font-weight:650}
#phr-snapshot-minbusiness .min3180-land-labels span:first-child{color:var(--phr-green)}
#phr-snapshot-minbusiness .min3180-land-labels span:last-child{color:var(--phr-blue)}
.phr-research :is(.mini,.desc,.foot,.eyebrow),.vi3175.min3179-valuation .vi3175-meta{font-size:12px;line-height:1.45}
body:has(#phr-snapshot-top) :is(#min311-events,#min311-thesis,#min311-finance,#min311-valuation){display:block;min-height:1px;scroll-margin-top:125px!important}
body:has(#phr-snapshot-top) .st-key-min3179_events{scroll-margin-top:125px}
body:has(#phr-snapshot-top):has(#min311-thesis:target) [data-testid="stMainBlockContainer"]{padding-bottom:48vh!important}
body:has(#phr-snapshot-top) :is(.st-key-min3180_forecast,.st-key-min3180_earnings,.st-key-min3180_margin){max-width:1180px;width:100%;margin-inline:auto}
.vi3175.min3179-valuation .v77-bar{width:23%;max-width:22px;border-radius:3px}
.vi3175.min3179-valuation .min3180-annual{margin-top:14px;border-top:1px solid var(--v-line);padding-top:12px}
@media(min-width:1000px){#phr-snapshot-top .min322-head{grid-template-columns:minmax(0,1fr) minmax(260px,32%)}}
@media(max-width:620px){#phr-snapshot-top .min322-head .min3180-header-metrics{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>'''


def number_label(v, unit='Tỷ đồng'):
    if v is None or not math.isfinite(float(v)):return ''
    v=float(v)
    places=0 if v.is_integer() else (2 if unit=='%' else 1)
    return f'{v:,.{places}f}'.translate(str.maketrans(',.','.,'))+('%' if unit=='%' else '')


def style_bars(fig, rows, labels, palette):
    """Only presentation attributes; preserve x/y and missing data."""
    sparse=len(rows)<=4 and len(labels)>=2
    fig.update_layout(bargap=.48 if sparse else .32,bargroupgap=.25 if sparse else .18,
                      barcornerradius=3,height=360 if sparse else 345,
                      paper_bgcolor=palette['panel'],plot_bgcolor=palette['panel'],
                      margin=dict(l=58,r=22,t=50,b=68),
                      legend=dict(orientation='h',y=-.16,x=0),
                      uniformtext_minsize=10,uniformtext_mode='hide')
    fig.update_yaxes(gridcolor=palette['line'],gridwidth=.6,zerolinecolor=palette['line'])
    return fig


def header_metrics(header,snapshot):
    if not header or 'class="min322-metrics"' not in header:return header
    row=next((r for r in snapshot.get('peers',[]) if r.get('symbol')=='PHR'),None)
    if not row or not snapshot.get('asof'):return header
    from valuation_intelligence_v3175 import fmt
    fields=[('P/E TTM',fmt(row.get('pe'),'pe')),('P/B',fmt(row.get('pb'),'pb')),('Vốn hóa',fmt(row.get('market_cap'),'market_cap')+' tỷ' if fmt(row.get('market_cap'),'market_cap')!='—' else '—')]
    extra='<div class="min3180-header-metrics">'+''.join('<div><small>'+escape(k)+'</small><b>'+escape(v)+'</b></div>' for k,v in fields)+'<small class="min3180-date">WiData · '+escape(str(snapshot['asof']))+' · snapshot</small></div>'
    # Only append to the existing header metrics; keep the live volume and quote intact.
    marker='<div class="min322-ma">'
    if header.count(marker)==1:
        a,b=header.split(marker,1)
        if a.endswith('</div>'):return a[:-6]+extra+'</div>'+marker+b
    elif header.endswith('</div></section>'):return header[:-len('</div></section>')]+extra+'</div></section>'
    return header


def land_labels(s):
    marker='<span></span><span></span></div><p class="mini">Kế hoạch nhiều mục đích'
    replacement='<span></span><span></span></div><div class="min3180-land-labels"><span>Duy trì ~33,3%</span><span>Dự kiến chuyển đổi ~66,7%</span></div><p class="mini">Kế hoạch nhiều mục đích'
    # These ratios describe the existing estimated 5,000 / 10,000 ha of 15,000 ha only.
    if all(x in s for x in ('~15.000 ha','~5.000 ha','~10.000 ha')) and s.count(marker)==1:return s.replace(marker,replacement,1)
    return s


def coverage_html(count,period,dark):
    if not isinstance(period,int) or period<=0:return ''
    n=max(0,min(period,int(count)));pct=100*n/period
    color=('#78D5B9' if dark else '#00804B') if n==period else ('#E5BA68' if dark else '#805700')
    track='#344353' if dark else '#DCE4E1'
    return (f'<div class="min3180-coverage" style="margin:7px 0 3px;font-size:12px"><div style="display:flex;justify-content:space-between;gap:8px"><span>Độ đầy đủ dữ liệu</span><b style="color:{color}">{n}/{period} phiên · {number_label(pct,"%")}</b></div>'
            f'<div role="progressbar" aria-label="Độ đầy đủ dữ liệu" aria-valuenow="{n}" aria-valuemin="0" aria-valuemax="{period}" style="height:6px;background:{track};border-radius:4px;overflow:hidden;margin-top:4px"><div style="width:{pct:.4f}%;height:100%;background:{color}"></div></div></div>')
