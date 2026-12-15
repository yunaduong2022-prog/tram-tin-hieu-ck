"""Runtime controls with real fixture CSVs and actual chart/table renderer."""
import tempfile
from pathlib import Path
from streamlit.testing.v1 import AppTest
import pandas as pd
from proprietary_flow_collector import COLUMNS

with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    dates=pd.bdate_range('2025-01-02',periods=145)
    for file,prefix in [('foreign_stock_flow.csv','VNSTOCK5_VCI_FOREIGN'),('proprietary_flow.csv','CAFEF_TEST')]:
        rows=[]
        for code,v in [('AAA',1e9),('BBB',-2e9)]:
            ds=dates[-25:] if file.startswith('foreign') else dates[-26:-1]
            for d in ds:rows.append(dict(trading_date=d.strftime('%Y-%m-%d'),symbol=code,buy_vol=None,buy_val=None,sell_vol=None,sell_val=None,net_vol=None,net_val=v,data_source=prefix,collected_utc='2025-08-01T00:00:00Z'))
        pd.DataFrame(rows,columns=COLUMNS).to_csv(root/file,index=False)
    script=f'''
import streamlit as st
import pandas as pd
import stock_tabs as old
from stock_flow_ui_v3160 import render_flow
from stock_flow_bookmark_v3160 import preserve,restore
from stock_menu_v315 import preserve_controls
preserve_controls(st.session_state);preserve(st.session_state);restore(st.session_state,st.query_params)
codes=['AAA','BBB','CCC']
old._sector_exchange=lambda codes,asof=None:pd.DataFrame({{'Mã':codes,'Ngành':['A','A','B'],'Sàn':['HOSE']*3,'Nhóm ngành':[('A',),('A',),('B',)],'Ngày nguồn sàn':[None]*3,'Nguồn sàn':[None]*3}})
rows=[]
for c in codes+['VNINDEX']:
    for i,d in enumerate(pd.bdate_range('2025-01-02',periods=145)):
        p=20+i/100
        rows.append({{'Mã':c,'Ngày':d,'Giá đóng cửa':p,'Giá cao nhất':p*1.02,'Giá thấp nhất':p*.98,'Khối lượng khớp lệnh':2e6}})
render_flow(pd.DataFrame(rows),codes,{{}},lambda *args:st.caption('OPEN'),watch_codes={{'AAA'}},cap_records={{'AAA':{{'cap':5000,'kind':'estimate'}},'BBB':{{'cap':6000,'kind':'snapshot'}}}},data_dir={str(root)!r})
'''
    def ok(a):assert not a.exception,a.exception
    app=AppTest.from_string(script).run(timeout=50);ok(app)
    assert app.selectbox(key='min3160_period').value==20
    assert any('2 đủ 20 phiên' in c.value for c in app.caption)
    app.radio(key='min3160_source').set_value('Cả hai').run(timeout=50);ok(app)
    app.selectbox(key='min3160_rank_source').set_value('proprietary').run(timeout=50);ok(app)
    assert any('Không có mã đủ dữ liệu' in c.value for c in app.warning)
    app.selectbox(key='min3160_preset').set_value('Cổ phiếu dẫn dắt').run(timeout=50);app.button(key='min3160_apply').click().run(timeout=50);ok(app)
    assert app.selectbox(key='min3154_cap_mode').value==5000 and app.selectbox(key='min3153_liq').value==20
    app.button(key='min3160_save').click().run(timeout=50);ok(app);assert 'min3160_flow' in app.query_params
    app.radio(key='min3160_view').set_value('Chi tiết cổ phiếu').run(timeout=50);ok(app)
    assert any('Chưa đủ dữ liệu cùng kỳ' in i.value for i in app.info)
    app.selectbox(key='min3160_code').set_value('BBB').run(timeout=50);ok(app)
    assert app.session_state['selected_code']=='BBB'
    app.button(key='min315_open_BBB').click().run(timeout=50);ok(app);assert any(c.value=='OPEN' for c in app.caption)
print('PASS: flow ranking, stale source, shared filters, bookmark and detail navigation')
