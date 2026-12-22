"""Check actual Plotly SVG fonts and header bounds on both themes and mobile."""
from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_chart_header_v3195 import example
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    launch={'executable_path':os.environ['CHROMIUM_PATH']} if os.environ.get('CHROMIUM_PATH') else {}
    browser=p.chromium.launch(**launch)
    for mobile in (False,True):
        for theme in ('plotly_white','plotly_dark'):
            for n in (2,4):
                f,_=example(mobile,n,theme)
                page=browser.new_page(viewport={'width':420 if mobile else 1500,'height':900})
                page.set_content(f.to_html(include_plotlyjs=True,full_html=True))
                a=page.locator('.annotation-text').first;a.wait_for()
                info=a.evaluate('''e=>{const r=e.getBoundingClientRect(),g=document.querySelector('.js-plotly-plot'),b=g.getBoundingClientRect();const spans=[...e.querySelectorAll('tspan')];return {quote:spans.filter(x=>x.textContent==='27,35'||x.textContent==='PHR | 27,35').map(x=>parseFloat(getComputedStyle(x).fontSize)),detail:spans.filter(x=>x.textContent.includes('Dữ liệu')).map(x=>parseFloat(getComputedStyle(x).fontSize)),top:r.top-b.top,bottom:r.bottom-b.top,plotTop:g._fullLayout._size.t,right:r.right-b.left,width:b.width,height:b.height};}''')
                base=12 if mobile else 14
                assert max(info['quote'])==base*2 and base in info['detail'],info
                assert info['top']>=0 and info['bottom']<=info['plotTop'] and info['right']<=info['width'],info
                assert abs(info['height']-(550 if mobile else 690))<2,info
                page.close()
    browser.close()
print('V3195 rendered header checks passed (8 cases)')
