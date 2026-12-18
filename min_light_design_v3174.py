"""Shared light-mode CSS; not imported by the dark rendering path."""
LIGHT_CSS = '\n/* MIN V3.1.7.4: shared LIGHT presentation only. Native controls retain behavior. */\n:root{--min3174-light:1;--min280-field:#FFFFFF;--min280-border:#DCE4E1;--min280-border-strong:#65717D;--min280-text:#101820;--min280-muted:#65717D;--min280-selected:#00875A}\nhtml body .stApp [data-testid="stMain"]{background:#F3F5F5!important}\nhtml body .stApp :is(.st-key-mega-nav,.st-key-nav-filter-groups,.st-key-nav-sub){background:#FFFFFF!important;border-color:#DCE4E1!important}\nhtml body .stApp .st-key-mega-nav button{color:#101820!important}\nhtml body .stApp .st-key-mega-nav button:is([aria-checked="true"],[aria-pressed="true"]){color:#00875A!important;background:#E5F2EB!important;border-bottom-color:#00875A!important}\nhtml body .stApp [data-testid="stMetric"]{background:#FFFFFF;border:1px solid #DCE4E1;border-radius:10px}\nhtml body .stApp [data-testid="stExpander"]{background:#FFFFFF!important;border-color:#DCE4E1!important}\nhtml body .stApp [data-testid="stVerticalBlockBorderWrapper"]{border-color:#DCE4E1!important}\nhtml body .stApp [data-testid="stDataFrame"]{background:#FFFFFF!important;border-color:#DCE4E1!important}\nhtml body .stApp :is(.stButton,.stDownloadButton)>button:not([kind="primary"]){border-color:#DCE4E1!important}\nhtml body .stApp [data-testid="stTabs"] button[aria-selected="true"]{color:#00875A!important;border-bottom-color:#00875A!important}\nhtml body .stApp :is(.stock-card,.kq-stat,.dd-card,.bk-wrap,.nn-wrap,.live-card){border-color:#DCE4E1!important;box-shadow:none}\nhtml body .stApp :is(.min311-muted,.mvs-label,.mvs-missing){color:#65717D!important;opacity:1!important}\nhtml body .stApp .min311-view{background:#FFFFFF!important;border-color:#DCE4E1!important}\nhtml body .stApp .min311-view b[style*="#36bb8a"]{color:#00804B!important}\nhtml body .stApp .min311-view b[style*="#ed7887"]{color:#D71920!important}\nhtml body .stApp .min311-view b[style*="#d9b56c"]{color:#805700!important}\nhtml body .stApp .min311-view b[style*="#9aa7b6"]{color:#65717D!important}\nhtml body .stApp .mvs-side{background:#FFFFFF!important;border-color:#DCE4E1!important}\nhtml body .stApp .mvs-side .mvs-bar{background:#DCE4E1!important}\nhtml body .stApp .mvs-side .mvs-item:has(.mvs-badge[title="Hạng A"]) :is(.mvs-score,.mvs-fill),html body .stApp .mvs-side .mvs-item:has(.mvs-badge[title="Hạng B"]) .mvs-score{color:#00804B!important}\nhtml body .stApp .mvs-side .mvs-item:has(.mvs-badge[title="Hạng A"],.mvs-badge[title="Hạng B"]) .mvs-fill{background:#00804B!important}\nhtml body .stApp .mvs-side .mvs-item:has(.mvs-badge[title="Hạng C"]) .mvs-score{color:#805700!important}\nhtml body .stApp .mvs-side .mvs-item:has(.mvs-badge[title="Hạng C"]) .mvs-fill{background:#AC7900!important}\nhtml body .stApp .mvs-side .mvs-item:has(.mvs-badge[title="Hạng D"]) .mvs-score{color:#D71920!important}\nhtml body .stApp .mvs-side .mvs-item:has(.mvs-badge[title="Hạng D"]) .mvs-fill{background:#D71920!important}\nhtml body .stApp :is(.vnd-bar,.vnd-tab,.vnd-tip,.vnd-hint){background:#FFFFFF!important;color:#101820!important;border-color:#DCE4E1!important;box-shadow:0 2px 8px #10182018}\nhtml body .stApp .vnd-b{color:#34444B!important}\nhtml body .stApp .vnd-b:hover,html body .stApp .vnd-b.on{background:#E5F2EB!important;color:#00875A!important}\nhtml body .stApp .vnd-sep{background:#DCE4E1!important}\nhtml body .stApp .vnd-col{border-color:#65717D!important}\nbody:has(#phr-snapshot-top) nav.min311-nav[data-min3174-active] a:not([aria-current="location"]){background:transparent!important;color:#101820!important;box-shadow:none!important}\nbody:has(#phr-snapshot-top) nav.min311-nav[data-min3174-active] a[aria-current="location"]{background:#E5F2EB!important;color:#00875A!important;box-shadow:inset 0 -2px #00875A!important}\n'

# MIN V3.1.8.2 — color-only Light Mode. No geometry or market semantics.
LIGHT_BRAND_GRADIENT = 'linear-gradient(105deg,#153574 0%,#086D7A 52%,#008447 100%)'
LIGHT_CSS += '''
/* MIN V3.1.8.2 shared light surfaces */
:root{--bg:#EAF3EF;--bg2:#EAF3EF;--txt:#14243D;--txt2:#14243D;--muted:#526479;--min280-text:#14243D;--min280-muted:#526479}
html body .stApp,html body .stApp [data-testid="stMain"],html body .stApp [data-testid="stHeader"],html body .stApp [data-testid="stAppViewContainer"]{background:#EAF3EF!important}
html body .stApp .brand-hero{background:''' + LIGHT_BRAND_GRADIENT + '''!important;border-color:#08706A!important}
html body .stApp .brand-hero .brand-ttl h1,html body .stApp .brand-hero .brand-ttl p,html body .stApp .brand-hero .brand-pill{color:#FFFFFF!important;opacity:1!important}
html body .stApp .brand-hero .brand-ttl h1 span{color:#FFF0CA!important}
html body .stApp :is(.stock-card,.kq-stat,.dd-card,.bk-wrap,.nn-wrap,.live-card,.live-kpi){background-color:#FFFFFF!important;border-color:#D5E2DD!important}
html body .stApp :is(.st-key-mega-nav,.st-key-nav-filter-groups,.st-key-nav-sub){background:#FFFFFF!important;border-color:#D5E2DD!important}
'''
# Rendered separately by research CSS for both normal app and standalone browser fixture.
LIGHT_RESEARCH_CSS = '''
/* Reuse the existing premium page/nav background token; no direct page styling here. */
html body:has(#phr-snapshot-top){--phr-page:#EAF3EF!important}
body:has(#phr-snapshot-top) .phr-research{--phr-page:#EAF3EF;--phr-text:#14243D;--phr-muted:#526479}
.phr-research .min322-head{background:linear-gradient(115deg,#FFFFFF 0%,#E8F5EF 100%)!important}
.phr-research #phr-snapshot-top .tile,#phr-snapshot-top .tile,.phr-research section>.g3>.sub,.st-key-min3178_technical .min311-view{background-color:#FFFFFF!important;background-image:linear-gradient(120deg,#FFFFFF 0%,#F5FAF7 75%)!important}
.vi3175.min3179-valuation .vi3175-kpi:nth-child(-n+4){background-color:#FFFFFF;background-image:linear-gradient(120deg,#FFFFFF 0%,#F5FAF7 75%)}
.phr-research .sub,.vi3175.min3179-valuation :is(.vi3175-kpi,.vi3175-panel,.vi3175-band),.vi3175.min3179-valuation .vi3175-assess div{background-color:#FFFFFF;border-color:#D5E2DD}
.phr-research .sectiontitle,.vi3175.min3179-valuation>h3,.st-key-min3178_technical .min3178-title,.st-key-min3179_events [data-testid="stMarkdownContainer"]>p:has(>strong),.min3179-flow-title,.vi3175.min3179-valuation .vi3175-panel>h4:first-child{background:''' + LIGHT_BRAND_GRADIENT + '''!important;color:#FFFFFF!important;border-left-color:#9BE5CF!important}
.phr-research .sectiontitle :is(h2,h3,.num,.period),body:has(#phr-snapshot-top) .phr-research .sectiontitle :is(h2,h3,.num,.period),html body .stApp .phr-research .sectiontitle :is(h2,h3,.num,.period),html body .stApp .st-key-min3179_events [data-testid="stMarkdownContainer"]>p:has(>strong)>strong{color:#FFFFFF!important;opacity:1!important}
'''

# MIN V3.1.8.3 — Light Brand Header and score palette; color only.
LIGHT_HEADER_CSS = '''
.min322-head,.phr-research .min322-head,#phr-snapshot-top .min322-head{background:''' + LIGHT_BRAND_GRADIENT + '''!important;border-color:#086D7A!important;color:#FFFFFF!important;--txt:#FFFFFF;--txt2:#FFFFFF;--muted:#E5F1F4;--line:#A5D3CA}
.min322-head .min322-code,.min322-head .min322-name,.min322-head .min322-metric b,.min322-head .min3180-header-metrics b,.min322-head .min322-ma b,.min322-head .min322-brand>b:first-child{color:#FFFFFF!important}
.min322-head .min322-brand>b:last-child{color:#FFE4A3!important}
.min322-head .min322-brand>span,.min322-head .min322-label,.min322-head .min322-note,.min322-head .min3180-header-metrics small{color:#E5F1F4!important;opacity:1!important}
.min322-head .min322-ma{border-color:#A5D3CA!important}
.min322-head :is(.min322-price,.min322-note,.min322-note span)[style*="color:#00804B" i],.min322-head :is(.min322-price,.min322-note,.min322-note span)[style*="color:#15803D" i],.min322-head .min322-note[style*="color:#25A879" i]{color:#B5FFDA!important}
.min322-head :is(.min322-price,.min322-note,.min322-note span)[style*="color:#F23645" i],.min322-head .min322-note[style*="color:#E5586A" i],.min322-head :is(.min322-price,.min322-note,.min322-note span)[style*="color:#D71920" i]{color:#FFD0D2!important}
.min322-head :is(.min322-price,.min322-note,.min322-note span)[style*="color:#95600F" i],.min322-head :is(.min322-price,.min322-note,.min322-note span)[style*="color:#EAB308" i]{color:#FFE4A3!important}
.min322-head :is(.min322-price,.min322-note,.min322-note span)[style*="color:#D946EF" i]{color:#F9C9FF!important}
.min322-head :is(.min322-price,.min322-note,.min322-note span)[style*="color:#22D3EE" i]{color:#B5F5FF!important}
.min322-head :is(.min322-price,.min322-note,.min322-note span)[style*="color:#8B95A5" i]{color:#E5F1F4!important}
.min322-head .min322-ma span[style*="color:#F5A623" i]{color:#FFD18C!important}
.min322-head .min322-ma span[style*="color:#FF7A1A" i]{color:#FFBF99!important}
.min322-head .min322-ma span[style*="color:#E0B565" i]{color:#FFE4A3!important}
.min322-head .min322-ma span[style*="color:#3B82F6" i]{color:#C0DEFF!important}
.min322-head .min322-ma span[style*="color:#A78BFA" i]{color:#E0D4FF!important}
.min322-head .min322-ma span[style*="color:#D946EF" i]{color:#F9C9FF!important}
.min322-head .min322-ma span[style*="color:#94A3B8" i]{color:#E5F1F4!important}
'''
# Keep numeric typography neutral; only grade badges and progress indicate rank.
LIGHT_SCORE_CSS = '''
html body .stApp .mvs-side,body:has(#phr-snapshot-top) .mvs-side{background:#FFFFFF!important;border-color:#D5E2DD!important;color:#14243D!important}
html body .stApp .mvs-side .mvs-label{color:#526479!important}
html body .stApp .mvs-side .mvs-item:has(.mvs-badge[title]) .mvs-score,html body .stApp .mvs-side .mvs-score{color:#14243D!important}
html body .stApp .mvs-side .mvs-scale,html body .stApp .mvs-side .mvs-missing{color:#526479!important}
html body .stApp .mvs-side .mvs-badge[title="Hạng A"]{background:#D9EFE4!important;color:#006B45!important}
html body .stApp .mvs-side .mvs-badge[title="Hạng B"]{background:#E7F2D9!important;color:#3D682D!important}
html body .stApp .mvs-side .mvs-badge[title="Hạng C"]{background:#FFF0CF!important;color:#805700!important}
html body .stApp .mvs-side .mvs-badge[title="Hạng D"]{background:#FBE2E5!important;color:#B42335!important}
html body .stApp .mvs-side .mvs-bar{background:#E3EBE8!important}
html body .stApp .mvs-side .mvs-item:has(.mvs-badge[title="Hạng A"]) .mvs-fill{background:#00804B!important}
html body .stApp .mvs-side .mvs-item:has(.mvs-badge[title="Hạng B"]) .mvs-fill{background:#568438!important}
html body .stApp .mvs-side .mvs-item:has(.mvs-badge[title="Hạng C"]) .mvs-fill{background:#AC7900!important}
html body .stApp .mvs-side .mvs-item:has(.mvs-badge[title="Hạng D"]) .mvs-fill{background:#C83243!important}
'''
LIGHT_CSS += LIGHT_HEADER_CSS + LIGHT_SCORE_CSS
LIGHT_RESEARCH_CSS += LIGHT_HEADER_CSS + LIGHT_SCORE_CSS

# V3.1.8.6: override global Streamlit heading foreground in light mode only.
LIGHT_FLOW_CSS = '''
html body .stApp .phr-research h2.min3179-flow-title,html body .stApp .phr-research h2.min3179-flow-title *{color:#FFFFFF!important;opacity:1!important}
html body .stApp .min3186-news-card{background-color:#FFFFFF!important;border-color:#D5E2DD!important;border-left-color:#008447!important}
'''
LIGHT_CSS += LIGHT_FLOW_CSS
LIGHT_RESEARCH_CSS += LIGHT_FLOW_CSS
