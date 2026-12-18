"""PHR presentation only. No data, network, scoring or trading imports."""
from html import escape
import re

PALETTES = {
    True: dict(head='linear-gradient(105deg,#20594E 0%,#19383D 55%,#1A242F 100%)', card='linear-gradient(120deg,#23403F 0%,#243141 72%)', tilebase='#253243', text='#EAF5F4', muted='#A7B5C9', accent='#78D5B9', red='#F08089', gold='#E5BA68', blue='#87A9E6'),
    False: dict(head='linear-gradient(105deg,#D5EDE3 0%,#E5F2ED 55%,#F0F5F3 100%)', card='linear-gradient(120deg,#E1F0E8 0%,#F0F5F3 75%)', tilebase='#FFFFFF', text='#101820', muted='#65717D', accent='#00804B', red='#D71920', gold='#805700', blue='#2858A5'),
}

# All selectors are scoped to a PHR research root or an explicitly keyed PHR container.
def css(dark):
    p=PALETTES[bool(dark)]
    tokens=';'.join('--e79-'+k+':'+v for k,v in p.items())
    return '<style>\nbody:has(#phr-snapshot-top),.phr-research,.vi3175.min3179-valuation,.st-key-min3178_technical,.st-key-min3179_events{'+tokens+'}\n'+'''
.phr-research section:not(.min322-head){margin:24px 0 0;padding:12px!important;box-sizing:border-box}
.phr-research section:first-child:not(.min322-head){margin-top:0}
.phr-research section+section:not(.min322-head){margin-top:26px}
.phr-research .sectiontitle,.vi3175.min3179-valuation>h3,.st-key-min3178_technical .min3178-title,.st-key-min3179_events [data-testid="stMarkdownContainer"]>p:has(>strong),.min3179-flow-title{background:var(--e79-head);color:var(--e79-text)!important;padding:10px 12px!important;border-left:3px solid var(--e79-accent);border-radius:7px;min-height:36px;box-sizing:border-box;line-height:1.35;margin:0 0 10px!important;font-size:17px;font-weight:750}
.phr-research .sectiontitle h2{font-size:18px;line-height:1.3;color:var(--e79-text);overflow-wrap:anywhere}
.phr-research .sectiontitle .num{color:var(--e79-accent)!important;font-weight:700}
.phr-research .sectiontitle .period{color:var(--e79-muted)!important}
.phr-research .grid,.phr-research .two{gap:9px;align-items:start}
.phr-research #phr-snapshot-top .grid,#phr-snapshot-top .grid,.phr-research section>.g3{align-items:stretch}
.phr-research .tile,.phr-research .sub{padding:9px 11px!important;min-height:0;box-sizing:border-box}
.phr-research #phr-snapshot-top .tile,#phr-snapshot-top .tile,.phr-research section>.g3>.sub,.st-key-min3178_technical .min311-view{background:var(--e79-card)!important}
.phr-research #phr-snapshot-top .tile,#phr-snapshot-top .tile{background-color:var(--e79-tilebase)!important}
.phr-research .big,.phr-research .metric{font-size:23px;line-height:1.25;font-weight:750;font-variant-numeric:tabular-nums}
.phr-research .mini,.phr-research .desc,.phr-research .foot{color:var(--e79-muted)!important;opacity:1}
.phr-research .green{color:var(--e79-accent)!important}.phr-research .red{color:var(--e79-red)!important}.phr-research .amber{color:var(--e79-gold)!important}
.phr-research .fact{padding:5px 0;align-items:baseline}.phr-research .note{padding:8px 10px;margin-top:10px;border-left-color:var(--e79-gold)}
.phr-research .note b{color:var(--e79-gold)}
.phr-research table{font-variant-numeric:tabular-nums;line-height:1.4}.phr-research th,.phr-research td{padding:6px 8px}
.phr-research tbody tr:nth-child(even){background:color-mix(in srgb,var(--phr-card) 33%,transparent)}
#phr-snapshot-minkq .min3179-plan{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:6px 18px;align-items:start}
#phr-snapshot-minkq .min3179-plan>h3,#phr-snapshot-minkq .min3179-plan>.min3179-plan-source{grid-column:1/-1;margin:0}
#phr-snapshot-minkq .min3179-plan .track{height:8px;margin:4px 0}
#phr-snapshot-minkq .min3179-plan .fact{gap:8px;flex-wrap:wrap}
#phr-snapshot-minkq .min3179-plan-source{padding-top:5px;border-top:1px solid var(--phr-line)}
#phr-snapshot-minkq .min3179-revenue>div:last-child{color:var(--e79-blue)!important;font-weight:700}
#phr-snapshot-minrisk .sub h3{color:var(--e79-accent)}
#phr-snapshot-minrisk .g2>.sub:nth-child(2) h3,#phr-snapshot-minrisk .min3174-risk{color:var(--e79-gold)!important}
.vi3175.min3179-valuation .vi3175-kpis{gap:9px;margin:8px 0;align-items:stretch}
.vi3175.min3179-valuation .vi3175-kpi{padding:9px 11px}
.vi3175.min3179-valuation .vi3175-kpi:nth-child(-n+4){background:var(--e79-card)}
.vi3175.min3179-valuation .vi3175-kpi:nth-child(-n+4)>b{font-size:24px;color:var(--e79-text)}
.vi3175.min3179-valuation .vi3175-kpi:nth-child(n+5)>b{font-size:19px}
.vi3175.min3179-valuation .vi3175-kpi .cmp{padding:4px 0}
.vi3175.min3179-valuation .vi3175-assess{gap:9px;margin:10px 0;align-items:start}
.vi3175.min3179-valuation .vi3175-assess div{padding:9px 11px}
.vi3175.min3179-valuation .vi3175-assess div:last-child b{color:var(--e79-gold)}
.vi3175.min3179-valuation .vi3175-grid{gap:12px;align-items:start}
.vi3175.min3179-valuation .vi3175-panel{align-self:start;padding:12px;min-width:0}
.vi3175.min3179-valuation .vi3175-panel>h4:first-child{background:var(--e79-head);border-radius:6px;padding:8px 10px;color:var(--e79-text)}
.vi3175.min3179-valuation .vi3175-band{padding:9px 10px}
.vi3175.min3179-valuation .vi3175-band strong{border-left-color:var(--e79-accent)}
.vi3175.min3179-valuation table{font-variant-numeric:tabular-nums}
.vi3175.min3179-valuation tbody tr:nth-child(even):not(.vi3175-selected){background:color-mix(in srgb,var(--v-card) 35%,transparent)}
.vi3175.min3179-valuation .e79-lower,.vi3175.min3179-valuation .e79-higher{color:var(--e79-blue);font-weight:700}
.vi3175.min3179-valuation .e79-roe-up{color:var(--e79-accent);font-weight:700}
.vi3175.min3179-valuation .e79-roe-down{color:var(--e79-red);font-weight:700}
.st-key-min3178_technical .min3178-title{font-size:17px!important;margin-bottom:0!important}
.st-key-min3178_technical .min311-view{padding:8px 10px}
/* Separate major sections without changing the page background or chart styling. */
body:has(#phr-snapshot-top) [data-testid="stElementContainer"]:has(> [data-testid="stHtml"] .phr-research>section[id]):not(:has(#phr-snapshot-top)),
body:has(#phr-snapshot-top) [data-testid="stElementContainer"]:has(.vi3175.min3179-valuation),
body:has(#phr-snapshot-top) [data-testid="stElementContainer"]:has(.min3179-flow-title){margin-top:12px}
body:has(#phr-snapshot-top) .st-key-min3179_events{margin:12px 0}
body:has(#phr-snapshot-top) [id^="phr-snapshot-"],body:has(#phr-snapshot-top) [id^="min311-"],body:has(#phr-snapshot-top) #min3177-valuation-panel{scroll-margin-top:130px!important}
@media(max-width:900px){.phr-research section:not(.min322-head){margin-top:20px}.vi3175.min3179-valuation .vi3175-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:620px){#phr-snapshot-minkq .min3179-plan{grid-template-columns:1fr}.phr-research .sectiontitle{flex-wrap:wrap}.phr-research .sectiontitle h2{font-size:16px}.phr-research .big,.phr-research .metric{font-size:20px}.phr-research section:not(.min322-head){padding:9px!important}.vi3175.min3179-valuation .vi3175-kpi:nth-child(-n+4)>b{font-size:21px}}
''' + nav_css() + (light_research_css() if not dark else '') + '</style>'


def nav_css():
    # Map summary-card anchor clicks to the same menu item as direct section clicks.
    mapping={'minkq':'finance','minprofit':'finance','mincash':'finance','minbusiness':'overview','minbroker':'broker','minrisk':'thesis','minvalue':'valuation','top':'chart'}
    return '\n'.join(f'body:has(#phr-snapshot-top):has(#phr-snapshot-{target}:target) nav.min311-nav a[href="#min311-{nav}"]{{background:var(--phr-card);color:var(--e79-accent)!important;box-shadow:inset 0 -2px var(--e79-accent)}}' for target,nav in mapping.items())


def plan_html(s):
    """Restructure the known snapshot plan, without editing any text or data."""
    start='<div class="sub"><h3>9 tháng 2026 · tiến độ kế hoạch</h3>'
    split='<div class="fact"><span>LNST hợp nhất</span>'
    source='<div class="mini">WiData ghi tỷ lệ hoàn thành LNST'
    if any(s.count(x)!=1 for x in (start,split,source)):
        # A later data source may change markup; do not lose content.
        return s
    s=s.replace(start,'<div class="sub min3179-plan"><h3>9 tháng 2026 · tiến độ kế hoạch</h3><div class="min3179-revenue">',1)
    s=s.replace(split,'</div><div class="min3179-profit">'+split,1)
    return s.replace(source,'</div><div class="mini min3179-plan-source">WiData ghi tỷ lệ hoàn thành LNST',1)


def summary_html(s):
    return re.sub(r'PHR · Tổng quan nghiên cứu(?: V3\.1\.7\.\d+)?','PHR · Tổng quan doanh nghiệp',s,count=1)


def valuation_html(s,dark):
    # Only add presentation classes to comparison spans. A low multiple is not a buy signal.
    s=s.replace('<div class="vi3175">','<div class="vi3175 min3179-valuation">',1)
    def mark(m):
        value=m.group(1); sign=re.search(r' · ([+−-])',value)
        if not sign:return m.group(0)
        lower=sign[1]!='+'
        kind=('roe-down' if lower else 'roe-up') if 'đpt' in value else ('lower' if lower else 'higher')
        return '<span class="e79-'+kind+'">'+value+'</span>'
    s=re.sub(r'(?<=</span>)<span>([^<]+)</span>(?=</div>)',mark,s)
    return s+css(dark)


def flow_title(dark):
    return css(dark)+'<div class="phr-research"><h2 class="min3179-flow-title">04 · Dòng tiền giao dịch</h2></div>'


def light_research_css():
    from min_light_design_v3174 import LIGHT_RESEARCH_CSS
    return LIGHT_RESEARCH_CSS
