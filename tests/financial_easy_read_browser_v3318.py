"""Render actual PHR data (CI), or an explicitly synthetic test fixture (--fixture)."""
import sys, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from financial_easy_read_v3318 import render_html
fixture='--fixture' in sys.argv
if fixture:
    from test_financial_easy_read_v3318 import P as parts,Q as rows
else:
    from stock_research_unified_v3172 import load_parts
    from stock_research_premium_v3172 import financial_rows
    parts=load_parts()[1];rows=financial_rows(parts['earnings'],'Quý')
with sync_playwright() as p:
    kwargs={'headless':True,'args':['--no-sandbox']}
    if os.getenv('MIN_TEST_CHROMIUM'):kwargs['executable_path']=os.environ['MIN_TEST_CHROMIUM']
    browser=p.chromium.launch(**kwargs);page=browser.new_page()
    for dark in (True,False):
        page.set_viewport_size({'width':1440,'height':1000})
        page.set_content('<meta charset="utf-8"><body style="font-family:Arial,sans-serif;background:'+('#131923' if dark else '#f4f7f8')+';margin:14px">'+render_html('PHR',parts,rows,dark)+'</body>')
        panels=page.locator('.f18-panel');expect(panels).to_have_count(6)
        a,b=panels.nth(0).bounding_box(),panels.nth(1).bounding_box();assert a and b and abs(a['y']-b['y'])<2 and b['x']>a['x']
        assert page.locator('.f18-panel').nth(2).locator('svg').count()==1
        panel=panels.nth(2);panel.locator('summary').click();expect(panel.locator('table')).to_be_visible();panel.locator('summary').click()
        if os.getenv('MIN_PREVIEW_OUT'):page.screenshot(path=str(Path(os.environ['MIN_PREVIEW_OUT'])/('dark.png' if dark else 'light.png')),full_page=True)
        page.set_viewport_size({'width':390,'height':844});a,b=panels.nth(0).bounding_box(),panels.nth(1).bounding_box();assert a and b and abs(a['x']-b['x'])<2 and b['y']>a['y']
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 2')
    browser.close()
print('FINANCIAL_EASY_READ_V3318_BROWSER_FIXTURE_SUCCESS' if fixture else 'FINANCIAL_EASY_READ_V3318_BROWSER_SUCCESS')
