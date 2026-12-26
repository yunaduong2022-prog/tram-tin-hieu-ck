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
from stock_research_unified_v317 import render, render_summary, NAV, enabled
from stock_navigation_v311 import anchor, nav
st.set_page_config(layout="wide")
code = st.selectbox("Symbol", ["PHR", "IDC"], key="phr_pilot_symbol")
st.markdown("Selected symbol: " + code)
if enabled(code):
    nav(st,NAV)
    render_summary(st,code)
anchor(st,"chart")
st.markdown("Existing FA content")
anchor(st,"technical")
anchor(st,"events")
render(st,code,{}, {"P/E":"8.44"},27600,"2026-12-16","Legacy",flow=lambda:st.markdown("Existing foreign flow"),show_summary=False,interactive=True)
st.markdown("Render completed: " + code)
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
                def expect_render_complete(symbol):
                    # Streamlit may retain elements from the previous run until
                    # the new run finishes. Retry uniqueness, not a first-match
                    # visibility assertion that fails immediately on duplicates.
                    done = page.get_by_text('Render completed: ' + symbol, exact=True)
                    expect(done).to_have_count(1, timeout=20000)
                    expect(done).to_be_visible(timeout=20000)
                    fa = page.get_by_text('Existing FA content', exact=True)
                    expect(fa).to_have_count(1, timeout=20000)
                    expect(fa).to_be_visible(timeout=20000)

                expect_render_complete('PHR')
                links = top.locator('a.tile[href^="#"]')
                assert links.count() == 8
                expect(page.locator('nav.min311-nav')).to_have_count(1)
                expect(page.get_by_text('Existing foreign flow',exact=True)).to_have_count(1)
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
                navbar=page.locator('nav.min311-nav')
                navbox=navbar.bounding_box()
                assert navbox and 0 <= navbox['y'] < 800, 'PHR navigation should remain visible when scrolling to detail'
                # Keep the financial period selector active; not a substitute for navigation assertions.
                for period,expected in [('Năm','LNST mẹ · Năm'),('TTM','LNST mẹ · TTM'),('Quý','LNST mẹ · Quý')]:
                    page.get_by_text(period,exact=True).click()
                    expect(page.locator('#phr-snapshot-minkq')).to_contain_text(expected,timeout=15000)
                expect(page.locator('#phr-snapshot-top')).to_have_count(1)
                expect(page.locator('#phr-snapshot-minbroker .vchart')).to_have_count(1)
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
                    expect_render_complete(symbol)

                expect(page.get_by_text('Selected symbol: PHR', exact=True)).to_be_visible()
                try:
                    select_symbol('IDC')
                    expect(top).to_have_count(0, timeout=15000)
                    expect(page.locator('#phr-snapshot-minkq')).to_have_count(0, timeout=15000)
                    expect(page.locator('[id^="phr-snapshot-"]')).to_have_count(0, timeout=15000)
                    expect_render_complete('IDC')
                    select_symbol('PHR')
                    expect(top).to_be_visible(timeout=20000)
                    expect(page.locator('#phr-snapshot-minkq')).to_be_attached(timeout=20000)
                    expect_render_complete('PHR')
                    expect(page.get_by_text('Existing foreign flow', exact=True)).to_have_count(1, timeout=20000)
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
