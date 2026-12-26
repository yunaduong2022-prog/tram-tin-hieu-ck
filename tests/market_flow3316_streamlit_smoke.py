"""Actual Streamlit widgets and real NAV.render_nav; fixture callbacks, no live data."""
from streamlit.testing.v1 import AppTest
import market_flow_navigation_v3316 as M

SCRIPT='''
import streamlit as st
import nav as NAV
import market_flow_navigation_v3316 as M
main,sub=NAV.render_nav()
st.caption('ROUTE:'+str(main)+'/'+str(sub))
if main==M.MARKET and sub==M.FOREIGN:
    M.render_foreign_market(st,lambda:st.caption('OVERVIEW_ONLY'),lambda:st.caption('ADVANCED_ONLY'))
elif main==M.MARKET and sub==M.PROP:
    M.proprietary_rank_link(st,NAV.goto)
    st.caption('PROP_ONLY')
if st.button('Old saved flow route',key='legacy_flow'): NAV.goto(M.STOCK,'Dòng tiền')
if st.button('Open proprietary',key='open_prop'): NAV.goto(M.MARKET,M.PROP)
if st.button('Open stock',key='open_stock'): NAV.goto(M.STOCK,'Biểu đồ')
'''
a=AppTest.from_string(SCRIPT).run(timeout=30)
def has(txt): return any(c.value==txt for c in a.caption)
def ok(): assert not a.exception,a.exception
ok();a.button(key='legacy_flow').click().run(timeout=30);ok();assert has('ROUTE:Thị trường/Dòng tiền khối ngoại');assert has('ADVANCED_ONLY') and not has('OVERVIEW_ONLY')
a.radio(key=M.MODE).set_value(M.OVERVIEW).run(timeout=30);ok();assert has('OVERVIEW_ONLY') and not has('ADVANCED_ONLY')
a.button(key='open_prop').click().run(timeout=30);ok();assert has('PROP_ONLY')
a.button(key='min3316_prop_rank_link').click().run(timeout=30);ok();assert has('ADVANCED_ONLY');assert a.session_state['min3160_source']=='Tự doanh'
a.button(key='open_stock').click().run(timeout=30);ok();assert has('ROUTE:Cổ phiếu/Biểu đồ')
print('MARKET_FLOW_V3316_STREAMLIT_SUCCESS')
