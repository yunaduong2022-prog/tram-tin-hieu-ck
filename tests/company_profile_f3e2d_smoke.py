"""Real Streamlit profile and navigation fixture; no vendor data or network."""
from pathlib import Path
import sys,tempfile,json
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from streamlit.testing.v1 import AppTest
from test_company_profile_f3e2d import section
SCRIPT='''import sys
sys.path.insert(0, ROOT_PATH)
import streamlit as st
from datetime import date
from company_profile_v3318f3e2d import render,menu
from stock_navigation_v311 import anchor,nav
code=st.selectbox('Mã',['HPG','PHR','IDC'],key='symbol')
dark=st.checkbox('Dark',value=True)
nav(st,menu([('technical','Kỹ thuật'),('chart','Tổng quan'),('overview','Kinh doanh')]))
anchor(st,'technical');st.caption('TECHNICAL')
anchor(st,'chart');st.caption('OVERVIEW')
render(st,code,root=DATA_PATH,asof=date(2026,12,27),dark=dark)
anchor(st,'overview');st.caption('BUSINESS')
'''
def run():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'company_profile_v3318f3e2d';p.mkdir();(p/'HPG.json').write_text(json.dumps(dict(symbol='HPG',shareholders=section(rows=[dict(name='Synthetic A',pct=30,shares=100)],non_overlapping=True),ownership_groups=section(values=dict(domestic_nonstate=80,foreign=20,state=0)))))
        a=AppTest.from_string(SCRIPT.replace('ROOT_PATH',repr(str(ROOT))).replace('DATA_PATH',repr(d)),default_timeout=120).run()
        for code in ('HPG','PHR','IDC','HPG'):
            a.selectbox(key='symbol').set_value(code).run()
            for dark in (False,True):
                a.checkbox[0].set_value(dark).run();assert not a.exception,(code,a.exception)
                hs=[x.proto.body for x in a.get('html')];keys=['technical','chart','company-profile','overview']
                positions=[]
                for k in keys:
                    mark='id="min311-'+k+'"';assert sum(x.count(mark) for x in hs)==1;positions.append(next(i for i,x in enumerate(hs) if mark in x))
                    assert sum(x.count('href="#min311-'+k+'"') for x in hs)==1
                assert positions==sorted(set(positions))
                assert len(a.get('plotly_chart'))==(2 if code=='HPG' else 0)
                assert any('Chưa có danh sách cổ đông' in x.value for x in a.caption)==(code!='HPG')
            print(code,'PASS')
    print('STOCK_COMPANY_PROFILE_F3E2D_RUNTIME_SUCCESS')
if __name__=='__main__':run()
