"""Real Streamlit navigation and RSS renderer, fixture news (no network)."""
from streamlit.testing.v1 import AppTest
SCRIPT='''
import sys, types
from datetime import datetime
import streamlit as st
import nav as NAV
import market_news_navigation_v33161 as M
from stock_news_v3184 import VN
provider=types.ModuleType('news_feed')
provider.fetch_feed_items=lambda: ([dict(title='Lãi suất fixture',link='https://example.com/news',date=datetime.now(VN),source='Fixture')],[],1,1)
sys.modules['news_feed']=provider
main,sub=NAV.render_nav()
st.caption('ROUTE:'+str(main)+'/'+str(sub))
if main==M.MAIN and sub!='Lịch sự kiện':M.render(st,sub,lambda:st.caption('COMPANY_RENDERER'),['PHR'])
if st.button('Legacy news',key='legacy'):NAV.goto('Cổ phiếu','Tin tức')
if st.button('Open news',key='news'):NAV.goto(M.MAIN)
if st.button('Macro news',key='macro'):NAV.goto(M.MAIN,M.TABS[1])
if st.button('Open stock',key='stock'):NAV.goto('Cổ phiếu','Biểu đồ')
'''
a=AppTest.from_string(SCRIPT).run(timeout=30)
def has(s):return any(s==c.value for c in a.caption)
def ok():assert not a.exception,a.exception
ok();a.button(key='legacy').click().run(timeout=30);ok();assert has('ROUTE:Tin tức/Doanh nghiệp') and has('COMPANY_RENDERER')
a.button(key='news').click().run(timeout=30);ok();assert has('ROUTE:Tin tức/Điểm tin');assert any('1 tin · RSS 1/1' in c.value for c in a.caption)
a.button(key='macro').click().run(timeout=30);ok();assert has('ROUTE:Tin tức/Vĩ mô & Chính sách');assert any('1 tin · RSS 1/1' in c.value for c in a.caption)
a.button(key='stock').click().run(timeout=30);ok();assert has('ROUTE:Cổ phiếu/Biểu đồ')
print('MARKET_NEWS_V33161_STREAMLIT_SUCCESS')
