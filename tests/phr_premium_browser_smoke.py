"""Isolated Streamlit browser smoke: two st.html blocks, symbol guard, fragment navigation."""
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
url = f'http://127.0.0.1:{port}'
with tempfile.TemporaryDirectory() as tmp:
    script = Path(tmp) / 'app.py'
    script.write_text('''import streamlit as st
from stock_research_unified_v3172 import render, render_summary, NAV, enabled
from stock_navigation_v311 import anchor, nav
st.set_page_config(layout="wide")
dark = st.checkbox("Dark preview",value=True)
code = st.selectbox("Symbol", ["PHR", "IDC"], key="phr_pilot_symbol")
st.markdown("Selected symbol: " + code)
if enabled(code):
    nav(st,NAV)
    top_slot=st.empty()
    with top_slot.container():
        render_summary(st,code,dark=dark)
    with top_slot.container():
        render_summary(st,code,header='<section class="min322-head">Live EOD PHR</section>',dark=dark)
anchor(st,"chart")
st.markdown("Existing FA content")
anchor(st,"technical")
def event_fixture():
    anchor(st,"events")
    st.markdown("News fixture")
render(st,code,{}, {"P/E":"8.44"},27600,"2026-12-16","Legacy",flow=lambda:st.markdown("Existing foreign flow"),show_summary=False,interactive=True,dark=dark,events=event_fixture)
''', encoding='utf-8')
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    with (Path(tmp) / 'server.log').open('w+', encoding='utf-8') as log:
        proc = subprocess.Popen([sys.executable, '-m', 'streamlit', 'run', str(script), '--server.headless=true', '--server.address=127.0.0.1', f'--server.port={port}'], env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(90):
                if proc.poll() is not None:
                    raise RuntimeError('Streamlit exited')
                try:
                    with urllib.request.urlopen(url + '/_stcore/health', timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(1)
            else:
                raise RuntimeError('Streamlit startup timeout')
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
                page = browser.new_page(viewport={'width': 1280, 'height': 800})
                page.goto(url)
                top = page.locator('#phr-snapshot-top')
                top.wait_for(timeout=30000)
                page.get_by_text('Existing FA content', exact=True).wait_for()
                expect(top.locator('.min322-head')).to_have_count(1)
                expect(top).to_have_css('background-color','rgb(25, 35, 48)')
                expect(top.locator('.tile').first).to_have_css('background-color','rgb(37, 50, 67)')
                expect(top.locator('.tile').first).to_have_css('background-image','linear-gradient(120deg, rgb(35, 64, 63) 0%, rgb(36, 49, 65) 72%)')
                expect(page.get_by_test_id('stException')).to_have_count(0)
                links = top.locator('a.tile[href^="#"]')
                assert links.count() == 8
                expect(page.locator('nav.min311-nav')).to_have_count(1)
                expect(page.get_by_text('Existing foreign flow',exact=True)).to_have_count(1)
                # Streamlit delivers the later sections asynchronously. Require all
                # three unique, live anchors in the original order in one DOM read.
                sections = ['#phr-snapshot-minbroker', '#min311-events', '#phr-snapshot-minrisk']
                try:
                    page.wait_for_function("""(selectors) => {
                        const matches = selectors.map(s => document.querySelectorAll(s));
                        if (matches.some(m => m.length !== 1)) return false;
                        const [broker, events, risk] = matches.map(m => m[0]);
                        if (![broker, events, risk].every(n => n.isConnected && !n.closest('[data-stale="true"]'))) return false;
                        return Boolean(broker.compareDocumentPosition(events) & Node.DOCUMENT_POSITION_FOLLOWING)
                            && Boolean(events.compareDocumentPosition(risk) & Node.DOCUMENT_POSITION_FOLLOWING);
                    }""", arg=sections, timeout=30000, polling=100)
                except Exception:
                    print('PHR section anchor counts:', {s: page.locator(s).count() for s in sections})
                    print('PHR rendered section order:', page.locator(','.join(sections)).evaluate_all('(nodes) => nodes.map(n => n.id)'))
                    raise
                for i in range(links.count()):
                    link = links.nth(i)
                    href = link.get_attribute('href')
                    target = page.locator(href)
                    assert target.count() == 1, href
                    link.click()
                    page.wait_for_function('(id) => location.hash === id', arg=href)
                    target.wait_for(state='visible')
                    box = target.bounding_box()
                    assert box and box['y'] < 800 and box['y'] + box['height'] > 0, href
                def dashboard_chart(grid_key, chart_key, expected):
                    grid_selector='.st-key-min3187_'+grid_key+'_grid'
                    key_selector='.st-key-min3180_'+chart_key
                    grid=page.locator(grid_selector)
                    charts=grid.locator(key_selector).get_by_test_id('stPlotlyChart')
                    chart=charts.filter(has_text=expected)
                    # A Streamlit rerun can start with one OLD chart, then briefly
                    # contain old and new charts under the very same key. Do not
                    # assert text on a potentially ambiguous locator in that window.
                    # Wait atomically for a single rendered, current-title chart.
                    page.wait_for_function("""({gridSelector,keySelector,expected}) => {
                        const grids=document.querySelectorAll(gridSelector);
                        if(grids.length!==1) return false;
                        const charts=grids[0].querySelectorAll(keySelector+' [data-testid="stPlotlyChart"]');
                        if(charts.length!==1) return false;
                        const chart=charts[0];
                        if(chart.closest('[data-stale="true"]')) return false;
                        const normalize=s=>s.replace(/\\s+/g,' ').trim();
                        return normalize(chart.textContent || '').includes(normalize(expected))
                            && chart.getClientRects().length>0
                            && getComputedStyle(chart).visibility==='visible';
                    }""",arg={'gridSelector':grid_selector,'keySelector':key_selector,'expected':expected},timeout=30000)
                    expect(grid).to_have_count(1,timeout=15000)
                    expect(charts).to_have_count(1,timeout=15000)
                    expect(chart).to_have_count(1,timeout=15000)
                    expect(chart).to_contain_text(expected,timeout=15000)
                    expect(chart).to_be_visible(timeout=15000)
                    return grid,chart

                def assert_dashboard_layout():
                    for key,chart_key,title in (
                        ('financial','earnings','Doanh thu & LNST mẹ · Quý'),
                        ('broker','forecast','LNST dự phóng · theo từng CTCK'),
                    ):
                        grid,chart=dashboard_chart(key,chart_key,title)
                        detail=grid.locator('.v3187-detail').first
                        expect(detail).to_be_visible(timeout=15000)
                        l,r=detail.bounding_box(),chart.bounding_box()
                        assert l and r and r['x']>=l['x']+l['width']-2, (key,l,r)
                    expect(page.locator('.v3187-donut')).to_have_count(1)

                # Keep all three financial periods active and verify the keyed chart.
                for period in ('Năm','TTM','Quý'):
                    page.get_by_text(period,exact=True).click()
                    dashboard_chart('financial','earnings','Doanh thu & LNST mẹ · '+period)
                expect(page.locator('#phr-snapshot-top')).to_have_count(1)
                expect(page.locator('#phr-snapshot-minbroker .vchart')).to_have_count(0)
                assert_dashboard_layout()
                page.get_by_text('Dark preview',exact=True).click()
                expect(top).to_have_css('background-color','rgb(255, 255, 255)',timeout=15000)
                expect(top.locator('.tile').first).to_have_css('background-color','rgb(255, 255, 255)')
                expect(top.locator('.tile').first).to_have_css('background-image','linear-gradient(120deg, rgb(255, 255, 255) 0%, rgb(245, 250, 247) 75%)')
                expect(page.get_by_test_id('stMain')).to_have_css('background-color','rgb(234, 243, 239)')
                expect(page.locator('.min3179-flow-title')).to_have_css('color','rgb(255, 255, 255)')
                expect(page.locator('#phr-snapshot-minkq .sectiontitle')).to_have_css('background-image','linear-gradient(105deg, rgb(21, 53, 116) 0%, rgb(8, 109, 122) 52%, rgb(0, 132, 71) 100%)')
                assert_dashboard_layout()
                expect(page.get_by_test_id('stException')).to_have_count(0)
                def select_symbol(symbol):
                    combo = page.get_by_role('combobox')
                    expect(combo).to_have_count(1)
                    combo.scroll_into_view_if_needed()
                    combo.click()
                    # Streamlit's searchable BaseWeb input can filter the portal list.
                    # Search explicitly instead of waiting for a bare text node.
                    combo.fill(symbol)
                    option = page.get_by_role('option', name=symbol, exact=True)
                    expect(option).to_be_visible(timeout=15000)
                    option.click()
                    expect(page.get_by_text('Selected symbol: ' + symbol, exact=True)).to_be_visible(timeout=20000)
                    expect(page.get_by_text('Existing FA content', exact=True)).to_be_visible()

                expect(page.get_by_text('Selected symbol: PHR', exact=True)).to_be_visible()
                try:
                    select_symbol('IDC')
                    expect(top).to_have_count(0, timeout=15000)
                    expect(page.locator('#phr-snapshot-minkq')).to_have_count(0, timeout=15000)
                    expect(page.locator('[id^="phr-snapshot-"]')).to_have_count(0, timeout=15000)
                    select_symbol('PHR')
                    expect(top).to_be_visible(timeout=20000)
                    expect(page.locator('#phr-snapshot-minkq')).to_be_attached(timeout=20000)
                    expect(page.get_by_test_id('stException')).to_have_count(0)
                except Exception:
                    print('Symbol widget:', page.get_by_test_id('stSelectbox').count())
                    print('Visible options:', page.get_by_role('option').all_text_contents())
                    print('Page text:', page.locator('body').inner_text()[:3000])
                    raise
                browser.close()
            print('PASS: unified PHR fragments, existing content, foreign flow and IDC guard')
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill(); proc.wait()
