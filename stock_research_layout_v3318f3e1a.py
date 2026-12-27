"""Opt-in layout migration pilot: presentation only, never changes data eligibility."""
from html import escape

PILOT = ('IDC',)
NAV = (('technical','Kỹ thuật'),('chart','Tổng quan'),('overview','Kinh doanh'),
       ('finance','Tài chính'),('valuation','Định giá'),('sector-strength','Sức mạnh ngành'),
       ('flow','Dòng tiền'),('broker','CTCK'),('events','Tin & sự kiện'),('thesis','Rủi ro'))
NUMBERS = {'overview':'01','finance':'02','valuation':'03','flow':'04','broker':'05','thesis':'07'}

def enabled(code):
    from stock_research_hose_v3318f3e2 import eligible
    code=str(code).strip().upper()
    return code in PILOT or (code!='PHR' and eligible(code))

def heading(st,key,title,dark):
    from financial_premium_v3318f1b import head_html
    from stock_navigation_v311 import anchor
    anchor(st,key)
    st.html(head_html(NUMBERS[key],title,dark))

def menu_css():
    # Unique marker is in the live nav, so PHR, indices and other pages are unaffected.
    return '''<style>
.st-key-min3314_nav_slot:has(.min-f3e1a-nav-marker) nav.min311-nav{gap:4px!important;padding:6px!important;border-radius:8px!important;background:var(--line2,#283747)!important;}
.st-key-min3314_nav_slot:has(.min-f3e1a-nav-marker) nav.min311-nav a{display:inline-flex;align-items:center;padding:6px 9px!important;min-height:30px;box-sizing:border-box;border:0!important;border-bottom:2px solid transparent!important;border-radius:5px;text-decoration:none;}
.st-key-min3314_nav_slot:has(.min-f3e1a-nav-marker) nav.min311-nav a[data-min33163-active="true"]{border-bottom-color:var(--accent,#55d1b3)!important;}
.st-key-min3314_nav_slot:has(.min-f3e1a-nav-marker) nav.min311-nav a:hover{background:var(--bg2,#202a37)!important;}
</style>'''

def render_nav(st,nav):
    st.html(menu_css()+'<span class="min-f3e1a-nav-marker" hidden></span>')
    nav(st,list(NAV))

def single_identity(fig,brand_html,*,mobile=False):
    # Caller builds figure without legacy metrics. Remove only exact brand annotation,
    # preserve candles, indicators, axis domains, drawings and right-hand price tags.
    from stock_compact_v3021 import responsive_figure
    return responsive_figure(fig,brand_html)
