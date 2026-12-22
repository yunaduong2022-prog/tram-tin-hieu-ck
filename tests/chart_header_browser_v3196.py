"""Measure actual SVG quote, change and company positions; reserve toolbar space."""
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_chart_header_v3195 import example
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser=p.chromium.launch(**({'executable_path':os.environ['CHROMIUM_PATH']} if os.environ.get('CHROMIUM_PATH') else {}))
    for theme in ('plotly_white','plotly_dark'):
        for width in (1500,1140,900,420):
            mobile=width==420
            for n in (2,4):
                f,_=example(mobile,n,theme)
                page=browser.new_page(viewport={'width':width,'height':900})
                page.set_content(f.to_html(include_plotlyjs=True,full_html=True))
                a=page.locator('.annotation-text').first;a.wait_for()
                info=a.evaluate('''e=>{const g=document.querySelector('.js-plotly-plot'),b=g.getBoundingClientRect(),r=e.getBoundingClientRect(),sp=[...e.querySelectorAll('tspan')];function box(t){let x=sp.filter(s=>s.textContent===t).sort((a,b)=>parseFloat(getComputedStyle(b).fontSize)-parseFloat(getComputedStyle(a).fontSize))[0];if(!x)return null;let z=x.getBoundingClientRect();return {left:z.left-b.left,right:z.right-b.left,top:z.top-b.top,bottom:z.bottom-b.top,size:parseFloat(getComputedStyle(x).fontSize)}}return {quote:box('PHR | 27,35'),delta:box('▼ -0.80 (-2.84%)'),company:box('CTCP Cao su Phước Hòa'),top:r.top-b.top,bottom:r.bottom-b.top,plotTop:g._fullLayout._size.t,width:b.width,height:b.height,right:r.right-b.left};}''')
                q,c,d=info['quote'],info['company'],info['delta']
                assert q['size']==(24 if mobile else 28),info
                assert info['top']>=0 and info['bottom']<=info['plotTop'] and info['right']<=info['width'],info
                if not mobile:
                    assert q['right']<d['left']<d['right']<c['left'],info
                    assert abs(c['bottom']-q['bottom'])<8 and c['size']==17,info
                    assert c['left']-q['left']>300,info
                    if width>=1140:assert c['right']<info['width']-248,info
                else:assert c['top']>q['top'],info
                assert abs(info['height']-(550 if mobile else 690))<2,info
                page.close()
    browser.close()
print('V3196 rendered header checks passed (16 cases)')
