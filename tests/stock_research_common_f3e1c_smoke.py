"""Real Streamlit AppTest, isolated fixtures, no live data or credentials."""
from pathlib import Path
import sys,tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from streamlit.testing.v1 import AppTest
from test_phr_money_flow_f2 import fixture,ASOF
import phr_money_flow_v3318f2 as F
import pandas as pd

def run():
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp); daily=fixture(p)
        daily=pd.concat([daily,daily[daily['Mã']=='PHR'].assign(Mã='IDC')]);daily=daily[~(daily['Mã'].eq('IDC')&daily['Ngày'].eq(ASOF))]
        daily.to_csv(p/'daily.csv',index=False)
        for kind in F.FILES:
            q=p/F.FILES[kind];df=pd.read_csv(q);df=pd.concat([df,df[df.trading_date.ne(ASOF)].assign(symbol='IDC')]);df.to_csv(q,index=False)
        app=f'''import sys
sys.path.insert(0,{str(ROOT)!r})
import streamlit as st
import pandas as pd
from pathlib import Path
from phr_money_flow_v3318f2 import render
from stock_research_common_v3318f3e1c import risk_html
p=Path({str(p)!r})
code=st.selectbox('Mã',('IDC','PHR'),key='symbol')
render(st,code,pd.read_csv(p/'daily.csv'),{ASOF!r},root=p,shared=(code=='IDC'))
if code=='IDC':st.html(risk_html(code))'''
        a=AppTest.from_string(app,default_timeout=90).run()
        for code,prefix in [('IDC','min_shared_f2_IDC_'),('PHR','min_phr_f2_'),('IDC','min_shared_f2_IDC_')]:
            a.selectbox(key='symbol').set_value(code).run()
            for mode in F.MODES:
                a.radio(key=prefix+'period').set_value(mode).run()
                assert not a.exception,(code,mode,a.exception)
                assert len(a.get('plotly_chart'))==3,(code,mode,'chart count')
                captions=[c.value for c in a.caption]
                assert any(c.startswith(code+' ·') for c in captions),(code,mode,'wrong symbol')
                if code=='IDC':assert any('Không lùi kỳ ngầm' in c for c in captions),(code,mode,'missing EOD warning')
                else:assert not any('Không lùi kỳ ngầm' in c for c in captions)
        print('Shared PHR / IDC flow AppTest PASS',flush=True)
if __name__=='__main__':run()
