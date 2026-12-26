"""One visible stock submenu; original native routes and OnePage anchors remain."""
import json

STOCK = 'Cổ phiếu'
CHART = 'Biểu đồ'
STATISTICS = 'Thống kê giao dịch'
STATS_ID = 'statistics'
PENDING = '_min33162_section'
RETURN_CODE = '_min33162_research_code'
STATS_WIDGET = 'min33162_stats_section'
# Same destinations as the standard stock OnePage. PHR uses its existing NAV.
STANDARD = (('technical','Kỹ thuật'),('chart','Tổng quan'),('overview','Doanh nghiệp'),
            ('finance','Tài chính'),('valuation','Định giá'),('sector-strength','Sức mạnh ngành'),
            ('flow','Dòng tiền'),('events','Tin & sự kiện'))
INDEX = (('technical','Kỹ thuật'),)


def section_items(code, index_codes=(), *, phr_items=None):
    if code in index_codes:
        return list(INDEX)
    if code == 'PHR':
        if phr_items is None:
            try:
                from stock_research_unified_v3172 import NAV, enabled
                phr_items = NAV if enabled(code) else ()
            except ImportError:
                phr_items = ()
        if phr_items:
            return sorted(phr_items, key=lambda item:item[0]!='technical')
    return list(STANDARD)


def open_statistics(state, goto):
    state[RETURN_CODE] = state.get('selected_code')
    state[STATS_WIDGET] = STATS_ID
    state.pop(PENDING, None)
    return goto(STOCK, STATISTICS)


def request_section(state, section, items, goto):
    if section not in {k for k,_ in items}:
        return None
    saved = state.pop(RETURN_CODE, None)
    if saved:
        state['selected_code'] = saved
    state[PENDING] = section
    state.pop('_scroll_top', None)
    return goto(STOCK, CHART)


def take_section(state, items):
    requested = state.pop(PENDING, None)
    state.pop(RETURN_CODE, None)
    if requested is None:
        return None
    return requested if requested in {k for k,_ in items} else 'technical'


def flat_css():
    # Keep the native menu untouched on all other pages. The two stock menus
    # are distinct render paths; only one of them is ever displayed.
    return '''<style>
.stApp:has(.st-key-min3314_nav_slot) .st-key-mega-nav,
.stApp:has(.st-key-min33162_stats_menu) .st-key-mega-nav{margin-bottom:2px!important;}
:is(.st-key-min3314_nav_slot,.st-key-min33162_stats_menu){
 position:sticky!important;top:var(--min33162-main-height,46px)!important;z-index:990;
 background:var(--bg2,#202a37);border:1px solid var(--line,#34414f);border-radius:8px;padding:3px 6px;box-sizing:border-box;}
[data-testid="stLayoutWrapper"]:has(> :is(.st-key-min3314_nav_slot,.st-key-min33162_stats_menu)){
 position:sticky!important;top:var(--min33162-main-height,46px)!important;z-index:990;}
[data-testid="stLayoutWrapper"] > :is(.st-key-min3314_nav_slot,.st-key-min33162_stats_menu){position:static!important;}
.st-key-min3314_nav_slot [data-testid="stHorizontalBlock"]{align-items:center!important;gap:6px!important;flex-wrap:nowrap!important;}
.st-key-min3314_nav_slot [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child{flex:1 1 0!important;min-width:0!important;width:auto!important;}
.st-key-min3314_nav_slot [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child{flex:0 0 146px!important;min-width:146px!important;width:146px!important;}
.st-key-min3314_nav_slot nav.min311-nav{position:static!important;inset:auto!important;background:transparent!important;border:0!important;box-shadow:none!important;margin:0!important;padding:2px 0!important;display:flex!important;flex-wrap:wrap!important;gap:3px!important;}
.st-key-min3314_nav_slot nav.min311-nav a{white-space:nowrap;font-size:12px!important;}
.st-key-min3314_nav_slot [data-testid="stElementContainer"]:has(nav.min311-nav){position:static!important;inset:auto!important;}
.st-key-min3314_nav_slot .st-key-min33162_open_stats button,
.st-key-min33162_stats_menu [data-testid="stButtonGroup"] button{font-size:12px!important;min-height:32px!important;padding:4px 8px!important;white-space:nowrap!important;}
.st-key-min3314_nav_slot .st-key-min33162_open_stats button{background:transparent!important;border:0!important;border-left:1px solid var(--line,#34414f)!important;border-radius:0!important;color:var(--txt,#dce4ee)!important;}
.st-key-min3314_nav_slot .st-key-min33162_open_stats button:hover{color:var(--accent,#55d1b3)!important;background:var(--line2,#283747)!important;}
.st-key-min33162_stats_menu [data-testid="stButtonGroup"]{flex-wrap:wrap!important;gap:3px!important;}
.stApp:has(.st-key-min3314_nav_slot) [id^="min311-"],
.stApp:has(.st-key-min3314_nav_slot) [id^="phr-snapshot-"]{scroll-margin-top:var(--min33162-anchor-offset,105px)!important;}
@media(max-width:700px){
 .st-key-min3314_nav_slot [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important;gap:2px!important;}
 .st-key-min3314_nav_slot [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child{flex:1 1 100%!important;width:100%!important;}
 .st-key-min3314_nav_slot [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child{flex:0 1 auto!important;width:auto!important;min-width:146px!important;}
 .st-key-min3314_nav_slot .st-key-min33162_open_stats button{border-left:0!important;}
}
</style>'''


def browser_script(section=None):
    """Measure the real sticky rows; resume one explicit section after stats."""
    # JSON plus a whitelist means no user-provided JavaScript or selectors.
    if section is not None and section not in {k for k,_ in STANDARD} | {'broker','thesis'}:
        section = 'technical'
    return r'''<script>(function(){
 const section=__SECTION__;
 let w,d;try{w=window.parent;d=w.document;}catch(e){return;}
 let timer=0,ro=null,menu=null,main=null,app=null,done=!section,tries=0,stable=0,last=null;
 const live=(sel)=>Array.from(d.querySelectorAll(sel)).filter(n=>n.isConnected&&!n.closest('[data-stale="true"]')&&n.getClientRects().length);
 function stop(){if(timer)w.clearInterval(timer);if(ro)ro.disconnect();d.removeEventListener("scroll",measure,true);w.removeEventListener("resize",measure);}
 function measure(){
   if(!app||!menu||!main||!menu.isConnected||!main.isConnected)return;
   const a=main.getBoundingClientRect().height,b=menu.getBoundingClientRect().height;
   if(a>0&&b>0){const scrollport=menu.closest('[data-testid="stMain"]');const top=scrollport?scrollport.getBoundingClientRect().top:0;const offset=Math.max(0,Math.min(a,main.getBoundingClientRect().bottom-top));app.style.setProperty('--min33162-main-height',Math.ceil(offset)+'px');app.style.setProperty('--min33162-anchor-offset',Math.ceil(offset+b+10)+'px');}
 }
 function tick(){
   if(window.frameElement&&!window.frameElement.isConnected){stop();return;}
   const menus=live('.st-key-min3314_nav_slot,.st-key-min33162_stats_menu'),mains=live('.st-key-mega-nav');
   if(menus.length===1&&mains.length===1){
     if(menu!==menus[0]||main!==mains[0]){
       if(ro)ro.disconnect();menu=menus[0];main=mains[0];app=menu.closest('.stApp')||d.documentElement;
       if(w.ResizeObserver){ro=new w.ResizeObserver(measure);ro.observe(menu);ro.observe(main);}
     }
     measure();
     if(!done&&menu.matches('.st-key-min3314_nav_slot')){
       const links=live('nav.min311-nav a[href="#min311-'+section+'"]'),targets=live('[id="min311-'+section+'"]');
       if(links.length===1&&targets.length===1&&menu.contains(links[0])){
         if(last===targets[0])stable++;else{last=targets[0];stable=1;}
         if(stable>=2){done=true;measure();links[0].click();}
       }else{stable=0;last=null;}
     }
   }
   if(++tries>=300){w.clearInterval(timer);timer=0;if(!done)w.console.warn('MIN V33162: requested OnePage anchor unavailable',section);}
 }
 d.addEventListener('scroll',measure,true);w.addEventListener('resize',measure);timer=w.setInterval(tick,100);tick();window.addEventListener('pagehide',stop,{once:true});
})();</script>'''.replace('__SECTION__',json.dumps(section))


def inject(section=None):
    import streamlit.components.v1 as components
    components.html(browser_script(section),height=0)


def render_research_menu(st, items, render_links, goto):
    st.html(flat_css())
    left,right=st.columns([9,1.6],gap='small',vertical_alignment='center')
    with left:
        render_links()
    with right:
        if st.button(STATISTICS,key='min33162_open_stats',width='stretch'):
            return open_statistics(st.session_state,goto)
    inject(take_section(st.session_state,items))


def render_statistics_menu(st, index_codes, goto):
    state=st.session_state
    if RETURN_CODE not in state:
        state[RETURN_CODE]=state.get('selected_code')
    items=section_items(state.get(RETURN_CODE) or state.get('selected_code'),index_codes)
    labels=dict(items+[(STATS_ID,STATISTICS)])
    with st.container(key='min33162_stats_menu',gap=None):
        st.html(flat_css())
        if state.get(STATS_WIDGET) not in labels:
            state[STATS_WIDGET]=STATS_ID
        chosen=st.segmented_control('Menu cổ phiếu',list(labels),key=STATS_WIDGET,
                                   format_func=labels.__getitem__,label_visibility='collapsed')
        if chosen and chosen!=STATS_ID:
            return request_section(state,chosen,items,goto)
        inject()
