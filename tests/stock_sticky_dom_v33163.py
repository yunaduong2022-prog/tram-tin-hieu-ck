import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import stock_flat_navigation_v33162 as M
from playwright.sync_api import sync_playwright
items=['technical','chart','overview','finance','valuation','sector-strength','flow','broker','events','thesis']
links=''.join(f'<a href="#min311-{i}">{i}</a>' for i in items)
sections=''.join(f'<div id="min311-{i}"></div><section>{i}</section>' for i in items)
html='''<style>body{margin:0}.stApp{--bg2:#181e29;--txt:white}.st-key-mega-nav{background:#eee;height:44px}header{position:fixed;top:0;height:58px;background:#ddd;z-index:1000;width:100%} [data-testid=stMain]{position:absolute;inset:58px 0 0;overflow:auto} [data-testid=stMainBlockContainer]{padding:0 20px} [data-testid=stHorizontalBlock]{display:flex} nav a{padding:6px 8px;color:#ddd} button{width:100%} section{height:650px} .short{overflow:hidden} .brand{height:120px}</style>'''+M.flat_css()+f'''<div class=stApp><header data-testid=stHeader>header</header><main data-testid=stMain><div data-testid=stMainBlockContainer><div class=brand>brand</div><div class=st-key-mega-nav>main</div><div class=short><div data-testid=stLayoutWrapper><div class=st-key-min3314_nav_slot><div data-testid=stHorizontalBlock><div data-testid=stColumn><nav class=min311-nav>{links}</nav></div><div data-testid=stColumn><div class=st-key-min33162_open_stats><button>Thống kê giao dịch</button></div></div></div></div></div></div>{sections}<section></section></div></main></div>'''
js=M.browser_script().removeprefix('<script>').removesuffix('</script>')
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,executable_path=os.getenv('MIN_CHROMIUM_PATH') or None,args=['--no-sandbox']);page=b.new_page(viewport={'width':1536,'height':900});page.set_content(html);page.add_script_tag(content=js)
 menu=page.locator('.st-key-min3314_nav_slot')
 def check(k):
  page.wait_for_function('''k=>{const m=document.querySelector('.st-key-min3314_nav_slot'),a=document.querySelector('a[href="#min311-'+k+'"]'),t=document.getElementById('min311-'+k),r=m.getBoundingClientRect(),s=a.getBoundingClientRect(),v=t.getBoundingClientRect();return r.top>=57&&r.top<100&&r.bottom<innerHeight&&v.top>=r.bottom-2&&v.top<innerHeight&&a.getAttribute('aria-current')==='location'&&document.elementFromPoint(s.x+s.width/2,s.y+s.height/2)===a}''',arg=k,timeout=5000)
 for k in ['overview','finance','valuation','events','thesis','technical']:
  menu.locator(f'a[href="#min311-{k}"]').click();check(k)
 print('PASS nested clipping wrappers, six sections, target clearance and hit testing')
 page.evaluate("document.querySelector('[data-testid=stMain]').scrollTop=0")
 page.wait_for_function("!document.querySelector('.st-key-min3314_nav_slot').hasAttribute('data-min33163-pinned')")
 page.set_viewport_size({'width':390,'height':844});menu.locator('a[href="#min311-finance"]').click();check('finance')
 page.wait_for_function("document.querySelector('.st-key-min3314_nav_slot').getBoundingClientRect().right<=innerWidth")
 print('PASS return to natural flow, mobile resize')
 page.evaluate("window.clickCount=0;document.querySelector('button').addEventListener('click',()=>window.clickCount++)")
 menu.get_by_role('button').click();assert page.evaluate('window.clickCount')==1
 page.evaluate("document.querySelector('.short').remove()")
 page.add_script_tag(content=js);assert page.locator('[data-min33163-pinned]').count()==0
 print('STOCK_STICKY_V33163_DOM_SUCCESS')
 b.close()
