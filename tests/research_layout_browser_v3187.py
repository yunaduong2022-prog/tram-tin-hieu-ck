import os
from datetime import datetime
from playwright.sync_api import sync_playwright
from stock_research_unified_v3172 import load_parts
from stock_research_professional_v3171 import project_tracker,CSS as professional_css
from stock_research_premium_v3172 import css
from compact_research_v3177 import CSS as compact_css,business_html
from research_design_v3180 import land_labels
from emerald_research_v3179 import css as emerald_css
from research_layout_v3187 import CSS,business_layout,news_grid,flow_kpis
from news_sources_v3185 import validated_export,enrich,render_article,SEED
from stock_news_v3184 import VN

style,parts,_,_=load_parts()
now=datetime(2026,12,18,18,tzinfo=VN);rows,_=validated_export(SEED,'PHR',now)
news=news_grid(render_article(r) for r in enrich(rows,30,now))
business=business_layout(land_labels(business_html(project_tracker(parts['business']))))
with sync_playwright() as p:
    exe=os.environ.get('MIN_BROWSER_EXECUTABLE')
    browser=p.chromium.launch(headless=True,args=['--no-sandbox'],**({'executable_path':exe} if exe else {}))
    page=browser.new_page(viewport={'width':1440,'height':900})
    for dark in (True,False):
        page.set_viewport_size({'width':1440,'height':900})
        page.set_content(style+professional_css+css(dark)+compact_css+emerald_css(dark)+CSS+'<div id="phr-snapshot-top"></div><div class="phr-research">'+business+'</div>'+news+flow_kpis({'values':(-300e6,-1.98e9,None)},dark))
        grid=page.locator('.min3187-news-grid');cards=grid.locator('article')
        assert cards.count()==7
        a,b=cards.nth(0).bounding_box(),cards.nth(1).bounding_box();assert abs(a['y']-b['y'])<1 and b['x']>a['x']+a['width']
        land=page.locator('.v3187-business-grid > div').nth(0).bounding_box();projects=page.locator('.v3187-business-grid > div').nth(1).bounding_box();assert projects['x']>land['x']
        assert page.locator('.v3187-donut').evaluate('(e)=>getComputedStyle(e).backgroundImage').startswith('conic-gradient')
        page.set_viewport_size({'width':390,'height':844})
        a,b=cards.nth(0).bounding_box(),cards.nth(1).bounding_box();assert abs(a['x']-b['x'])<1 and b['y']>a['y']+a['height']
        land=page.locator('.v3187-business-grid > div').nth(0).bounding_box();projects=page.locator('.v3187-business-grid > div').nth(1).bounding_box();assert abs(land['x']-projects['x'])<1 and projects['y']>land['y']
    browser.close()
print('PASS: responsive news grid, business layout, donut and both palettes')
