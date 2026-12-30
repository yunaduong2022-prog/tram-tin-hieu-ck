"""Real Streamlit + native nav + original OnePage links; fixture sections, no live data."""
import os,socket,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
SCRIPT='''import sys
sys.path.insert(0, ROOT_PATH)
import streamlit as st
import nav as NAV
import stock_flat_navigation_v33162 as F
from stock_navigation_v311 import nav,anchor
from stock_research_unified_v3172 import NAV as PHR_NAV
# Deterministic provider catalog for real browser navigation; no network.
import stock_research_hose_v3318f3e2 as hose_scope
hose_scope.catalog=lambda *a,**k:{'stocks':{'HPG':{}}}
st.set_page_config(layout='wide')
st.session_state.setdefault('selected_code','PHR')
main,sub=NAV.render_nav()
st.caption('ROUTE:'+str(main)+'/'+str(sub))
if main=='Cổ phiếu' and sub=='Biểu đồ':
    code=st.session_state['selected_code']
    items=F.section_items(code,{'VNINDEX'},phr_items=PHR_NAV)
    from company_profile_v3318f3e2d import menu as profile_menu
    if 'broker' in dict(items):items=profile_menu(items)
    # Real Streamlit wrapper nesting: the navigation parent is shorter than the page.
    with st.container(key='min33163_short_outer',gap=None):
        with st.container(key='min3314_nav_slot',gap=None):
            F.render_research_menu(st,items,lambda:nav(st,items),NAV.goto)
    anchor(st,'technical')
    choices=['PHR','HPG','VNINDEX']
    chosen=st.selectbox('Mã cổ phiếu',choices,index=choices.index(code),key='fixture_symbol')
    if chosen!=code:
        st.session_state['selected_code']=chosen
        st.rerun()
    st.caption('SYMBOL:'+code)
    st.html('<div style="height:650px">Chart fixture</div>')
    for k,label in items:
        if k=='technical':continue
        anchor(st,k)
        st.html('<section style="height:500px">Section '+label+'</section>')
    st.html('<div style="height:500px"></div>')
elif main=='Cổ phiếu' and sub=='Thống kê giao dịch':
    F.render_statistics_menu(st,{'VNINDEX'},NAV.goto)
    st.caption('STATISTICS_RENDERER')
    if st.button('Simulate statistics selection HPG'):
        st.session_state['selected_code']='HPG'
        st.rerun()
    if st.button('Open HPG directly'):
        st.session_state['selected_code']='HPG'
        NAV.goto('Cổ phiếu','Biểu đồ')
'''


def run():
    with tempfile.TemporaryDirectory(prefix='min33162-') as tmp:
        folder=Path(tmp);script=folder/'fixture.py';script.write_text(SCRIPT.replace('ROOT_PATH',repr(str(ROOT))),encoding='utf8')
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        log=folder/'server.log'
        with log.open('w+',encoding='utf8') as out:
            proc=subprocess.Popen([sys.executable,'-m','streamlit','run',str(script),'--server.headless=true','--server.address=127.0.0.1',f'--server.port={port}','--server.fileWatcherType=none','--browser.gatherUsageStats=false'],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT)
            try:
                for _ in range(100):
                    if proc.poll() is not None:raise RuntimeError('Streamlit exited')
                    try:
                        with urllib.request.urlopen(url+'/_stcore/health',timeout=1):break
                    except OSError:time.sleep(.3)
                else:raise RuntimeError('Streamlit startup timeout')
                with sync_playwright() as p:
                    b=p.chromium.launch(headless=True,executable_path=os.getenv('MIN_CHROMIUM_PATH') or None,args=['--no-sandbox'])
                    try:
                        page=b.new_page(viewport={'width':1536,'height':900});page.set_default_timeout(30000);page.goto(url)
                        def route(sub):
                            expect(page.get_by_text('ROUTE:Cổ phiếu/'+sub,exact=True)).to_be_visible()
                            expect(page.locator('[data-testid="stException"]')).to_have_count(0)
                            expect(page.locator('.st-key-nav-sub')).to_have_count(0)
                        main=page.locator('.st-key-mega-nav [data-testid="stButtonGroup"]').first
                        expect(main.locator('button')).to_have_count(9)
                        expect(main.locator('button').nth(0)).to_contain_text('Trang chủ')
                        expect(main.locator('button').nth(1)).to_contain_text('Bản tin sáng')
                        main.get_by_text('Cổ phiếu',exact=False).click();route('Biểu đồ')
                        menu=page.locator('.st-key-min3314_nav_slot');links=menu.locator('nav.min311-nav a')
                        expect(links).to_have_count(11);expect(links.first).to_contain_text('Kỹ thuật');expect(page.get_by_text('SYMBOL:PHR',exact=True)).to_be_visible()
                        stats=menu.get_by_role('button',name='Thống kê giao dịch',exact=True);expect(stats).to_be_visible()
                        # On desktop, the stats button and anchor menu occupy the same row.
                        page.wait_for_function('''() => {const a=document.querySelector('.st-key-min3314_nav_slot nav.min311-nav');const b=document.querySelector('.st-key-min33162_open_stats button');if(!a||!b)return false;const x=a.getBoundingClientRect(),y=b.getBoundingClientRect();return x.width>0&&y.width>0&&x.right<=y.left+2&&Math.abs((x.top+x.bottom-y.top-y.bottom)/2)<24}''')
                        # Link remains an in-page fragment, not a second page or a full rerun.
                        menu.locator('a[href="#min311-finance"]').click();page.wait_for_function('location.hash==="#min311-finance"')
                        expect(page.get_by_text('SYMBOL:PHR',exact=True)).to_have_count(1)
                        page.wait_for_function('''() => {const a=document.querySelector('.st-key-min3314_nav_slot');const b=document.querySelector('.st-key-mega-nav');if(!a||!b)return false;const x=a.getBoundingClientRect(),y=b.getBoundingClientRect();return x.top>=y.bottom-3&&x.top<250}''')
                        # Test before clicking: Playwright's click auto-scroll must not hide a missing sticky menu.
                        def reachable(section, active=False):
                            page.wait_for_function("""({section,active}) => {
                                const m=document.querySelector('.st-key-min3314_nav_slot');
                                const a=m&&m.querySelector('a[href="#min311-'+section+'"]');
                                if(!a)return false;
                                const r=m.getBoundingClientRect(),q=a.getBoundingClientRect();
                                const hit=document.elementFromPoint(q.left+q.width/2,q.top+q.height/2);
                                return r.top>=-2&&r.top<250&&r.bottom<innerHeight&&q.width>0&&q.height>0&&a.contains(hit)&&(!active||a.getAttribute('aria-current')==='location');
                            }""",arg={'section':section,'active':active})
                        for section in ('company-profile','overview','finance','valuation','events','thesis','technical','chart','overview'):
                            reachable(section)
                            menu.locator('a[href="#min311-'+section+'"]').click()
                            page.wait_for_function('(s)=>location.hash==="#min311-"+s',arg=section)
                            reachable(section,True)
                            page.wait_for_function("""s=>{const t=document.getElementById('min311-'+s),m=document.querySelector('.st-key-min3314_nav_slot');return t&&m&&t.getBoundingClientRect().top>=m.getBoundingClientRect().bottom-5&&t.getBoundingClientRect().top<innerHeight}""",arg=section)
                        # Ensure the stats control is also genuinely clickable while pinned.
                        page.wait_for_function("""()=>{const b=document.querySelector('.st-key-min33162_open_stats button');if(!b)return false;const r=b.getBoundingClientRect();return b.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))}""")
                        expect(stats).to_be_visible();stats.click();route('Thống kê giao dịch')
                        sm=page.locator('.st-key-min33162_stats_menu');expect(sm.locator('[data-testid="stButtonGroup"] button')).to_have_count(12);expect(page.get_by_text('STATISTICS_RENDERER',exact=True)).to_be_visible()
                        page.get_by_role('button',name='Simulate statistics selection HPG').click();route('Thống kê giao dịch')
                        sm.locator('button').filter(has_text='Hồ sơ DN').click();route('Biểu đồ')
                        expect(page.get_by_text('SYMBOL:PHR',exact=True)).to_have_count(1)
                        page.wait_for_function('location.hash==="#min311-company-profile"')
                        page.wait_for_function('''() => {const e=document.getElementById('min311-company-profile'),m=document.querySelector('.st-key-min3314_nav_slot');return e&&m&&e.getBoundingClientRect().top>=m.getBoundingClientRect().bottom-5&&e.getBoundingClientRect().top<innerHeight}''')
                        # Stats retains its independent route and existing direct-open behavior.
                        stats.click();route('Thống kê giao dịch');page.get_by_role('button',name='Open HPG directly').click();route('Biểu đồ')
                        expect(page.get_by_text('SYMBOL:HPG',exact=True)).to_have_count(1);expect(links).to_have_count(11)
                        page.set_viewport_size({'width':390,'height':844})
                        menu.locator('a[href="#min311-technical"]').click();page.wait_for_function('location.hash==="#min311-technical"')
                        expect(stats).to_be_visible();page.wait_for_function('''() => {const e=document.querySelector('.st-key-min3314_nav_slot');const b=document.querySelector('.st-key-min33162_open_stats button');if(!e||!b)return false;const r=b.getBoundingClientRect();return e.scrollWidth<=e.clientWidth+3&&r.left>=0&&r.right<=innerWidth+3}''')
                        # A return via the main tab defaults to the chart, even after statistics.
                        stats.click();route('Thống kê giao dịch');main.get_by_text('Trang chủ',exact=False).click();expect(page.get_by_text('ROUTE:Trang chủ/None',exact=True)).to_have_count(1)
                        main.get_by_text('Cổ phiếu',exact=False).click();route('Biểu đồ')
                    finally:b.close()
            except Exception:
                out.flush();print(log.read_text(encoding='utf8',errors='replace')[-16000:],file=sys.stderr);raise
            finally:
                proc.terminate()
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
    print('STOCK_FLAT_V33162_BROWSER_SUCCESS')
    print('STOCK_STICKY_V33163_BROWSER_SUCCESS')

if __name__=='__main__':run()
