from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from streamlit.testing.v1 import AppTest
SCRIPT='''import sys
sys.path.insert(0,ROOT_PATH)
import streamlit as st
from datetime import date
from company_profile_v3318f3e2d import render
code=st.selectbox('Mã',['PHR','HPG','FPT','BID','MBB','SJS','MWG'])
dark=st.checkbox('Dark',True)
render(st,code,root=DATA_PATH,asof=date(2026,12,28),dark=dark)
'''
a=AppTest.from_string(SCRIPT.replace('ROOT_PATH',repr(str(ROOT))).replace('DATA_PATH',repr(str(ROOT/'data'))),default_timeout=120).run()
for code in ('PHR','HPG','FPT','BID','MBB','SJS','MWG','PHR'):
 a.selectbox[0].set_value(code).run()
 for dark in (True,False):
  a.checkbox[0].set_value(dark).run();assert not a.exception,(code,a.exception)
  html=' '.join(x.proto.body for x in a.get('html'));assert html.count('id="min311-company-profile"')==1;assert 'linear-gradient' in html
  assert len(a.get('plotly_chart'))=={'HPG':1,'FPT':2}.get(code,0),(code,a.get('plotly_chart'))
  assert any('CP đăng ký theo thông báo' in x.value for x in a.caption)==(code in ('HPG','BID','MBB','SJS'))
  if code=='HPG':
   assert any('Lịch sử công bố hồ sơ'==x.label for x in a.expander)
   assert any('2026-11-05' in x.value for x in a.caption)
   assert '8.442.964.520' in html and '84.429,65' in html and any('8.442.964.520' in x.value for x in a.caption)
 print(code,'PASS')
print('STOCK_COMPANY_PROFILE_F3E2G_RUNTIME_SUCCESS')
