"""Real Streamlit widgets; deterministic synthetic fixture, no vendor/network calls."""
from streamlit.testing.v1 import AppTest

stats=AppTest.from_string('''
import pandas as pd
import streamlit as st
import stock_tabs as old
from stock_menu_v315 import render_stats
codes=['AAA','BBB']
old._sector_exchange=lambda codes,asof=None:pd.DataFrame({'Mã':codes,'Ngành':['A','B'],'Sàn':['HOSE','HNX'],'Nhóm ngành':[('A',),('B',)],'Ngày nguồn sàn':[None,None],'Nguồn sàn':[None,None]})
old.market_table=lambda mode,df,codes,**kwargs:st.caption('TABLE '+mode+' '+','.join(codes))
old.TABS={k:(lambda g,c,f:st.caption('DETAIL '+c)) for k in ('Biến động giá','Phạm vi giá','Thanh khoản')}
df=pd.DataFrame({'Mã':codes,'Ngày':pd.to_datetime(['2026-12-11']*2)})
render_stats(df,codes,{}, {'BBB'}, lambda *args:st.caption('OPEN '+str(args)))
''').run()
assert not stats.exception, stats.exception
assert any('TABLE Biến động giá AAA,BBB' in c.value for c in stats.caption)
stats.radio(key='min315_stats_view').set_value('Phạm vi giá').run()
assert not stats.exception, stats.exception
assert any('TABLE Phạm vi giá AAA,BBB' in c.value for c in stats.caption)
stats.selectbox(key='min315_scope').set_value('Watchlist').run()
assert not stats.exception, stats.exception
assert stats.session_state['selected_code']=='BBB'
assert any('TABLE Phạm vi giá BBB' in c.value for c in stats.caption)
stats.button(key='min315_open_BBB').click().run()
assert not stats.exception, stats.exception
assert any('OPEN' in c.value for c in stats.caption)
stats.selectbox(key='min315_industry').set_value('A').run()
assert not stats.exception, stats.exception
assert any('Không có mã phù hợp' in c.value for c in stats.info)

flow=AppTest.from_string('''
import sys, types
import streamlit as st
from stock_menu_v315 import render_flow
for name,sign in [('foreign_stock_tab',1),('stock_proprietary_tab',-1)]:
    m=types.ModuleType(name)
    def render(df,codes,fund_map,*,selected_code,requested_period,sign=sign):
        st.caption(f'FLOW {selected_code} {requested_period} {sign}')
        return [(i,sign) for i in range(requested_period)]
    m.render=render
    sys.modules[name]=m
render_flow(None,['AAA','BBB'],{},lambda *args:None)
''').run()
assert not flow.exception, flow.exception
flow.selectbox(key='min315_flow_code').set_value('BBB').run()
flow.radio(key='min315_flow_view').set_value('Cả hai').run()
flow.selectbox(key='min315_flow_period').set_value(10).run()
assert not flow.exception, flow.exception
assert flow.session_state['selected_code']=='BBB'
assert any('FLOW BBB 10 1' in c.value for c in flow.caption)
assert any('FLOW BBB 10 -1' in c.value for c in flow.caption)
assert any('phân hóa' in c.value for c in flow.info)
print('PASS: real Streamlit grouped controls and reruns (synthetic fixture)')
