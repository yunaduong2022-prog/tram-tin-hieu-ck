from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from streamlit.testing.v1 import AppTest
SCRIPT='''import sys
sys.path.insert(0,ROOT_PATH)
import streamlit as st
from datetime import date
from company_profile_v3318f3e2d import render
code=st.selectbox('Mã',['PHR','HPG','FPT','MWG','VNM'])
dark=st.checkbox('Dark',True)
render(st,code,root=DATA_PATH,asof=date(2026,12,27),dark=dark)
'''
a=AppTest.from_string(SCRIPT.replace('ROOT_PATH',repr(str(ROOT))).replace('DATA_PATH',repr(str(ROOT/'data'))),default_timeout=120).run()
for code in ('PHR','HPG','FPT','MWG','VNM','PHR'):
 a.selectbox[0].set_value(code).run()
 for dark in (True,False):
  a.checkbox[0].set_value(dark).run();assert not a.exception,(code,a.exception)
  assert sum(x.proto.body.count('id="min311-company-profile"') for x in a.get('html'))==1
  assert len(a.get('plotly_chart'))=={'HPG':1,'FPT':2}.get(code,0),(code,a.get('plotly_chart'))
 print(code,'PASS')
print('STOCK_COMPANY_PROFILE_F3E2E_RUNTIME_SUCCESS')
