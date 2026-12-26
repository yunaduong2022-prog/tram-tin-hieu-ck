"""Browser smoke on production premium renderer and actual CSV, isolated from unrelated app dependencies."""
import os,socket,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
url=f'http://127.0.0.1:{port}'
with tempfile.TemporaryDirectory() as td:
    p=Path(td);app=p/'app.py';app.write_text('''import streamlit as st
from financial_premium_v3318f1b import render
st.set_page_config(layout="wide")
code=st.selectbox("Mã",["PHR","IDC"])
dark=st.toggle("Dark",value=True)
render(st,code,dark=dark)
st.markdown("Render complete: "+code)
''',encoding='utf-8')
    with (p/'log').open('w+',encoding='utf-8') as log:
        proc=subprocess.Popen([sys.executable,'-m','streamlit','run',str(app),'--server.headless=true','--server.address=127.0.0.1',f'--server.port={port}'],stdout=log,stderr=subprocess.STDOUT,env=dict(os.environ,PYTHONPATH=str(ROOT)))
        try:
            for _ in range(90):
                if proc.poll() is not None:raise RuntimeError('Streamlit exited')
                try:
                    with urllib.request.urlopen(url+'/_stcore/health',timeout=1) as r:
                        if r.status==200:break
                except OSError:time.sleep(1)
            else:raise RuntimeError('Startup timeout')
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':900});page.goto(url)
                cards=page.locator('.min-f1b-kpi');charts=page.get_by_test_id('stPlotlyChart');head=page.locator('#phr-snapshot-minkq')
                expect(cards).to_have_count(6,timeout=30000);expect(charts).to_have_count(8,timeout=30000)
                expect(head).to_contain_text('LNST mẹ · Quý');expect(cards.nth(0)).to_contain_text('657,8');expect(cards.nth(3)).to_contain_text('7.396,0')
                for mode,period in [('Năm','2025'),('TTM','TTM Q3/26'),('Quý','Q3/26')]:
                    page.get_by_text(mode,exact=True).click();expect(head).to_contain_text('LNST mẹ · '+mode,timeout=20000);expect(cards).to_have_count(6);expect(cards.nth(0)).to_contain_text(period);expect(charts).to_have_count(8,timeout=20000)
                for aid in ('minkq','minprofit','mincash'):expect(page.locator('#phr-snapshot-'+aid)).to_have_count(1)
                page.get_by_text('Dark',exact=True).click();expect(cards.nth(0)).to_have_css('background-image','linear-gradient(130deg, rgb(240, 245, 243), rgb(255, 255, 255))',timeout=20000)
                page.set_viewport_size({'width':390,'height':844});expect(cards).to_have_count(6);assert page.locator('.min-f1b-kpis').evaluate('(e)=>e.scrollWidth<=e.clientWidth+2')
                assert page.get_by_test_id('stException').count()==0
                page.set_viewport_size({'width':1440,'height':900});combo=page.get_by_role('combobox');combo.click();combo.fill('IDC');page.get_by_role('option',name='IDC',exact=True).click()
                expect(page.get_by_text('Render complete: IDC',exact=True)).to_be_visible(timeout=20000);expect(cards).to_have_count(0,timeout=20000);expect(charts).to_have_count(0,timeout=20000)
                browser.close()
        except Exception:
            log.flush();log.seek(0);print(log.read());raise
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
print('PHR_FINANCIAL_PREMIUM_F1B_BROWSER_SUCCESS')
