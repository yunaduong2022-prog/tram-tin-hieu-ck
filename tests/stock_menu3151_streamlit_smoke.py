"""Real widgets + repo sector/evidence source + actual statistics/table logic."""
from streamlit.testing.v1 import AppTest

app=AppTest.from_string('''
import pandas as pd
import streamlit as st
import stock_tabs as old
from stock_menu_v315 import render_stats
codes=['MBB','HPG','IDC','DPG','ZZZ']
def capture(cols,rows,**kwargs):
    for row in rows: st.caption('ROW '+str(row[:3]))
old._dark_table=capture
# Actual market_table and metadata; only UI detail plots are stubbed.
old.TABS={k:lambda *args:None for k in ('Biến động giá','Phạm vi giá','Thanh khoản')}
rows=[{'Mã':c,'Ngày':pd.Timestamp('2026-12-08')-pd.Timedelta(days=i),'Giá đóng cửa':10+i/10,'Giá cao nhất':11+i/10,'Giá thấp nhất':9+i/10,'Khối lượng khớp lệnh':100+i} for c in codes for i in range(30)]
render_stats(pd.DataFrame(rows),codes,{}, {'MBB','IDC','DPG'},lambda *args:None)
''').run(timeout=30)
assert not app.exception, app.exception
options=app.selectbox(key='min315_industry').options
assert 'Ngân hàng' in options and 'Thép' in options and 'Điện' in options and 'Chưa phân loại' in options, options
app.selectbox(key='min315_industry').set_value('Điện').run(timeout=30)
assert not app.exception, app.exception
rows=[c.value for c in app.caption if c.value.startswith('ROW ')]
assert len(rows)==1 and 'DPG' in rows[0] and 'Điện' in rows[0], rows
app.selectbox(key='min315_scope').set_value('Watchlist').run(timeout=30)
for mode in ('Biến động giá','Phạm vi giá','Thanh khoản'):
    app.radio(key='min315_stats_view').set_value(mode).run(timeout=30)
    assert not app.exception, app.exception
    rows=[c.value for c in app.caption if c.value.startswith('ROW ')]
    assert len(rows)==1 and 'DPG' in rows[0], rows
app.selectbox(key='min315_industry').set_value('Thép').run(timeout=30)
assert not app.exception, app.exception
assert any('Không có mã phù hợp' in c.value for c in app.info)

flow=AppTest.from_string('''
import pandas as pd
import streamlit as st
from stock_menu_v315 import render_flow
from stock_flow_ui_v3151 import render_grouped
import foreign_stock_tab as f
import stock_proprietary_tab as p
q=pd.DataFrame({'date':pd.date_range('2026-11-15',periods=20),'price':[30]*20,'pct':[0.0]*20,'buy_vol':[10]*20,'sell_vol':[0]*20,'net_vol':[10]*20,'buy_val':[1e9]*20,'sell_val':[0.0]*20,'net_val':[1e9]*20})
def render(df,codes,fund_map,*,selected_code,requested_period,mod,source):
    sub=q.tail(requested_period)
    render_grouped(st,sub,q,sub,selected_code,source,mod._table,mod._bar_chart,mod._compare_chart)
    return list(zip(sub.date,sub.net_val))
orig_f,orig_p=f.render,p.render
try:
    f.render=lambda *a,**kw:render(*a,**kw,mod=f,source='foreign')
    p.render=lambda *a,**kw:render(*a,**kw,mod=p,source='proprietary')
    render_flow(None,['AAA','MBB'],{},lambda *args:None)
finally:
    f.render,p.render=orig_f,orig_p
''').run(timeout=30)
assert not flow.exception, flow.exception
assert flow.radio(key='min315_flow_view').value=='Cả hai'
assert flow.selectbox(key='min315_flow_period').value==20
assert any('cùng mua' in c.value for c in flow.info)
flow.selectbox(key='min315_flow_code').set_value('MBB').run(timeout=30)
assert not flow.exception, flow.exception
assert flow.session_state['selected_code']=='MBB'
flow.radio(key='min315_flow_view').set_value('Tự doanh').run(timeout=30)
assert not flow.exception, flow.exception
assert len(flow.dataframe)==1
print('PASS: real metadata and market table filtering, grouped flow UI using synthetic flows.')
