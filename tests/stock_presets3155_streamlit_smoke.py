"""Actual Streamlit widget interactions, plus unmocked table renderer on a small EOD fixture."""
from streamlit.testing.v1 import AppTest
import ast
from stock_presets_v3155 import PARAM, decode

SCRIPT='''
import pandas as pd
import streamlit as st
import stock_tabs as old
from stock_menu_v315 import render_stats, preserve_controls
from stock_presets_v3155 import route_query
codes=['AAA','BBB','CCC','DDD']
preserve_controls(st.session_state)
route_query(st.session_state,st.query_params,set(codes))
if st.session_state.get('_nav_pending')==('Cổ phiếu','Biểu đồ'):
    st.caption('CHART '+st.session_state['selected_code'])
else:
    old._sector_exchange=lambda codes,asof=None:pd.DataFrame({'Mã':codes,'Ngành':['A','A','B','B'],'Sàn':['HOSE']*4,'Nhóm ngành':[('A',),('A',),('B',),('B',)],'Ngày nguồn sàn':[None]*4,'Nguồn sàn':[None]*4})
    original=old._dark_table
    def capture(cols,rows,**kw):
        st.caption('ROWS '+repr([r[:7] for r in rows]))
        original(cols,rows,**kw)
    # Avoid wrapping repeatedly when AppTest shares the imported module between runs.
    if hasattr(original,'_min3155_original'):original=original._min3155_original
    capture._min3155_original=original
    old._dark_table=capture
    old.TABS={k:lambda *args:None for k in ('Biến động giá','Phạm vi giá','Thanh khoản')}
    rows=[]
    for c,g,v in [('AAA',.001,2_000_000),('BBB',.006,2_000_000),('CCC',.003,2_000_000),('DDD',.002,2_000_000),('VNINDEX',.001,2_000_000)]:
        for i in range(250):
            p=20*(1+g)**i
            rows.append({'Mã':c,'Ngày':pd.Timestamp('2025-01-01')+pd.Timedelta(days=i),'Giá đóng cửa':p,'Giá cao nhất':p*1.02,'Giá thấp nhất':p*.98,'Khối lượng khớp lệnh':v})
    caps={'AAA':{'cap':5000,'kind':'estimate'},'BBB':{'cap':20000,'kind':'snapshot'},'CCC':{'cap':4999.9,'kind':'estimate'}}
    render_stats(pd.DataFrame(rows),codes,{}, {'AAA','CCC'},lambda *args:None,cap_records=caps)
'''
app=AppTest.from_string(SCRIPT).run(timeout=45)
def rows(a):
    assert not a.exception,a.exception
    return ast.literal_eval(next(c.value[5:] for c in a.caption if c.value.startswith('ROWS ')))
initial=rows(app);scores={r[1]:r[5] for r in initial};assert len(initial)==4
app.selectbox(key='min3155_preset').set_value('Cổ phiếu dẫn dắt').run(timeout=45)
app.button(key='min3155_apply').click().run(timeout=45)
assert app.selectbox(key='min3154_cap_mode').value==5000 and app.selectbox(key='min3153_liq').value==20
r=rows(app);assert {x[1] for x in r}=={'AAA','BBB'};assert all(x[5]==scores[x[1]] for x in r)
app.checkbox(key='min3155_exclude_snapshot').check().run(timeout=45)
assert [x[1] for x in rows(app)]==['AAA']
app.button(key='min3155_save').click().run(timeout=45)
assert not app.exception,app.exception
raw=app.query_params[PARAM];token=raw[0] if isinstance(raw,list) else raw
assert decode(token)['min3155_exclude_snapshot'] is True
fresh=AppTest.from_string(SCRIPT);fresh.query_params[PARAM]=token;fresh.run(timeout=45)
assert [x[1] for x in rows(fresh)]==['AAA']
fresh.selectbox(key='min3153_liq').set_value(0).run(timeout=45)
assert fresh.selectbox(key='min3153_liq').value==0
fresh.query_params['min3155_code']='BBB';fresh.run(timeout=45)
assert not fresh.exception,fresh.exception
assert any(c.value=='CHART BBB' for c in fresh.caption)
print('PASS: presets, unmodified scores, snapshots, saved URL, fresh session and ticker routing')
