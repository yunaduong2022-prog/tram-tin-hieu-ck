"""Real Streamlit render for expanded and legacy paths, no R2 credentials or network."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from streamlit.testing.v1 import AppTest
from research311_navigation_smoke import GradientHeading
import re

SCRIPT='''import sys
sys.path[:0]=[ROOT_PATH,ROOT_PATH+'/tests']
import streamlit as st
from datetime import date
from tempfile import TemporaryDirectory
from unittest.mock import patch
from stock_onepage_v3060 import render
import stock_onepage_v3060 as page
import stock_research_hose_v3318f3e2 as H
from stock_flat_navigation_v33162 import section_items
from stock_navigation_v311 import nav,anchor
from watchlist import GROUPS
import research_context_v30551
import stock_financial_history_v3063 as history
from test_stock_research_hose_f3e2 import parsed_rows
FIXTURE_DAY=date(2026,12,27)
research_context_v30551.today=lambda:FIXTURE_DAY
real_eligible=H.eligible
page.livestream_note=lambda code,root:''
page.manual_notes=lambda code,root:dict(thesis='',risks='',sources='',updated='',profile='')
code=st.selectbox('Mã',('HPG','FPT','KBC','MBB','PVS'),key='symbol')
# Dated synthetic rows to exercise finance even when CI omits vendor data.
real_source=history.source_rows
with TemporaryDirectory() as fixture_root, patch.object(H,'eligible',side_effect=lambda code,root=H.ROOT,asof=None:real_eligible(code,fixture_root,asof or FIXTURE_DAY)), patch.object(H,'catalog',return_value={'stocks':{k:{} for k in ('HPG','FPT','KBC','MBB')}}), patch.object(history,'source_rows',side_effect=lambda *a,**kw:parsed_rows(a[0],real_source) if a[2]=='quarterly.csv' else real_source(*a,**kw)):
    nav(st,section_items(code));anchor(st,'technical');anchor(st,'chart')
    render(code,GROUPS,{},None,None,'',flow=lambda:st.markdown('FLOW_CALLBACK'),events=lambda:(anchor(st,'events'),st.markdown('EVENTS_CALLBACK')),foundation=True,navigation=True,sector_strength=lambda:anchor(st,'sector-strength'))
'''

def check(a,code):
    assert not a.exception,(code,a.exception)
    html=[h.proto.body for h in a.get('html')]
    expanded=code!='PVS'
    keys=('technical','chart','overview','finance','valuation','sector-strength','flow','broker','events','thesis') if expanded else ('technical','chart','overview','finance','valuation','sector-strength','flow','events')
    for k in keys:
        assert sum(x.count('href="#min311-'+k+'"') for x in html)==1,(code,'menu',k)
        assert sum(x.count('id="min311-'+k+'"') for x in html)==1,(code,'anchor',k)
    assert sum('FLOW_CALLBACK'==m.value for m in a.markdown)==1
    assert sum('EVENTS_CALLBACK'==m.value for m in a.markdown)==1
    if expanded:
        assert any('Nhóm rủi ro cần theo dõi' in x for x in html)
        assert any('min-f1b-head' in x and 'Hoạt động kinh doanh' in x for x in html)
        assert len([x for x in a.radio if x.key=='min_f3e2_archive_period_'+code])==1
        assert any('Không phải bộ BCTC R2' in x.value for x in a.caption)
        assert not any('Nhu cầu thuê KCN' in x and '14 khu công nghiệp' in x for x in html)
    else:
        assert not any('href="#min311-broker"' in x for x in html)

def run():
    a=AppTest.from_string(SCRIPT.replace('ROOT_PATH',repr(str(ROOT))),default_timeout=120).run()
    for code in ('HPG','FPT','KBC','MBB','PVS','HPG'):
        a.selectbox(key='symbol').set_value(code).run();check(a,code)
        if code!='PVS':
            for mode in ('Năm','TTM','Quý'):
                a.radio(key='min_f3e2_archive_period_'+code).set_value(mode).run();check(a,code)
        print(code,'HOSE shared' if code!='PVS' else 'legacy','PASS',flush=True)
    print('STOCK_RESEARCH_HOSE_F3E2_RUNTIME_SUCCESS')
if __name__=='__main__':run()
