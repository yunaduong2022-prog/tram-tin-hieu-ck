"""Rendered SVG header regression: ticker > price, centered company, no overlap."""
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
                page.set_content(f.to_html(include_plotlyjs=True,full_html=True),wait_until="domcontentloaded",timeout=20000)
                page.locator('.annotation-text').first.wait_for()
                info=page.locator('.js-plotly-plot').evaluate('''g=>{const b=g.getBoundingClientRect(), texts=[...g.querySelectorAll('.annotation-text')];function box(e){if(!e)return null;const z=e.getBoundingClientRect();return {left:z.left-b.left,right:z.right-b.left,top:z.top-b.top,bottom:z.bottom-b.top,size:parseFloat(getComputedStyle(e).fontSize)}}function find(t){const spans=[...g.querySelectorAll('.annotation-text tspan')];return spans.filter(s=>s.textContent===t).sort((a,b)=>parseFloat(getComputedStyle(b).fontSize)-parseFloat(getComputedStyle(a).fontSize))[0] || texts.find(s=>s.textContent===t)}const l=g._fullLayout._size;return {ticker:box(find('PHR')),price:box(find('27,35')),delta:box(find('▼ -0.80 (-2.84%)')),company:box(find('CTCP Cao su Phước Hòa')),identity:box(texts[0]),plotTop:l.t,center:l.l+l.w/2,width:b.width,height:b.height};}''')
                q,price,c,delta=info['ticker'],info['price'],info['company'],info['delta']
                assert q and price and c and q['size']>price['size'],info
                assert q['right']<=price['left']+2,info
                for b in (info['identity'],c):assert b['top']>=-1 and b['bottom']<=info['plotTop']+1 and b['right']<=info['width']+1,info
                if not mobile:
                    assert delta and price['right']<delta['left'] and delta['right']<=c['left'],info
                    assert abs((c['left']+c['right'])/2-info['center'])<5 and c['size']==20,info
                    assert abs(c['bottom']-q['bottom'])<15,info
                    if width>=1140:assert c['right']<info['width']-248,info
                else:assert c['top']>q['top'],info
                assert abs(info['height']-(550 if mobile else 690))<2,info
                page.close()
    browser.close()
print('V3201 rendered header checks passed (16 cases)')
