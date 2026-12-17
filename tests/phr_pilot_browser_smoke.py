"""Isolated Streamlit browser smoke: two st.html blocks, symbol guard, fragment navigation."""
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
url = f'http://127.0.0.1:{port}'
with tempfile.TemporaryDirectory() as tmp:
    script = Path(tmp) / 'app.py'
    script.write_text('''import streamlit as st
from stock_research_phr_pilot import render
st.set_page_config(layout="wide")
code = st.selectbox("Symbol", ["PHR", "IDC"])
render(st, code, "summary")
st.markdown("Existing FA content")
render(st, code, "detail")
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
                links = top.locator('a.tile[href^="#"]')
                assert links.count() > 0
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
                page.get_by_role('combobox').click()
                page.get_by_text('IDC', exact=True).click()
                top.wait_for(state='detached', timeout=15000)
                assert page.get_by_text('Existing FA content', exact=True).is_visible()
                browser.close()
            print('PASS: PHR snapshot fragments, existing content and IDC guard in Streamlit')
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill(); proc.wait()
