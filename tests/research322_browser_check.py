"""Browser geometry and visibility checks. --static uses HTML fixture, not Streamlit."""
from pathlib import Path
import os,sys,types
from playwright.sync_api import sync_playwright
STATIC='--static' in sys.argv
if STATIC:
    # Only Streamlit cache decorators are stubbed; production HTML and grades are real.
    st=types.ModuleType('streamlit');st.cache_data=lambda *a,**k:lambda f:f;st.cache_resource=st.cache_data;sys.modules['streamlit']=st
    from research322_browser_fixture import header,figure,A,SCORE,CSS,forecast_zones,overview
    from vip_score_bridge import _panel_html
    markup='<html><meta charset="UTF-8"><style>*{box-sizing:border-box}body{font:14px Arial;margin:12px;--card:#202734;--bg2:#151922;--line:#394252;--txt:#e6edf3;--muted:#a6b3c4;background:#151922;color:#e6edf3}.workspace{display:grid;grid-template-columns:minmax(0,2.2fr) minmax(0,1fr);gap:12px}.workspace>div{min-width:0}@media(max-width:600px){.workspace{grid-template-columns:1fr}}</style>'+CSS+'<div class="workspace"><div>'+header()+figure().to_html(full_html=False,include_plotlyjs=True,config={'responsive':True,'displayModeBar':True})+'</div><div>'+_panel_html(SCORE,mode='stock_side')+forecast_zones(A,23.1,'Ngày')+overview(A,None,lambda w:'—','GIẢM',40.4,'Ngày')+'</div></div></html>'
    dest=Path('/tmp/min322_browser_fixture.html');dest.write_text(markup);url=dest.as_uri()
else:url=os.environ.get('MIN322_BROWSER_URL','http://127.0.0.1:8502')
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=os.environ.get('CHROMIUM_PATH') or ('/usr/bin/chromium' if STATIC else None),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1600,'height':1000})
    if STATIC: page.set_content(markup,wait_until='domcontentloaded')
    else: page.goto(url,wait_until='domcontentloaded')
    page.locator('.mvs-side .mvs-score').first.wait_for(timeout=90000)
    for width in (1600,1280,900,390):
        page.set_viewport_size({'width':width,'height':1000});page.wait_for_timeout(800)
        for loc in ('.min322-head','.mvs-side','.mvs-side .mvs-grid','.min322-ma'):
            node=page.locator(loc).first;assert node.is_visible(),(width,loc)
            assert node.evaluate('(e) => e.scrollWidth <= e.clientWidth + 2'),(width,loc,node.evaluate('(e)=>[e.scrollWidth,e.clientWidth]'))
        scores=page.locator('.mvs-side .mvs-score');assert scores.count()==3
        assert [x.strip() for x in scores.all_text_contents()]==['88.6','29','47'],width
        assert all(scores.nth(i).is_visible() for i in range(3)),width
        assert page.locator('.min322-ma > span').count()==7
        assert page.locator('.min321-card').first.get_by_text('Mục tiêu kịch bản 2',exact=True).is_visible()
        # Plotly legend is separate from header and below main plot.
        legend=page.locator('.legend').first;legend.wait_for(timeout=30000)
        assert legend.is_visible()
        assert legend.bounding_box()['y']>=page.locator('.min322-head').bounding_box()['y']+page.locator('.min322-head').bounding_box()['height']
        plot=page.locator('.js-plotly-plot').first.bounding_box();lb=legend.bounding_box()
        assert lb['y']+lb['height']<=plot['y']+plot['height']+2,(width,lb,plot)
        print('PASS browser',width,'px', 'static HTML' if STATIC else 'Streamlit',flush=True)
    if not STATIC:
        page.set_viewport_size({'width':1600,'height':1000})
        # Explicitly collapse sidebar if Streamlit currently displays its collapse control.
        collapse=page.get_by_test_id('stSidebarCollapseButton')
        if collapse.count() and collapse.first.is_visible():
            collapse.first.click();page.wait_for_timeout(700)
            assert page.locator('.mvs-side .mvs-score').count()==3
            assert page.locator('.min322-head').evaluate('(e)=>e.scrollWidth<=e.clientWidth+2')
            print('PASS sidebar collapse',flush=True)
    browser.close()
