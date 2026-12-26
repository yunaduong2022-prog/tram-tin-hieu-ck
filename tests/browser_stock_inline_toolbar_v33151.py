"""Required browser gate: real Streamlit widgets and Plotly SVG, not screenshot mocks.
Run directly in CI (no skip if Streamlit, Playwright or Chromium is unavailable).
Uses deterministic synthetic candles, never uploads or changes application data.
"""
import os,sys,socket,subprocess,tempfile,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
FIXTURE=r'''
import streamlit as st
import plotly.graph_objects as go
from chart_workspace_v3194 import workspace_css
from stock_compact_header_v3314 import compact_css
from stock_inline_toolbar_v3315 import inline_css
from stock_inline_toolbar_v33151 import hotfix_css, inject
st.set_page_config(layout="wide")
st.html(workspace_css()+compact_css()+inline_css())
st.html(hotfix_css())
st.container(key="min3314_nav_slot",gap=None).write("Kỹ thuật")
with st.container(key="min3313_chart_first",gap=None):
    with st.container(key="min3194_chart_workspace",gap=None):
        with st.container(key="min3194_quote_fallback",gap=None):
            quote=st.empty()
        with st.container(key="min3193_chart_toolbar",gap=None):
            c1,star,c2,ind,settings=st.columns([2.7,.8,1.3,2.3,1.1],gap="small",vertical_alignment="center")
        plot=st.container(key="min3194_plot",gap=None)
        inject()
code=c1.selectbox("Mã cổ phiếu",["PHR","HPG","LONG","NONE"],key="ticker",label_visibility="collapsed",help="Chọn mã")
star.button("☆",key="wl_star")
tf=c2.selectbox("Khung thời gian",["D","W","M"],key="min302_tf",label_visibility="collapsed")
with ind.popover("ƒx Chỉ báo",use_container_width=True):
    st.checkbox("Dual Ichimoku",value=True)
with settings.popover("⚙",use_container_width=True):
    st.toggle("Mô phỏng Short",key="short")
quote.write(code)
if code!="NONE":
    company={"PHR":"CTCP Cao su Phước Hòa","HPG":"CTCP Tập đoàn Hòa Phát","LONG":"W"*110}[code]
    f=go.Figure(go.Candlestick(x=[1,2,3],open=[24,25,25],high=[26,26,27],low=[23,24,24],close=[25,25,26]))
    f.update_layout(margin=dict(t=125,l=65,b=40),height=690)
    text=(f'<b><span style="font-size:28px">{code} | <span style="color:#45cc99">25,80</span></span></b>'
          +'&nbsp;'*3+'<span style="color:#45cc99;font-size:14px">▲ 0,70 (+2,79%)</span>'
          +'&nbsp;'*26+f'<span style="font-size:17px"><b>{company}</b></span>'
          +f'<br>{tf} · Dữ liệu 25/12/2026 · MIN CHỨNG KHOÁN<br>MA20(D) 27,43')
    f.add_annotation(xref='paper',yref='paper',x=0,y=1,xanchor='left',yanchor='bottom',yshift=10,showarrow=False,align='left',text=text,font=dict(size=14))
    with plot:
        # Explicit previous flow key: new gate must rescue this real failure path.
        with st.container(key="min3194_flow_plot",gap=None):
            st.plotly_chart(f,config={"displayModeBar":True,"responsive":True},width="stretch")
else:
    plot.warning("Chưa có dữ liệu")
'''
ROOT_SEL='.st-key-min3194_chart_workspace'
BAR='.st-key-min3193_chart_toolbar'
CHART='.st-key-min3194_plot [data-testid="stPlotlyChart"] .js-plotly-plot'

def test_browser():
    with tempfile.TemporaryDirectory() as tmp:
        file=Path(tmp)/'fixture.py';file.write_text(FIXTURE,encoding='utf-8')
        with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        env=dict(os.environ,PYTHONPATH=str(ROOT)+os.pathsep+os.environ.get('PYTHONPATH',''))
        log=Path(tmp)/'streamlit.log'
        with log.open('w',encoding='utf-8') as out:
            proc=subprocess.Popen([sys.executable,'-m','streamlit','run',str(file),'--server.headless=true',f'--server.port={port}','--server.address=127.0.0.1','--browser.gatherUsageStats=false'],cwd=ROOT,env=env,stdout=out,stderr=subprocess.STDOUT)
            try:
                deadline=time.monotonic()+40
                while time.monotonic()<deadline:
                    if proc.poll() is not None:raise RuntimeError('Streamlit exited')
                    try:
                        if urllib.request.urlopen(url+'/_stcore/health',timeout=1).status==200:break
                    except OSError:pass
                    time.sleep(.3)
                else:raise RuntimeError('Streamlit did not start')
                with sync_playwright() as p:
                    b=p.chromium.launch(headless=True)
                    page=b.new_page(viewport={'width':1534,'height':960},device_scale_factor=1)
                    page.goto(url,wait_until='domcontentloaded');page.wait_for_selector(CHART,timeout=45000)
                    def inline(company):
                        page.wait_for_function('''([sel,company])=>{const r=document.querySelector(sel);return r?.classList.contains('min33151-inline')&&r.textContent.includes(company)}''',arg=[ROOT_SEL,company],timeout=15000)
                        g=page.evaluate('''([rootSel,barSel,chartSel])=>{
                            const root=document.querySelector(rootSel),bar=root.querySelector(barSel),chart=root.querySelector(chartSel);
                            const t=[...chart.querySelectorAll('.annotation-text')].find(n=>n.textContent.includes('MIN CHỨNG KHOÁN'));
                            const line=t.querySelector('tspan.line');
                            const rs=[line,...line.querySelectorAll('tspan')].map(n=>n.getBoundingClientRect()).filter(r=>r.width&&r.height);
                            const top=Math.min(...rs.map(r=>r.top)),bottom=Math.max(...rs.map(r=>r.bottom)),right=Math.max(...rs.map(r=>r.right));
                            const br=bar.getBoundingClientRect(),cr=chart.getBoundingClientRect(),wr=root.getBoundingClientRect();
                            return {dy:Math.abs((br.top+br.bottom-top-bottom)/2),gap:br.left-right,chartGap:cr.top-wr.top,right:cr.right-br.right,position:getComputedStyle(bar).position};
                        }''',[ROOT_SEL,BAR,CHART])
                        assert g['dy']<=5 and g['gap']>=14 and g['right']>=0 and g['chartGap']<=12 and g['position']=='absolute',g
                        print('INLINE_GEOMETRY',company,g,flush=True)
                    def select(value):
                        page.locator(BAR+' [data-testid="stSelectbox"]').first.get_by_role('combobox').click()
                        page.get_by_role('option',name=value,exact=True).click()
                    inline('CTCP Cao su Phước Hòa')
                    # Confirm native control remains interactive when absolutely positioned.
                    select('HPG');inline('CTCP Tập đoàn Hòa Phát')
                    page.locator(BAR+' [data-testid="stSelectbox"]').nth(1).get_by_role('combobox').click()
                    page.get_by_role('option',name='W',exact=True).click()
                    page.wait_for_function("document.querySelector('.annotation-text')?.textContent.includes('W · Dữ liệu')",timeout=15000)
                    inline('CTCP Tập đoàn Hòa Phát')
                    page.set_viewport_size({'width':700,'height':960})
                    page.wait_for_function("!document.querySelector('.min33151-inline')",timeout=10000)
                    assert page.locator(BAR).evaluate('(e)=>getComputedStyle(e).position')=='static'
                    page.set_viewport_size({'width':1534,'height':960});inline('CTCP Tập đoàn Hòa Phát')
                    select('LONG');page.wait_for_function("document.querySelector('.annotation-text')?.textContent.includes('WWWWWWWWWW')&&!document.querySelector('.min33151-inline')",timeout=15000)
                    select('NONE');page.get_by_text('Chưa có dữ liệu',exact=True).wait_for(timeout=15000)
                    page.wait_for_function("!document.querySelector('.min33151-inline')",timeout=10000)
                    b.close()
                print('BROWSER_STOCK_INLINE_V33151_SUCCESS',flush=True)
            except Exception:
                print(log.read_text(encoding='utf-8',errors='replace'));raise
            finally:
                proc.terminate()
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=='__main__':test_browser()
