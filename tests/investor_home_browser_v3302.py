"""Mandatory browser smoke of the actual nav.py, not a synthetic HTML menu.
Runs isolated Streamlit fixture with production navigation and real dependencies.
Does not claim to validate all production pages/data or URL rewriting.
"""
import os, re, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
SCRIPT='''import sys
sys.path.insert(0, ROOT_PATH)
import streamlit as st
import nav as NAV
st.set_page_config(layout="wide")
main, sub = NAV.render_nav()
st.markdown("V3302_ROUTE: " + str(main))
st.markdown("V3302_SUB: " + str(sub))
if st.button("Open stock from home", key="fixture_stock"):
    NAV.goto("Cổ phiếu", "Biểu đồ")
if st.button("Open home from stock", key="fixture_home"):
    NAV.goto("Trang chủ")
'''
NAMES=['Trang chủ','Vĩ mô','Thị trường','Ngành','Cổ phiếu','Bộ lọc & Backtest','Livestream']
def run():
    with tempfile.TemporaryDirectory(prefix='min3302-nav-') as d:
        path=Path(d)/'nav_fixture.py'; path.write_text(SCRIPT.replace('ROOT_PATH',repr(str(ROOT))),encoding='utf8')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        log=Path(d)/'server.log'
        with log.open('w',encoding='utf8') as out:
            proc=subprocess.Popen([sys.executable,'-m','streamlit','run',str(path),'--server.headless=true',f'--server.port={port}','--server.address=127.0.0.1','--browser.gatherUsageStats=false','--server.fileWatcherType=none'],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT)
            try:
                deadline=time.monotonic()+60
                while time.monotonic()<deadline:
                    if proc.poll() is not None: raise RuntimeError('Streamlit stopped')
                    try:
                        with urllib.request.urlopen(url+'/_stcore/health',timeout=1) as r:
                            if r.status==200: break
                    except OSError: pass
                    time.sleep(.25)
                else: raise RuntimeError('Streamlit did not start')
                with sync_playwright() as p:
                    browser=p.chromium.launch(headless=True,executable_path=os.getenv('MIN_CHROMIUM_PATH') or None)
                    try:
                        page=browser.new_page(viewport={'width':1440,'height':900})
                        page.set_default_timeout(30000)
                        page.goto(url,wait_until='domcontentloaded')
                        def route(name,sub=None):
                            expect(page.get_by_text('V3302_ROUTE: '+name,exact=True)).to_be_visible()
                            expect(page.locator('[data-testid="stException"]')).to_have_count(0)
                            if sub is not None: expect(page.get_by_text('V3302_SUB: '+sub,exact=True)).to_be_visible()
                        menu=page.locator('.st-key-mega-nav [data-testid="stButtonGroup"]').first
                        route('Trang chủ','None')
                        expect(menu.locator('button')).to_have_count(len(NAMES))
                        for i,name in enumerate(NAMES):
                            expect(menu.locator('button').nth(i)).to_contain_text(name)
                        def click(name):
                            btn=menu.locator('button').filter(has_text=name)
                            expect(btn).to_have_count(1); btn.click();route(name)
                        # Navigate through every existing top-level page and back.
                        for name in NAMES[1:]:
                            click(name)
                            click('Trang chủ');route('Trang chủ','None')
                        # Programmatic link into stock analysis, then real native menu click.
                        page.get_by_role('button',name='Open stock from home',exact=True).click()
                        route('Cổ phiếu','Biểu đồ')
                        click('Trang chủ');route('Trang chủ','None')
                        click('Cổ phiếu')
                        page.get_by_role('button',name='Open home from stock',exact=True).click()
                        route('Trang chủ','None')
                        # New session defaults to home without navigation state.
                        page2=browser.new_page(viewport={'width':1280,'height':800})
                        page2.goto(url,wait_until='domcontentloaded')
                        expect(page2.get_by_text('V3302_ROUTE: Trang chủ',exact=True)).to_be_visible(timeout=30000)
                        expect(page2.locator('[data-testid="stException"]')).to_have_count(0)
                    finally: browser.close()
            except Exception:
                out.flush();print(log.read_text(encoding='utf8',errors='replace')[-12000:],file=sys.stderr);raise
            finally:
                proc.terminate()
                try: proc.wait(timeout=10)
                except subprocess.TimeoutExpired: proc.kill();proc.wait()
    print('PASS: actual Streamlit native nav: seven menu items, six round trips, programmatic links, fresh session.')
if __name__=='__main__':run()
