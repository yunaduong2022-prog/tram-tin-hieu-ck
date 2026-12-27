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
    from stock_research_layout_v3318f3e1a import enabled, NAV
    if enabled(code):return list(NAV)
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
/* V33163: pin the live menu against the viewport, reserve only its own wrapper. */
.stApp [data-min33163-holder="true"]{min-height:var(--min33163-reserve)!important;position:static!important;overflow:visible!important;}
:is(.st-key-min3314_nav_slot,.st-key-min33162_stats_menu)[data-min33163-pinned="true"]{
 position:fixed!important;inset:auto!important;top:var(--min33163-y)!important;left:var(--min33163-x)!important;
 width:var(--min33163-width)!important;max-width:var(--min33163-width)!important;z-index:998!important;
 box-shadow:0 3px 9px #0003!important;}
.st-key-min3314_nav_slot nav.min311-nav a[data-min33163-active="true"]{
 color:var(--accent,#55d1b3)!important;background:var(--line2,#283747)!important;border-bottom-color:var(--accent,#55d1b3)!important;}
.st-key-min3314_nav_slot nav.min311-nav a[data-min33163-active="false"]{
 color:var(--txt,#dce4ee)!important;background:transparent!important;border-bottom-color:transparent!important;box-shadow:none!important;}
</style>'''


def browser_script(section=None):
    """Measure the real sticky rows; resume one explicit section after stats."""
    # JSON plus a whitelist means no user-provided JavaScript or selectors.
    if section is not None and section not in {k for k,_ in STANDARD} | {'broker','thesis','company-profile'}:
        section = 'technical'
    return r'''<script>(function(){
 const section=__SECTION__;
 let w,d;try{w=window.parent;d=w.document;}catch(e){return;}
 const frame=window.frameElement, key='__min33163Sticky';
 if(w[key])w[key]();
 let menu=null,main=null,app=null,holder=null,done=!section,stable=0,last=null,raf=0,ro=null,timer=0,disposed=false;
 const selector='.st-key-min3314_nav_slot,.st-key-min33162_stats_menu';
 const live=(sel)=>Array.from(d.querySelectorAll(sel)).filter(n=>n.isConnected&&!n.closest('[data-stale="true"]')&&n.getClientRects().length);
 const css=(node,k,v)=>{if(node&&node.style.getPropertyValue(k)!==v)node.style.setProperty(k,v);};
 const rect=n=>n.getBoundingClientRect();
 function clearPin(){
   if(menu){menu.removeAttribute('data-min33163-pinned');for(const k of ['--min33163-x','--min33163-y','--min33163-width'])menu.style.removeProperty(k);}
   if(holder){holder.removeAttribute('data-min33163-holder');holder.style.removeProperty('--min33163-reserve');}
 }
 function unbind(){clearPin();if(ro)ro.disconnect();ro=null;menu=null;holder=null;main=null;}
 function stop(){if(disposed)return;disposed=true;unbind();if(timer)w.clearInterval(timer);if(raf)w.cancelAnimationFrame(raf);d.removeEventListener('scroll',schedule,true);d.removeEventListener('click',click,true);w.removeEventListener('resize',schedule);w.removeEventListener('popstate',onHistory);window.removeEventListener('pagehide',stop);if(w[key]===stop)delete w[key];}
 w[key]=stop;
 function safeHolder(n){
   // A nav-only wrapper stays in flow, even when the original live widget is fixed.
   // Never reserve the height of a block that also owns the chart or other content.
   const p=n.parentElement;
   if(p&&p!==d.body&&p.children.length===1&&p.firstElementChild===n)return p;
   return null;
 }
 function topEdge(){
   const port=menu.closest('[data-testid="stMain"]');let top=port?Math.max(0,rect(port).top):0;
   const header=live('[data-testid="stHeader"]')[0];
   if(header){const h=rect(header);if(h.top<=top+2&&h.bottom>top&&h.bottom<150)top=h.bottom;}
   if(main){const r=rect(main);if(r.top<=top+3&&r.bottom>top&&r.height<200)top=r.bottom;}
   return Math.ceil(top);
 }
 function targets(){if(!menu)return [];return Array.from(menu.querySelectorAll('nav.min311-nav a[href^="#min311-"]')).map(a=>{
   const id=a.getAttribute('href').slice(1), nodes=live('[id="'+id+'"]');return {a,t:nodes.length===1?nodes[0]:null};
 }).filter(x=>x.t);}
 function active(){const pairs=targets();if(!pairs.length)return;const edge=rect(menu).bottom+25;const sorted=pairs.slice().sort((a,b)=>rect(a.t).top-rect(b.t).top);let current=sorted[0];for(const pair of sorted)if(rect(pair.t).top<=edge)current=pair;
   for(const {a} of pairs){const yes=a===current.a;const value=yes?'true':'false';if(a.getAttribute('data-min33163-active')!==value)a.setAttribute('data-min33163-active',value);if(yes){if(a.getAttribute('aria-current')!=='location')a.setAttribute('aria-current','location');}else if(a.hasAttribute('aria-current'))a.removeAttribute('aria-current');}
 }
 function measure(){
   if(!menu||!menu.isConnected)return;
   const top=topEdge();let m=rect(menu);
   if(holder&&holder.isConnected){
     const h=rect(holder);const pinned=menu.getAttribute('data-min33163-pinned')==='true';
     if(h.top<=top+1&&m.height>0&&h.width>0){
       // Keep the original element and React handlers: no clone, no DOM reparenting.
       css(holder,'--min33163-reserve',Math.ceil(m.height)+'px');holder.setAttribute('data-min33163-holder','true');
       css(menu,'--min33163-x',h.left+'px');css(menu,'--min33163-width',h.width+'px');css(menu,'--min33163-y',top+'px');
       if(!pinned)menu.setAttribute('data-min33163-pinned','true');
       m=rect(menu);css(holder,'--min33163-reserve',Math.ceil(m.height)+'px');
     }else if(pinned){clearPin();m=rect(menu);}
   }
   // Direct root children have a long containing block: native sticky fallback.
   const port=menu.closest('[data-testid="stMain"]');const relative=Math.max(0,top-(port?Math.max(0,rect(port).top):0));
   css(app,'--min33162-main-height',relative+'px');css(app,'--min33162-anchor-offset',Math.ceil(relative+m.height+10)+'px');
   active();
 }
 function jump(target,href,writeHash){
   if(writeHash&&w.location.hash!==href)w.history.pushState(null,'',href);
   measure();target.scrollIntoView({block:'start',inline:'nearest',behavior:'instant'});measure();
   // If an existing header is present, never allow it to cover the target.
   const delta=rect(target).top-rect(menu).bottom-10;
   if(Math.abs(delta)>2){let port=target.parentElement;while(port&&port!==d.body&&!(port.scrollHeight>port.clientHeight+1&&/auto|scroll|overlay/.test(w.getComputedStyle(port).overflowY)))port=port.parentElement;if(port&&port!==d.body)port.scrollBy(0,delta);else w.scrollBy(0,delta);measure();}
   schedule();
 }
 function click(e){if(e.defaultPrevented||e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||!menu)return;
   const a=e.target.closest&&e.target.closest('nav.min311-nav a[href^="#min311-"]');if(!a||!menu.contains(a))return;
   const pair=targets().find(x=>x.a===a);if(!pair)return;
   e.preventDefault();e.stopImmediatePropagation();jump(pair.t,a.getAttribute('href'),true);
 }
 function onHistory(){const pair=targets().find(x=>x.a.getAttribute('href')===w.location.hash);if(pair)jump(pair.t,w.location.hash,false);}
 function tick(){
   if(disposed)return;if(frame&&!frame.isConnected){stop();return;}
   const menus=live(selector),mains=live('.st-key-mega-nav');
   if(menus.length!==1||mains.length!==1){if(menu&&!menu.isConnected)unbind();return;}
   if(menu!==menus[0]||main!==mains[0]){
     unbind();menu=menus[0];main=mains[0];app=menu.closest('.stApp')||d.documentElement;holder=safeHolder(menu);
     if(w.ResizeObserver){ro=new w.ResizeObserver(schedule);ro.observe(menu);ro.observe(main);if(holder)ro.observe(holder);}
   }
   measure();
   if(!done&&menu.matches('.st-key-min3314_nav_slot')){
     const links=live('nav.min311-nav a[href="#min311-'+section+'"]'),targets=live('[id="min311-'+section+'"]');
     if(links.length===1&&targets.length===1&&menu.contains(links[0])){
       if(last===targets[0])stable++;else{last=targets[0];stable=1;}
       if(stable>=2){done=true;jump(targets[0],links[0].getAttribute('href'),true);}
     }else{stable=0;last=null;}
   }
 }
 function schedule(){if(!disposed&&!raf)raf=w.requestAnimationFrame(()=>{raf=0;tick();});}
 d.addEventListener('scroll',schedule,true);d.addEventListener('click',click,true);w.addEventListener('resize',schedule);w.addEventListener('popstate',onHistory);timer=w.setInterval(tick,200);tick();window.addEventListener('pagehide',stop,{once:true});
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
    from company_profile_v3318f3e2d import menu as profile_menu
    if 'broker' in dict(items):items=profile_menu(items)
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
