"""Actual Streamlit and browser controls, using explicitly synthetic fixture records."""
import os,socket,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from test_phr_money_flow_f2 import fixture,ASOF
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);daily=fixture(root,missing=[('foreign','2025-09-30'),('proprietary',ASOF)]);daily.to_csv(root/'daily.csv',index=False)
    import pandas as pd
    fp=root/'foreign_stock_flow.csv';df=pd.read_csv(fp);mask=df.trading_date.eq('2025-10-03');df.loc[mask,['buy_val','sell_val','net_val']]=[1e9,3e9,-2e9];df.to_csv(fp,index=False)
    script=root/'app.py';script.write_text(f'''import streamlit as st
import pandas as pd
from phr_money_flow_v3318f2 import render
st.set_page_config(layout="wide")
code=st.selectbox("Mã kiểm thử",["PHR","IDC"])
dark=st.checkbox("Dark preview",value=True)
if not render(st,code,pd.read_csv({str(root/'daily.csv')!r}),{ASOF!r},dark=dark,root={str(root)!r}):st.markdown("Existing other symbol")
''',encoding='utf-8')
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    with (root/'server.log').open('w+',encoding='utf-8') as log:
        proc=subprocess.Popen([sys.executable,'-m','streamlit','run',str(script),'--server.headless=true','--server.address=127.0.0.1',f'--server.port={port}'],env=dict(os.environ,PYTHONPATH=str(ROOT)),stdout=log,stderr=subprocess.STDOUT)
        try:
            for _ in range(60):
                if proc.poll() is not None:raise RuntimeError('Streamlit exited')
                try:
                    with urllib.request.urlopen(url+'/_stcore/health',timeout=1) as r:
                        if r.status==200:break
                except OSError:time.sleep(1)
            else:raise RuntimeError('Startup timeout')
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1400,'height':900});page.goto(url)
                kpi=page.locator('.min-f2-kpis')
                for mode,net in [('Phiên','+1,00 tỷ'),('Tuần','+2,00 tỷ'),('Tháng','+1,00 tỷ'),('Quý','+1,00 tỷ')]:
                    page.get_by_text(mode,exact=True).click()
                    expect(kpi).to_contain_text(net,timeout=20000)
                    expect(page.locator('.min-f2a-summary')).to_have_count(1,timeout=20000)
                    expect(page.get_by_text('Thống kê giao dịch chi tiết',exact=True)).to_have_count(0)
                    expect(page.locator('[data-testid="stDataFrame"]')).to_have_count(0)
                    expect(page.get_by_text('Nguồn và trạng thái dữ liệu',exact=True)).to_have_count(1)
                    expect(page.locator('[data-testid="stPlotlyChart"]')).to_have_count(3,timeout=20000)
                    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
                    expect(page.locator('.min-f2b-cumulative')).to_have_count(1)
                    expect(page.locator('.min-f2b-trend')).to_have_count(1)
                    expect(page.locator('.min-f2b-trend')).to_contain_text('Thanh khoản')
                    page.wait_for_function("""()=>{const plots=[...document.querySelectorAll('.js-plotly-plot')].filter(e=>e.data && e.data.length===3);return plots.length===2 && plots.every(e=>{const y=e._fullLayout?.yaxis;return y && y.fixedrange && y.range[0]<0 && y.range[1]>0 && e.data.every(t=>Array.from(t.y).every(v=>v==null || (v>=y.range[0] && v<=y.range[1])));})}""",timeout=20000)
                page.get_by_text('Dark preview',exact=True).click()
                expect(kpi).to_contain_text('+1,00 tỷ',timeout=20000)
                page.wait_for_function("""()=>{const el=document.querySelector('.st-key-min_phr_f2_foreign .js-plotly-plot') || document.querySelector('.js-plotly-plot');return el && el.layout && el.layout.paper_bgcolor==='#FFFFFF'}""",timeout=20000)
                page.get_by_text('Phiên',exact=True).click()
                page.wait_for_function("""()=>{const plots=[...document.querySelectorAll('.js-plotly-plot')].filter(e=>e.data && e.data.length===2 && e.data[0].name==='Khối ngoại' && e.data[1].name==='Tự doanh');if(plots.length!==1)return false;const e=plots[0],a=Array.from(e.data[0].y),b=Array.from(e.data[1].y);return a.length===6 && a.some(Number.isFinite) && a[0]==null && b.at(-1)==null && b.some(Number.isFinite)}""",timeout=20000)
                expect(page.locator('.min-f2b-cumulative')).to_contain_text('5/6 phiên liên tiếp')
                expect(page.locator('.min-f2b-cumulative')).to_contain_text('chưa tới EOD')
                browser.close()
        except Exception:
            log.flush();log.seek(0);print(log.read());raise
        finally:proc.terminate();proc.wait(timeout=15)
print('PHR_MONEY_FLOW_F2B_BROWSER_SUCCESS')
