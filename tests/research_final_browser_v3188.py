"""Test the actual snapshot helpers at desktop and mobile sizes; no remote requests."""
from datetime import date
from playwright.sync_api import sync_playwright,expect
from stock_research_unified_v3172 import load_parts
from stock_research_professional_v3171 import CSS as professional_css,project_tracker
from stock_research_premium_v3172 import css,compact_cash
from emerald_research_v3179 import css as emerald_css
from compact_research_v3177 import CSS as compact_css,business_html
from research_design_v3180 import land_labels
from research_layout_v3187 import CSS as layout_css,business_layout
from research_final_v3188 import CSS,quality_html,cash_html,risk_html
from valuation_refinement_v3176 import render_html,load_snapshot
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
style,parts,_,_=load_parts()
d=load_snapshot(ROOT/'data',date(2026,12,18));assert d
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,args=['--no-sandbox'])
    page=browser.new_page()
    for dark in (True,False):
        page.set_viewport_size({'width':1440,'height':900})
        body=business_layout(land_labels(business_html(project_tracker(parts['business']))))+quality_html(parts['quality'])+cash_html(compact_cash(parts['cash']))+risk_html(parts['risk'])
        for scope in ('peer','all'):
            valuation=render_html('PHR',3,d,[],d['sector'],d['asof'],d['peers'],dark,scope)
            page.set_content(style+professional_css+css(dark)+compact_css+emerald_css(dark)+layout_css+CSS+'<div class="phr-research">'+body+'</div>'+valuation)
            expect(page.locator('.v3188-cfo-bars')).to_have_count(1)
            expect(page.locator('.v3188-confirm')).to_have_count(2)
            expect(page.locator('.v3188-profit-share').filter(has_text='88,0%')).to_have_count(1)
            panels=page.locator('.v3188-annual-grid > .vi3175-panel');expect(panels).to_have_count(2)
            a,b=panels.nth(0).bounding_box(),panels.nth(1).bounding_box();assert b['x']>a['x'] and abs(a['y']-b['y'])<2
            page.set_viewport_size({'width':390,'height':844})
            a,b=panels.nth(0).bounding_box(),panels.nth(1).bounding_box();assert abs(a['x']-b['x'])<2 and b['y']>a['y']
            page.set_viewport_size({'width':1440,'height':900})
    browser.close()
print('PASS: actual PHR snapshot helpers, both themes, valuation scopes, desktop/mobile')
