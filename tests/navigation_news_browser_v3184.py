"""Chromium navigation fixture with actual production nav, anchors and native theme JS."""
import ast,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from stock_navigation_v311 import anchor,nav
from stock_research_unified_v3172 import NAV
from stock_research_premium_v3172 import css
ROOT=Path(__file__).resolve().parents[1]
class St:
    def __init__(self):self.parts=[]
    def html(self,s):self.parts.append(s)
st=St();nav(st,NAV);nav_html=''.join(st.parts)
# Events now follow broker and precede thesis in the PHR renderer.
order=['chart','technical','overview','finance','valuation','sector-strength','flow','broker','events','thesis']
# Every production menu entry must have one visible fixture anchor. A new section
# must be represented in physical render order, not silently skipped by the test.
assert order == [key for key,_ in NAV], (order, NAV)
assert len(order) == len(set(order)), 'Duplicate fixture anchors'
st=St()
for k in order:
    anchor(st,k)
    if k=='chart':st.html('<div id="phr-snapshot-top"><a href="#phr-snapshot-minkq">Finance shortcut</a></div>')
    if k=='finance':st.html('<div id="phr-snapshot-minkq">Finance detail</div>')
    st.html(f'<section style="height:720px" id="visible-{k}">{k}</section>')
sections=''.join(st.parts)
tree=ast.parse((ROOT/'theme.py').read_text(encoding='utf-8-sig'))
js=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_MIN283_JS' for t in n.targets)).replace('export default function','function mount',1)
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=os.getenv('MIN_CHROMIUM_PATH') or None,args=['--no-sandbox'])
    for dark in (True,False):
        for width in (1280,390):
            page=browser.new_page(viewport={'width':width,'height':800})
            page.set_content('<style>body{margin:0}nav.min311-nav{position:sticky;top:0;z-index:3;background:white}section{border-bottom:1px solid gray}#min283-native-probe{background:#fff;height:1px}</style>'+css(dark)+'<div id="min283-native-probe"></div>'+nav_html+sections+'<div style="height:500px"></div>')
            page.evaluate('''() => {'''+js+'''\nwindow.cleanupNav=mount({parentElement:document.body,data:{reported:'light'},setStateValue:()=>{}});}''')
            menu=page.locator('nav.min311-nav');active=menu.locator('[aria-current="location"]')
            for k,_ in NAV:
                link=menu.locator(f'a[href="#min311-{k}"]');link.click();expect(active).to_have_count(1);expect(active).to_have_attribute('href',f'#min311-{k}')
                page.wait_for_function('(k)=>{let b=document.getElementById("min311-"+k).getBoundingClientRect();return b.top>=0 && b.top<innerHeight}',arg=k)
            # Explicit click locks correct menu after section reordering.
            menu.locator('a[href="#min311-overview"]').click();expect(active).to_have_attribute('href','#min311-overview')
            # Manual scroll (wheel or scrollbar) follows visible anchor, not the old URL.
            page.wait_for_function('location.hash === "#min311-overview"')
            page.wait_for_timeout(950)
            page.evaluate('document.dispatchEvent(new WheelEvent("wheel"));document.getElementById("min311-events").scrollIntoView()')
            expect(active).to_have_attribute('href','#min311-events')
            # Exercise an expanded sticky menu: click-derived scroll margin can
            # exceed the old manual-scroll threshold on narrow/wrapped layouts.
            page.add_style_tag(content='nav.min311-nav{min-height:180px!important;box-sizing:border-box!important}')
            menu.locator('a[href="#min311-events"]').click();expect(active).to_have_attribute('href','#min311-events')
            page.wait_for_function('location.hash === "#min311-events"')
            menu.locator('a[href="#min311-overview"]').click();expect(active).to_have_attribute('href','#min311-overview')
            page.wait_for_function('location.hash === "#min311-overview"')
            page.wait_for_timeout(950)
            page.evaluate('document.dispatchEvent(new WheelEvent("wheel"));document.getElementById("min311-events").scrollIntoView({block:"start",behavior:"instant"})')
            page.wait_for_function('''() => {const a=document.getElementById("min311-events");const y=a.getBoundingClientRect().top;return Math.abs(y-parseFloat(getComputedStyle(a).scrollMarginTop))<3;}''')
            expect(active).to_have_count(1);expect(active).to_have_attribute('href','#min311-events')
            # Scroll back to CTCK without changing the explicit URL hash.
            page.evaluate('document.dispatchEvent(new WheelEvent("wheel"));document.getElementById("min311-broker").scrollIntoView({block:"start",behavior:"instant"})')
            expect(active).to_have_count(1);expect(active).to_have_attribute('href','#min311-broker')
            menu.locator('a[href="#min311-chart"]').click();page.get_by_text('Finance shortcut').click();expect(active).to_have_attribute('href','#min311-finance')
            page.evaluate('window.cleanupNav()');page.close()
    browser.close()
print(f'PASS: {len(NAV)} navigation links, manual scroll, shortcut, light/dark, desktop/mobile (fixture).')
