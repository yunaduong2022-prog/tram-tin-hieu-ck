"""Real Streamlit browser fixture: desktop overlay, controls, narrow layout, no-chart fallback."""
import os, subprocess, sys, tempfile, time, urllib.request, socket
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
APP='''import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from chart_workspace_v3194 import workspace_css, plot_key
st.set_page_config(layout='wide')
st.html(workspace_css())
missing=st.checkbox('No chart')
with st.container(key='min3194_chart_workspace',gap=None):
    with st.container(key='min3194_quote_fallback',gap=None):
        st.write('Fallback PHR | 27,35')
    with st.container(key='min3193_chart_toolbar',gap=None):
        c2,i=st.columns([1,1.9],gap='small',vertical_alignment='center')
        tf=c2.selectbox('Khung thời gian',['1H','D','W','M'],index=1,key='tf',label_visibility='collapsed')
        with i.popover('ƒx Chỉ báo',use_container_width=True):
            rsi=st.checkbox('RSI'); macd=st.checkbox('MACD')
    with st.container(key='min3194_plot',gap=None):
        if not missing:
            n=1+int(rsi)+int(macd)
            f=make_subplots(rows=n,cols=1,shared_xaxes=True)
            f.add_candlestick(x=[1,2],open=[10,11],high=[12,13],low=[9,10],close=[11,12],row=1,col=1)
            for j in range(2,n+1): f.add_scatter(x=[1,2],y=[30,40],row=j,col=1)
            f.update_layout(height=690,margin=dict(t=125,b=40),showlegend=False)
            f.add_annotation(xref='paper',yref='paper',x=0,y=1,xanchor='left',yanchor='bottom',yshift=65,showarrow=False,text=f'<b>PHR | 27,35</b><br>{tf} · MIN TRADING')
            with st.container(key=plot_key(f),gap=None): st.plotly_chart(f,use_container_width=True)
'''
with socket.socket() as s:
    s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'fixture.py';p.write_text(APP,encoding='utf8')
    with (Path(td)/'server.log').open('w+') as log:
        env={**os.environ,'PYTHONPATH':str(ROOT)+os.pathsep+os.environ.get('PYTHONPATH','')}
        proc=subprocess.Popen([sys.executable,'-m','streamlit','run',str(p),'--server.headless=true',f'--server.port={port}','--server.address=127.0.0.1','--browser.gatherUsageStats=false'],stdout=log,stderr=log,env=env)
        try:
            url=f'http://127.0.0.1:{port}'
            for _ in range(100):
                try:
                    urllib.request.urlopen(url+'/_stcore/health',timeout=1).close();break
                except OSError:time.sleep(.2)
            else:raise RuntimeError('Streamlit not ready')
            with sync_playwright() as pw:
                browser=pw.chromium.launch()
                page=browser.new_page(viewport={'width':1600,'height':1000});page.goto(url)
                chart=page.locator('.st-key-min3194_plot [data-testid="stPlotlyChart"]');bar=page.locator('.st-key-min3193_chart_toolbar');quote=page.locator('.st-key-min3194_quote_fallback')
                expect(chart).to_be_visible(timeout=30000);expect(quote).to_be_hidden()
                def overlay():
                    a,b=bar.bounding_box(),chart.bounding_box();return a and b and a['y']>=b['y'] and a['y']+a['height']<b['y']+100 and a['x']>b['x']+b['width']*.65
                page.wait_for_function("document.querySelector('.st-key-min3193_chart_toolbar') && getComputedStyle(document.querySelector('.st-key-min3193_chart_toolbar')).position === 'absolute'")
                assert overlay(),(bar.bounding_box(),chart.bounding_box())
                height=chart.bounding_box()['height']
                bar.get_by_role('combobox').click();page.get_by_role('option',name='W',exact=True).click()
                expect(chart.get_by_text('W · MIN TRADING',exact=False)).to_be_visible(timeout=30000)
                bar.get_by_role('button',name='ƒx Chỉ báo').click();page.get_by_text('RSI',exact=True).click();page.get_by_text('MACD',exact=True).click();page.keyboard.press('Escape')
                # Streamlit replaces the Plotly node on indicator reruns. Check
                # the final rendered chart and its original height atomically.
                page.wait_for_function(
                    """(height) => {
                        const nodes = document.querySelectorAll('.st-key-min3194_plot [data-testid="stPlotlyChart"]');
                        if (nodes.length !== 1) return false;
                        const el = nodes[0];
                        const gd = el.matches('.js-plotly-plot') ? el : el.querySelector('.js-plotly-plot');
                        if (!gd || !gd.isConnected || !gd._fullLayout || !Array.isArray(gd.data)) return false;
                        const r = el.getBoundingClientRect();
                        const css = getComputedStyle(el);
                        if (r.width <= 0 || r.height <= 0 || css.visibility !== 'visible' || css.display === 'none') return false;
                        const types = gd.data.map(t => t.type);
                        return types.length === 3 && types[0] === 'candlestick' &&
                            types.slice(1).every(t => t === 'scatter') &&
                            (gd._fullLayout.annotations || []).some(a => (a.text || '').includes('W · MIN TRADING')) &&
                            Math.abs(r.height - height) < 5;
                    }""", arg=height, timeout=30000, polling=100)
                expect(chart).to_be_visible()
                page.set_viewport_size({'width':900,'height':1000});page.wait_for_function("getComputedStyle(document.querySelector('.st-key-min3193_chart_toolbar')).position !== 'absolute'")
                assert bar.bounding_box()['y']<chart.bounding_box()['y']
                page.get_by_text('No chart',exact=True).click();expect(chart).to_have_count(0);expect(quote).to_be_visible();expect(bar).to_be_visible()
                browser.close()
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
            log.seek(0);print(log.read()[-3000:])
print('V3194 browser fixture passed')
